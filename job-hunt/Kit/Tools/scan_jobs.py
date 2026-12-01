#!/usr/bin/env python3
"""Zero-token job scan for the Job Hunter agent.

Reads three free feeds, filters them to your levels, role focus and locations, drops
jobs already in the tracker and prints one short list:

  1. Target employers' own job boards, through the career-ops portal scanner
     (github.com/career-ops-hq/career-ops, MIT). Needs Node 22.13+ and git.
  2. Community internship lists such as SimplifyJobs (github.com/SimplifyJobs, JSON).
  3. LinkedIn and Indeed public listings, through JobSpy (MIT). No login, no browser.

No AI calls. Run from the Job Hunt folder:

  python3 "Kit/Tools/scan_jobs.py"                 new jobs only, records them as seen
  python3 "Kit/Tools/scan_jobs.py" --all           also jobs seen in earlier scans
  python3 "Kit/Tools/scan_jobs.py" --no-save       don't record this scan as seen
  python3 "Kit/Tools/scan_jobs.py" --feeds employers,simplify
  python3 "Kit/Tools/scan_jobs.py" --json          full results as JSON

Settings: Kit/Tools/scan_settings.json. Results: Reports/Job Scan Latest.json.
Downloads (career-ops, a JobSpy virtualenv) are cached outside the project in
~/.cache/job-hunt, or $JOB_HUNT_CACHE.
"""

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

HOME = Path.cwd()
KIT = HOME / "Kit"
SETTINGS = KIT / "Tools" / "scan_settings.json"
TARGETS = KIT / "Reference" / "Target Companies.md"
TRACKER_TOOL = KIT / "Tools" / "tracker_tool.py"
OUT_DIR = HOME / "Reports"
SEEN = OUT_DIR / "Job Scan Seen.json"
LATEST = OUT_DIR / "Job Scan Latest.json"
CACHE = Path(os.environ.get("JOB_HUNT_CACHE") or Path.home() / ".cache" / "job-hunt")

CAREER_OPS_REPO = "https://github.com/career-ops-hq/career-ops.git"
# Hosts the career-ops scanner reads without any extra settings.
AUTO_HOSTS = ("myworkdayjobs.com", "icims.com", "lever.co", "greenhouse.io", "ashbyhq.com",
              "smartrecruiters.com", "workable.com", "bamboohr.com", "oraclecloud.com", "eightfold.ai")
SOURCE_RANK = {"employer": 0, "simplify": 1, "linkedin": 2, "indeed": 2}

notes = []  # FIX and NOTE lines printed at the end


def note(kind, text):
    notes.append(f"{kind}: {text}")


# ---------------------------------------------------------------- matching

def term_re(terms):
    parts = [r"(?<![a-z0-9])" + re.escape(t.lower()) + r"(?![a-z0-9])" for t in terms if t.strip()]
    return re.compile("|".join(parts)) if parts else None


class Filters:
    def __init__(self, s):
        self.inc = term_re(s["title_include"])
        self.exc = term_re(s["title_exclude"])
        self.loc_in = term_re(s["location_include"])
        self.loc_out = term_re(s["location_exclude"])
        self.loc_other = term_re(s.get("location_other", []))
        self.home_words = term_re(s.get("home_country_words", []))

    def title(self, title):
        t = title.lower()
        if self.inc and not self.inc.search(t):
            return "level"
        if self.exc and self.exc.search(t):
            return "role"
        return None

    def location(self, loc):
        """None when the job is in your area, remote in your country or in your country with no city."""
        l = (loc or "").lower()
        if not l.strip():
            return None
        if self.loc_in and self.loc_in.search(l):
            return None
        if self.loc_out and self.loc_out.search(l):
            return "location"
        if self.loc_other and self.loc_other.search(l):
            return "location"
        if self.home_words:
            l = self.home_words.sub("", l)
        rest = re.sub(r"remote|hybrid|on-site|onsite|in-office|multiple locations|[^a-z]", "", l)
        return None if not rest else "location"


