"""Smoke tests for the kit's tools, run against the made-up example candidate.

python3 -m pytest -q tests
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "job-hunt" / "Kit"
EXAMPLE = REPO / "examples" / "casey-rowan"
APP = "Applications/Brightline Transit Labs - Junior Backend Developer"


def run(home, *args, check=True):
    res = subprocess.run([sys.executable, "-I", *map(str, args)], cwd=home, capture_output=True, text=True)
    if check and res.returncode:
        raise AssertionError(f"{args} exited {res.returncode}\n{res.stdout}\n{res.stderr}")
    return res


@pytest.fixture()
def home(tmp_path):
    """A scratch home folder: the kit plus the example candidate's files."""
    h = tmp_path / "Job Hunt"
    shutil.copytree(KIT, h / "Kit")
    for item in EXAMPLE.iterdir():
        if item.is_dir():
            shutil.copytree(item, h / item.name)
    return h


def tool(name):
    return Path("Kit") / "Tools" / name


def test_make_documents_builds_every_base(home, tmp_path):
    for spec in (home / "My Files" / "Base Resumes" / "source").glob("*.json"):
        out = tmp_path / (spec.stem + ".docx")
        run(home, tool("make_documents.py"), "resume", spec, out)
        with zipfile.ZipFile(out) as z:
            core = z.read("docProps/core.xml").decode()
        assert "<dc:creator>Casey Rowan</dc:creator>" in core


def test_resume_tool_round_trip(home, tmp_path):
    base = home / "My Files" / "Base Resumes" / "Base - Backend Developer.docx"
    first = tmp_path / "first.json"
    run(home, tool("resume_tool.py"), "extract", base, "-o", first)
    out = tmp_path / "Casey Rowan - Resume - Round Trip.docx"
    run(home, tool("resume_tool.py"), "build", base, first, out)
    second = tmp_path / "second.json"
    run(home, tool("resume_tool.py"), "extract", out, "-o", second)
    a, b = json.loads(first.read_text()), json.loads(second.read_text())
    a.pop("base"), b.pop("base")
    assert a == b
    with zipfile.ZipFile(out) as z:
        core = z.read("docProps/core.xml").decode()
    assert "<dc:creator>Casey Rowan</dc:creator>" in core  # taken from the base file
    assert "<dc:title>Casey Rowan - Resume - Round Trip</dc:title>" in core


def test_example_application_passes_the_checker(home):
    for doc, kw in (("Casey Rowan - Resume - Brightline Transit Labs.docx", "keywords.txt"),
                    ("Casey Rowan - Cover Letter - Brightline Transit Labs.docx", "letter-keywords.txt")):
        res = run(home, tool("check_application.py"), f"{APP}/{doc}", "--keywords", f"{APP}/{kw}",
                  "--posting", f"{APP}/posting.txt", check=False)
        assert res.returncode == 0, res.stdout
        assert "Every figure traces to your files" in res.stdout


def build_variant(home, tmp_path, edit, name="Casey Rowan - Resume - Variant.docx"):
    spec = json.loads((home / APP / "resume.json").read_text())
    edit(spec)
    path = tmp_path / "variant.json"
    path.write_text(json.dumps(spec))
    out = home / APP / name
    run(home, tool("resume_tool.py"), "build", "My Files/Base Resumes/Base - Backend Developer.docx", path, out)
    return out


def first_bullets(spec):
    return [i for i in spec["sections"][0]["items"] if i["kind"] == "bullet"]


@pytest.mark.parametrize("text, expect", [
    ("Cut page load time by 37% with query fixes.", "Figure not in the master list"),
    ("Wrote Go services for the booking API.", "skills i don't have"),
    ("Charted clinic wait times from anonymized data for a research lab.", "--allow healthcare"),
    ("Deploy fixes to production every week.", "read-only"),
    ("Worked with Python, Django, and PostgreSQL.", "Oxford comma"),
    ("Named Gullwing Freight as a key account.", "customers or carriers"),
])
def test_checker_catches_problems(home, tmp_path, text, expect):
    out = build_variant(home, tmp_path, lambda s: first_bullets(s)[0].update(text=text))
    res = run(home, tool("check_application.py"), out, check=False)
    assert res.returncode == 1, res.stdout
    assert expect.lower() in res.stdout.lower(), res.stdout


def test_checker_allow_tag_permits_restricted_item(home, tmp_path):
    out = build_variant(home, tmp_path, lambda s: first_bullets(s)[0].update(
        text="Charted clinic wait times from anonymized data with Python and pandas for a faculty research lab."))
    res = run(home, tool("check_application.py"), out, "--allow", "healthcare", check=False)
    assert "--allow healthcare" not in res.stdout, res.stdout


@pytest.mark.parametrize("name, place", [
    ("Casey Rowan - Resume - Brightline Transit Labs Quebec.docx", "quebec"),
    ("Casey Rowan - Resume - Brightline Transit Labs Riverton.docx", "riverton"),
])
def test_checker_flags_places_in_file_names(home, tmp_path, name, place):
    out = build_variant(home, tmp_path, lambda s: None, name=name)
    res = run(home, tool("check_application.py"), out, check=False)
    assert f'place in it ("{place}")' in res.stdout, res.stdout


def test_checker_leaves_clean_file_names_alone(home, tmp_path):
    out = build_variant(home, tmp_path, lambda s: None, name="Casey Rowan - Resume - Brightline Transit Labs Backend.docx")
    res = run(home, tool("check_application.py"), out, check=False)
    assert "place in it" not in res.stdout, res.stdout


