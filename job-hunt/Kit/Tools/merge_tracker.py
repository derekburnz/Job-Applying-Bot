"""Merge changes from a copy of Job Tracker.xlsx back into the main tracker, one cell at a time.

Use it when an apply run worked from a copy of the tracker on another computer (for example a
Remote Control session on your PC) while cloud threads kept writing the main one.

Usage (from the job hunt home folder):
  python3 -I "Kit/Tools/merge_tracker.py" SENT.xlsx COPY.xlsx [--apply]

SENT.xlsx is the snapshot copied to the other computer before the run (keep it in Reports as
"Tracker sent YYYYMMDD-HHMM.xlsx" and delete it once merged); COPY.xlsx is the tracker brought
back after it. Only cells the run changed (COPY differs from SENT) are written, one cell at a
time through Kit/Tools/tracker_tool.py, so rows other threads changed in the meantime keep their
other cells. Rows added in the copy (new jobs or Waiting On You items) are added with the tool.
Without --apply it only prints the plan.
"""
import subprocess
import sys

import openpyxl

TOOL = [sys.executable, "-I", "Kit/Tools/tracker_tool.py"]
SHEETS = {"Jobs": ("#", "update-job", "add-job"),
          "Waiting On You": ("#", "update-item", "add-item")}


def rows(path, sheet):
    ws = openpyxl.load_workbook(path, data_only=True)[sheet]
    it = ws.iter_rows(values_only=True)
    header = None
    for r in it:
        if r and r[0] == "#":
            header = list(r)
            break
    out = {}
    if header is None:
        return out
    for r in it:
        if not r or r[0] in (None, ""):
            continue
        d = {h: v for h, v in zip(header, r) if h}
        out[d["#"]] = d
    return out


def plan_changes(sent, copy):
    plan = []
    for sheet, (key, upd, add) in SHEETS.items():
        s, p = rows(sent, sheet), rows(copy, sheet)
        for num, prow in p.items():
            srow = s.get(num)
            if srow is None:
                sets = [f"{k}={v}" for k, v in prow.items() if k != key and v not in (None, "")]
                plan.append([add] + sum([["--set", x] for x in sets], []))
                continue
            sets = [f"{k}={'' if v is None else v}" for k, v in prow.items()
                    if k != key and v != srow.get(k)]
            if sets:
                plan.append([upd, str(num)] + sum([["--set", x] for x in sets], []))
    return plan


def main():
    args = [a for a in sys.argv[1:] if a != "--apply"]
    if len(args) != 2:
        sys.exit(__doc__)
    sent, copy = args
    apply = "--apply" in sys.argv
    plan = plan_changes(sent, copy)
    for cmd in plan:
        print(" ".join(repr(c) if " " in c else c for c in cmd))
        if apply:
            subprocess.run(TOOL + cmd, check=True)
    if not plan:
        print("No changes in the copy.")


if __name__ == "__main__":
    main()