def norm(text):
    text = (text or "").lower()
    text = re.sub(r"\(.*?\)|\[.*?\]", " ", text)
    text = re.sub(r"\b(winter|summer|fall|spring)\s+20\d\d\b|\b\d+\s*(-|to)?\s*\d*\s*months?\b|\bhybrid\b|\bremote\b", " ", text)
    text = re.sub(r"co-?op|co op|\b(interns?|internship|student)\b", " ", text)  # level words don't tell jobs apart
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def company_key(name):
    words = norm(name).split()
    return words[0] if words else ""


def url_key(url):
    u = (url or "").split("#")[0].split("?")[0].rstrip("/").lower()
    return re.sub(r"^https?://(www\.)?", "", u)


def job_ids(url):
    return set(re.findall(r"(?<![a-z0-9])([a-z]?\d{5,}|r\d{4,})(?![a-z0-9])", (url or "").lower()))


# ---------------------------------------------------------------- inputs

def read_target_companies():
    """[(name, careers_url)] from the tables in Target Companies.md."""
    rows, col = [], None
    for line in TARGETS.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            col = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == "Employer":
            col = next((i for i, c in enumerate(cells) if c.lower().startswith("careers")), None)
            continue
        if col is None or set(cells[0]) <= set("-: "):
            continue
        m = re.search(r"https?://\S+", cells[col] if col < len(cells) else "")
        rows.append((cells[0], m.group(0).rstrip(").,") if m else ""))
    return rows


def read_tracker():
    try:
        out = subprocess.run([sys.executable, str(TRACKER_TOOL), "find", "Jobs"], capture_output=True,
                             text=True, timeout=120, cwd=HOME)
        return json.loads(out.stdout or "[]")
    except Exception as e:  # tracker missing or locked: still scan, but say so
        note("FIX", f"couldn't read the tracker ({e}); jobs already tracked may show again")
        return []


def load_seen():
    try:
        return json.loads(SEEN.read_text(encoding="utf-8"))
    except Exception:
        return {}


# ---------------------------------------------------------------- feed 1: career-ops

def node_ok():
    node = shutil.which("node")
    if not node:
        return None, "node not found"
    try:
        v = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=20).stdout.strip()
        major, minor = (int(x) for x in v.lstrip("v").split(".")[:2])
    except Exception:
        return None, "couldn't read the node version"
    if (major, minor) < (22, 13):
        return None, f"node {v} is too old"
    return node, v


def install_career_ops(version):
    target = CACHE / f"career-ops-{version}"
    if (target / ".installed").exists():
        return target
    git, npm = shutil.which("git"), shutil.which("npm")
    if not git or not npm:
        raise RuntimeError("needs git and npm")
    CACHE.mkdir(parents=True, exist_ok=True)
    if target.exists():
        shutil.rmtree(target)
    subprocess.run([git, "clone", "-q", "--depth", "1", "--branch", f"career-ops-v{version}",
                    "-c", "advice.detachedHead=false", CAREER_OPS_REPO, str(target)],
                   check=True, timeout=300, cwd=CACHE)
    env = dict(os.environ, PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD="1")
    subprocess.run([npm, "install", "--omit=dev", "--ignore-scripts", "--no-audit", "--no-fund", "--loglevel=error"],
                   cwd=target, env=env, check=True, timeout=600, capture_output=True)
    (target / ".installed").write_text(version)
    return target


def employer_entries(settings):
    entries, not_scanned = [], []
    overrides = settings.get("employers", {})
    for name, url in read_target_companies():
        o = overrides.get(name, {})
        if o.get("skip"):
            not_scanned.append(f"{name} ({o['skip']})")
            continue
        url = o.get("careers_url") or url
        if not (o.get("provider") or any(h in url for h in AUTO_HOSTS)):
            not_scanned.append(name)
            continue
        entry = {"name": name, "careers_url": url, "enabled": True}
        entry.update({k: v for k, v in o.items() if k not in ("careers_url", "skip")})
        entries.append(entry)
    return entries, not_scanned