def test_scan_reads_a_simplify_style_list(home, tmp_path):
    """The internship feed reads the SimplifyJobs listings.json format (offline, from a local copy)."""
    now = int(__import__("time").time())
    listings = [
        {"company_name": "Brightline Transit Labs", "title": "Software Developer Intern", "locations": ["Riverton"],
         "url": "https://example.com/jobs/1", "date_posted": now, "active": True, "is_visible": True,
         "terms": ["Summer 2027"]},
        {"company_name": "Far Away Co", "title": "Software Developer Intern", "locations": ["Far City One"],
         "url": "https://example.com/jobs/2", "date_posted": now, "active": True, "is_visible": True,
         "terms": ["Summer 2027"]},
        {"company_name": "Closed Co", "title": "Software Developer Intern", "locations": ["Riverton"],
         "url": "https://example.com/jobs/3", "date_posted": now, "active": False, "is_visible": True,
         "terms": ["Summer 2027"]},
    ]
    data = tmp_path / "listings.json"
    data.write_text(json.dumps(listings))
    settings = home / "Kit" / "Tools" / "scan_settings.json"
    s = json.loads(settings.read_text())
    s["simplify"]["lists"] = [data.as_uri()]
    settings.write_text(json.dumps(s))
    (home / "Reports").mkdir(exist_ok=True)
    run(home, tool("tracker_tool.py"), "create")
    res = run(home, tool("scan_jobs.py"), "--feeds", "simplify", "--no-save")
    assert "https://example.com/jobs/1" in res.stdout, res.stdout
    assert "jobs/2" not in res.stdout and "jobs/3" not in res.stdout, res.stdout


def test_tracker_round_trip(home):
    run(home, tool("tracker_tool.py"), "create")
    assert run(home, tool("tracker_tool.py"), "add-job", "--set", "Company=Brightline Transit Labs",
               "--set", "Job Title=Junior Backend Developer").stdout.strip() == "1"
    run(home, tool("tracker_tool.py"), "update-job", "1", "--set", "Status=Applied", "--set", "Applied Date=2026-03-09")
    q = ["add-item", "--set", "What's Needed=Skill check: have you used Grafana?", "--set", "Type=Skill check",
         "--set", "Job #=1"]
    assert run(home, tool("tracker_tool.py"), *q).stdout.strip() == "1"
    assert run(home, tool("tracker_tool.py"), *q).stdout.strip() == "1"  # identical open item is merged
    rows = json.loads(run(home, tool("tracker_tool.py"), "find", "Jobs", "--where", "Status=Applied").stdout)
    assert [r["#"] for r in rows] == [1]
    assert "Applied     1" in run(home, tool("tracker_tool.py"), "count").stdout


def test_merge_tracker_plans_cell_changes(home):
    run(home, tool("tracker_tool.py"), "create")
    run(home, tool("tracker_tool.py"), "add-job", "--set", "Company=Example Co", "--set", "Job Title=Developer")
    shutil.copy(home / "Job Tracker.xlsx", home / "sent.xlsx")
    run(home, tool("tracker_tool.py"), "update-job", "1", "--set", "Status=Applied")
    shutil.copy(home / "Job Tracker.xlsx", home / "copy.xlsx")
    plan = run(home, tool("merge_tracker.py"), "sent.xlsx", "copy.xlsx").stdout
    assert "update-job 1" in plan and "Status=Applied" in plan


def test_privacy_scan_finds_planted_details(tmp_path):
    d = tmp_path / "share"
    d.mkdir()
    # built from parts so the repository itself never holds a planted detail
    phone = "(" + "212" + ") " + "448" + "-" + "9921"
    email = "jane.doe" + "@" + "realmail.test"
    path = "C:" + "\\Users\\" + "janedoe" + "\\Docs"
    (d / "notes.md").write_text(f"Call Jane Doe at {phone} or {email}, files in {path}\n")
    deny = tmp_path / "deny.txt"
    deny.write_text("Jane Doe\n")
    res = subprocess.run([sys.executable, "-I", str(KIT / "Tools" / "privacy_scan.py"), str(d), "--deny", str(deny)],
                         capture_output=True, text=True)
    assert res.returncode == 1
    for kind in ("term", "phone", "email", "home path"):
        assert f"FOUND {kind}" in res.stdout, res.stdout


def test_repository_has_no_contact_details_outside_the_examples():
    res = subprocess.run([sys.executable, "-I", str(KIT / "Tools" / "privacy_scan.py"), str(REPO)],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout


def test_project_instructions_match_the_template():
    """The block people paste into a project and the AGENTS.md/CLAUDE.md that setup writes stay the same."""
    template = (KIT / "Templates" / "Project Instructions - TEMPLATE.md").read_text(encoding="utf-8").strip()
    doc = (REPO / "docs" / "project-instructions.md").read_text(encoding="utf-8")
    block = doc.split("```\n", 1)[1].split("\n```", 1)[0].strip()
    assert block == template


def test_setup_guides_point_to_real_files():
    """Every kit file AGENTS.md or the setup agent names in backticks exists, and CLAUDE.md imports AGENTS.md."""
    import re
    assert "@AGENTS.md" in (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    missing = []
    for guide in (REPO / "AGENTS.md", KIT / "Agents" / "5 Kit and Setup.md", REPO / "README.md"):
        for name in re.findall(r"`([^`]+\.(?:md|json|py))`", guide.read_text(encoding="utf-8")):
            # Only paths inside the repository: kit files (named from the home folder or the repo) and docs.
            if not name.startswith(("Kit/", "Job Hunt/Kit/", "job-hunt/", "docs/", "tests/")):
                continue
            path = "job-hunt/" + name.removeprefix("Job Hunt/") if name.startswith(("Kit/", "Job Hunt/")) else name
            if not (REPO / path).exists():
                missing.append(f"{guide.name}: {name}")
    assert not missing, missing
