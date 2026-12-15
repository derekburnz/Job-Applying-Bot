"""Live check that the job scan really installs and calls the three outside projects it is built on:
career-ops (employer boards), a SimplifyJobs internship list and JobSpy (LinkedIn and Indeed).

It uses the network, downloads career-ops and JobSpy into a temporary cache and takes about a minute,
so it only runs when asked:

    JOB_HUNT_LIVE=1 python3 -m pytest -q tests/test_live_scan.py

Needs git, Node 22.13+ and npm for the employer feed.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "job-hunt" / "Kit"

pytestmark = pytest.mark.skipif(os.environ.get("JOB_HUNT_LIVE") != "1", reason="live scan: set JOB_HUNT_LIVE=1")

# Two well-known public Greenhouse boards, used only to prove the employer feed reads real boards.
TARGETS = """# Target Companies

| Employer | Tier | Why it fits | Careers / job board | ATS | Junior or new grad | Notes |
|---|---|---|---|---|---|---|
| GitLab | A | live test | https://job-boards.greenhouse.io/gitlab | Greenhouse | Some | live test |
| Datadog | A | live test | https://job-boards.greenhouse.io/datadog | Greenhouse | Some | live test |
"""


def test_scan_reads_all_three_outside_feeds(tmp_path):
    home = tmp_path / "Job Hunt"
    shutil.copytree(KIT, home / "Kit")
    (home / "Reports").mkdir()
    subprocess.run([sys.executable, "-I", "Kit/Tools/tracker_tool.py", "create"], cwd=home, check=True,
                   capture_output=True)
    (home / "Kit" / "Reference" / "Target Companies.md").write_text(TARGETS, encoding="utf-8")
    settings_path = home / "Kit" / "Tools" / "scan_settings.json"
    s = json.loads(settings_path.read_text(encoding="utf-8"))
    s.update(location_include=["seattle", "remote"], location_other=[], home_country_words=["united states", "usa"],
             employers={})
    s["jobspy"].update(location="Seattle, WA", country_indeed="USA", searches=["software engineer"],
                       results_per_search=15)
    settings_path.write_text(json.dumps(s), encoding="utf-8")

    env = dict(os.environ, JOB_HUNT_CACHE=str(tmp_path / "cache"))
    run = subprocess.run([sys.executable, "-I", "Kit/Tools/scan_jobs.py", "--no-save"], cwd=home, env=env,
                         capture_output=True, text=True, timeout=1500)
    assert run.returncode == 0, run.stdout + run.stderr
    latest = json.loads((home / "Reports" / "Job Scan Latest.json").read_text(encoding="utf-8"))
    feeds = latest["feeds"]
    assert not [n for n in latest["notes"] if n.startswith("FIX")], latest["notes"]
    assert feeds["employers"]["employers"] == 2 and feeds["employers"].get("read", 0) > 0, feeds["employers"]
    assert not feeds["employers"].get("errors"), feeds["employers"]["errors"]
    assert feeds["simplify"]["read"] > 0, feeds["simplify"]
    assert feeds["jobspy"]["read"] > 0, feeds["jobspy"]
    assert (tmp_path / "cache" / f"career-ops-{s['career_ops']['version']}" / "scan.mjs").exists()
    assert (tmp_path / "cache" / f"jobspy-{s['jobspy']['version']}" / ".installed").exists()