def feed_employers(settings, filters):
    cfg = settings["career_ops"]
    entries, not_scanned = employer_entries(settings)
    meta = {"not_scanned": not_scanned, "employers": len(entries)}
    node, why = node_ok()
    if not node:
        note("FIX", f"employer boards skipped: career-ops needs Node 22.13 or newer ({why})")
        return [], meta
    try:
        root = install_career_ops(cfg["version"])
    except Exception as e:
        note("FIX", f"employer boards skipped: couldn't install career-ops ({e})")
        return [], meta
    # JSON is valid YAML, so the scanner reads this as portals.yml.
    portals = {"title_filter": {"positive": settings["title_include"]}, "tracked_companies": entries}
    (root / "portals.yml").write_text(json.dumps(portals, indent=1), encoding="utf-8")
    env = dict(os.environ)
    if any(os.environ.get(k) for k in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy")):
        env["CAREER_OPS_TRUST_PROXY_EGRESS"] = "1"
    try:
        run = subprocess.run([node, "scan.mjs", "--dry-run", "--quiet", "--json"], cwd=root, env=env,
                             capture_output=True, text=True, encoding="utf-8", timeout=cfg["timeout_seconds"])
    except subprocess.TimeoutExpired:
        note("FIX", f"employer boards timed out after {cfg['timeout_seconds']}s; skip the slow employer in scan_settings.json")
        return [], meta
    try:
        receipt = json.loads(run.stdout)
    except ValueError:
        note("FIX", "career-ops gave no result: " + (run.stderr.strip().splitlines() or ["no output"])[-1][:200])
        return [], meta
    # With --json the "+ Company | Title | Location" lines go to stderr in the same order as added_urls.
    lines = [l.strip()[2:] for l in run.stderr.splitlines() if l.strip().startswith("+ ")]
    urls = receipt.get("added_urls", [])
    meta.update(read=receipt.get("found", 0), errors=receipt.get("errors", []))
    if len(lines) != len(urls):
        note("NOTE", "career-ops output didn't line up; employer jobs listed by link only")
        lines = [f"? | {u} | " for u in urls]
    jobs = []
    for line, url in zip(lines, urls):
        line = re.sub(r"(\s\[(Trust|BLACKLISTED)[^\]]*\])+$", "", line)
        parts = line.split(" | ")
        company, location = parts[0], parts[-1] if len(parts) > 2 else ""
        title = " | ".join(parts[1:-1]) if len(parts) > 2 else parts[-1]
        jobs.append({"company": company, "title": title.strip(), "location": "" if location == "N/A" else location,
                     "url": url, "posted": "", "term": "", "source": "employer"})
    return jobs, meta


# ---------------------------------------------------------------- feed 2: Simplify

def feed_simplify(settings, filters):
    cfg = settings["simplify"]
    terms = [t.lower() for t in cfg["terms"]]
    cutoff = dt.datetime.now(dt.timezone.utc).timestamp() - cfg["max_age_days"] * 86400
    jobs, read = [], 0
    for url in cfg["lists"]:
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                data = json.loads(r.read())
        except Exception as e:
            note("FIX", f"Simplify list skipped ({e})")
            continue
        for x in data:
            if not (x.get("active") and x.get("is_visible", True)):
                continue
            read += 1
            if (x.get("date_posted") or 0) < cutoff:
                continue
            got = [t for t in (x.get("terms") or []) if t and t.lower() != "n/a"]
            if got and not any(t.lower() in terms for t in got):
                continue
            if not got and not cfg.get("keep_unknown_term", True):
                continue
            posted = dt.datetime.fromtimestamp(x.get("date_posted") or 0, dt.timezone.utc).date().isoformat()
            jobs.append({"company": x.get("company_name", ""), "title": x.get("title", ""),
                         "location": " · ".join(x.get("locations") or []), "url": x.get("url", ""),
                         "posted": posted, "term": ", ".join(got) or "term not listed", "source": "simplify"})
    return jobs, {"read": read}


# ---------------------------------------------------------------- feed 3: JobSpy

JOBSPY_WORKER = r"""
import json, sys
from jobspy import scrape_jobs
cfg = json.load(sys.stdin)
out, errors = [], []
for site in cfg["sites"]:
    for term in cfg["searches"]:
        try:
            df = scrape_jobs(site_name=[site], search_term=term, location=cfg["location"],
                             distance=cfg["distance_miles"], results_wanted=cfg["results_per_search"],
                             hours_old=cfg["max_age_days"] * 24, country_indeed=cfg.get("country_indeed", "USA"),
                             linkedin_fetch_description=False, description_format="markdown")
        except Exception as e:
            errors.append(f"{site} '{term}': {type(e).__name__} {str(e)[:120]}")
            continue
        for _, r in df.iterrows():
            g = lambda k: "" if r.get(k) is None or str(r.get(k)) in ("nan", "NaT", "None") else str(r.get(k))
            out.append({"company": g("company"), "title": g("title"), "location": g("location"),
                        "url": g("job_url_direct") or g("job_url"), "board_url": g("job_url"),
                        "posted": g("date_posted")[:10], "term": "", "source": site})
print(json.dumps({"jobs": out, "errors": errors}))
"""


def jobspy_python(version):
    venv = CACHE / f"jobspy-{version}"
    py = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if (venv / ".installed").exists() and py.exists():
        return py
    CACHE.mkdir(parents=True, exist_ok=True)
    if venv.exists():  # a half-built venv; "venv --clear" over one leaves pip broken
        shutil.rmtree(venv)
    # Local cwd: the project folder is a network mount whose cwd handle can go stale in a long run.
    subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True, timeout=300, cwd=CACHE)
    for attempt in (1, 2):  # a first install sometimes drops on a slow network
        pip = subprocess.run([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check",
                              f"python-jobspy=={version}"], timeout=900, capture_output=True, text=True, cwd=CACHE)
        if pip.returncode == 0:
            (venv / ".installed").write_text(version)
            return py
    raise RuntimeError("pip: " + (pip.stderr.strip().splitlines() or ["failed"])[-1][:200])


def feed_jobspy(settings, filters):
    cfg = settings["jobspy"]
    try:
        py = jobspy_python(cfg["version"])
    except Exception as e:
        note("FIX", f"LinkedIn and Indeed skipped: couldn't install JobSpy ({e})")
        return [], {}
    with tempfile.TemporaryDirectory() as tmp:  # run from an empty folder so nothing local gets imported
        worker = Path(tmp) / "jobspy_worker.py"
        worker.write_text(JOBSPY_WORKER, encoding="utf-8")
        try:
            run = subprocess.run([str(py), "-I", str(worker)], input=json.dumps(cfg), capture_output=True,
                                 text=True, encoding="utf-8", timeout=600, cwd=tmp)
            res = json.loads(run.stdout)
        except Exception as e:
            note("FIX", f"LinkedIn and Indeed skipped ({e})")
            return [], {}
    for err in res["errors"]:
        note("NOTE", f"JobSpy {err}")
    return res["jobs"], {"read": len(res["jobs"])}


# ---------------------------------------------------------------- merge and print

def tracked_lookup(rows):
    urls, ids, names = {}, {}, {}
    for r in rows:
        tag = f"#{r.get('#')} {r.get('Status') or ''}".strip()
        link = r.get("Link") or ""
        if link:
            urls[url_key(link)] = tag
        for i in job_ids(link) | job_ids(str(r.get("Job ID") or "")):
            ids[(company_key(r.get("Company")), i)] = tag
        names[(company_key(r.get("Company")), norm(r.get("Job Title")))] = tag
    return urls, ids, names


def main():
    ap = argparse.ArgumentParser(description="Zero-token job scan for the Job Hunter agent")
    ap.add_argument("--all", action="store_true", help="also show jobs seen in earlier scans")
    ap.add_argument("--no-save", action="store_true", help="don't record this scan as seen")
    ap.add_argument("--feeds", default="employers,simplify,jobspy")
    ap.add_argument("--json", action="store_true", help="print the full results as JSON")
    a = ap.parse_args()
    if not SETTINGS.exists():
        sys.exit("Run this from your job hunt home folder, the one that holds Kit (Kit/Tools/scan_settings.json not found).")
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    filters = Filters(settings)
    feeds = {"employers": feed_employers, "simplify": feed_simplify, "jobspy": feed_jobspy}
    wanted = [f.strip() for f in a.feeds.split(",") if f.strip()]
    enabled = {"employers": "career_ops", "simplify": "simplify", "jobspy": "jobspy"}

    raw, meta = [], {}
    for name in wanted:
        if name not in feeds:
            sys.exit(f"Unknown feed {name}. Use employers, simplify or jobspy.")
        if not settings[enabled[name]].get("enabled", True):
            continue
        jobs, m = feeds[name](settings, filters)
        raw += jobs
        meta[name] = m

    urls, ids, names = tracked_lookup(read_tracker())
    seen = load_seen()
    today = dt.date.today().isoformat()
    counts = {"read": sum(m.get("read", 0) for m in meta.values()), "level": 0, "role": 0, "location": 0,
              "tracked": 0, "seen": 0, "merged": 0}
    kept, found, tracked_hits = [], {}, []  # found: name, link and job ID keys of every job taken so far
    for j in sorted(raw, key=lambda j: SOURCE_RANK.get(j["source"], 9)):
        if not j["title"] or not j["url"]:
            continue
        why = filters.title(j["title"]) or filters.location(j["location"])
        if why:
            counts[why] += 1
            continue
        co = company_key(j["company"])
        keys = [("name", co, norm(j["title"])), ("url", url_key(j["url"]))]
        keys += [("id", co, i) for i in job_ids(j["url"])]
        first = next((found[k] for k in keys if k in found), None)
        if first:  # same job from a lower-ranked feed: note where else it's listed
            if j["source"] != first["source"]:
                first.setdefault("also_on", []).append(j["source"])
            counts["merged"] += 1
            continue
        for k in keys:
            found[k] = j
        tag = urls.get(url_key(j["url"])) or names.get((co, norm(j["title"]))) or next(
            (ids[(co, i)] for i in job_ids(j["url"]) if (co, i) in ids), None)
        if tag:
            counts["tracked"] += 1
            tracked_hits.append(f"{j['company']}: {j['title']} ({tag})")
            continue
        j["first_seen"] = seen.get(url_key(j["url"]), today)
        j["new"] = j["first_seen"] == today
        if not j["new"] and not a.all:
            counts["seen"] += 1
            continue
        kept.append(j)

    if not a.no_save:
        for j in {id(j): j for j in found.values()}.values():
            if "first_seen" in j:
                seen.setdefault(url_key(j["url"]), j["first_seen"])
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        SEEN.write_text(json.dumps(seen, indent=0, sort_keys=True), encoding="utf-8")
    result = {"date": today, "counts": counts, "feeds": meta, "jobs": kept, "already_tracked": tracked_hits,
              "notes": notes}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    LATEST.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")

    if a.json:
        print(json.dumps(result, indent=1, ensure_ascii=False))
        return
    c = counts
    print(f"Job scan {today}: read {c['read']}, kept {len(kept)}. Left out: {c['level']} wrong level, "
          f"{c['role']} role outside your focus, {c['location']} outside your area, "
          f"{c['tracked']} already in the tracker, {c['seen']} seen in an earlier scan, {c['merged']} duplicates across feeds.")
    emp = meta.get("employers", {})
    for e in emp.get("errors", []):
        print(f"Board error: {e['company']} ({e['error'][:80]})")
    if emp.get("not_scanned"):
        print("Not scanned, search by hand: " + "; ".join(emp["not_scanned"]))
    company = None
    for n, j in enumerate(sorted(kept, key=lambda j: (company_key(j["company"]), norm(j["title"]))), 1):
        if j["company"] != company:
            company = j["company"]
            print(f"\n{company}")
        extra = [x for x in (j["location"], j["term"], j["posted"] and f"posted {j['posted']}") if x]
        src = j["source"] + (" + " + ", ".join(sorted(set(j["also_on"]))) if j.get("also_on") else "")
        flag = "" if j.get("new", True) else " (seen before)"
        print(f"  {n}. {j['title']} | {' | '.join(extra)} | {src}{flag}\n     {j['url']}")
    for line in notes:
        print(line)


if __name__ == "__main__":
    main()
