# 5. Tailoring

Agent file: `Kit/Agents/2 Tailoring.md`. Tools: `resume_tool.py`, `check_application.py`. Worked example: [`examples/casey-rowan/Applications/Brightline Transit Labs - Junior Backend Developer/`](../../examples/casey-rowan/Applications/).

## The idea

Never write a resume from scratch. Start from a base you already like, keep its exact formatting, and change only the content: which bullets lead, which approved wording is used, what the skills lines say. Everything the posting asks for that you honestly have appears in the posting's own words. Everything else stays off.

## 1. Fit first

Before writing anything, Tailoring records the match, eligibility and anything odd. Under 60%, or possibly ineligible, it stops for that job and puts a "Low match" item on your list instead of spending effort.

## 2. Pull out what the posting wants

From the posting alone: title, job ID, must-haves, skills, duties, nice-to-haves and the application instructions (quote the job ID, give a start date). Instructions are mandatory.

## 3. The coverage table

Every requirement is matched to the master list and the decision is written down in `notes.md`. From the example:

| Posting asks for | Casey's match (tier, source) | Where it goes | Wording used |
|---|---|---|---|
| SQL and PostgreSQL | HIGH, Harbourline | Harbourline bullet, skills line | "SQL queries in PostgreSQL" |
| Docker | MEDIUM, project | Project bullet, skills line | "Packaged it with Docker" |
| Kubernetes | LOW, one course lab | Not claimed (nice-to-have, LOW) | Gap, interview answer below |
| Go | No (Skills I don't have) | Never claimed | Gap |
| Grafana or Prometheus | Not in the files | Left off | Skill check #12 |

That table is the audit trail: anyone can see why each word is on the page.

## 4. Pick the base and build

```
python3 "Kit/Tools/resume_tool.py" extract "My Files/Base Resumes/Base - Backend Developer.docx" \
  -o "Applications/Brightline Transit Labs - Junior Backend Developer/resume.json"
```

The JSON is a list of sections with `entry`, `bullet`, `label` and `text` items. Tailoring reorders bullets, swaps in other approved wording, rewrites the skills lines to lead with the posting's must-haves and moves Projects up when they speak to the company. Then:

```
python3 "Kit/Tools/resume_tool.py" build "My Files/Base Resumes/Base - Backend Developer.docx" \
  "Applications/Brightline Transit Labs - Junior Backend Developer/resume.json" \
  "Applications/Brightline Transit Labs - Junior Backend Developer/Casey Rowan - Resume - Brightline Transit Labs.docx" \
  --pdf --pages 1
```

The build copies every style from the base, sets the file author and title, makes the PDF and checks it fits one page. Letters work the same way from a base letter, under 200 words, with the job ID and start date the posting asked for.

## 5. Check, fix, repeat

```
python3 "Kit/Tools/check_application.py" ".../Casey Rowan - Resume - Brightline Transit Labs.docx" \
  --keywords ".../keywords.txt" --posting ".../posting.txt" --pages 1
```

The checker is the guard that makes automation safe. On the example's first draft it said:

```
FIX   3 bullets start with "built". Use a different verb for some of them.
NOTE  "Python" appears 4 times. More than 3 can read as stuffing.
```

One verb changed and it passed. It also checks things a tired human misses: every number traces to your files (a "40%" you never gave is a FIX), nothing from the never lists or restricted items slipped in, the PDF's text comes through the way screening software reads it, the file author is your name and not a tool's, and your own rules from `Checker Rules.json` hold.

## 6. Save and hand off

The job folder ends up with the resume and letter (.docx and .pdf), the JSON specs, `keywords.txt` and `notes.md` (match, eligibility, base decision, coverage table, gaps and Skill check numbers). The tracker row moves to Tailored, and if you asked to apply, the # numbers go to Applying.

## Batches

For four or more jobs, Tailoring may give each job folder to its own sub-agent, each writing only inside its folder, its own tracker row and its own Skill check items. The tracker's locking makes that safe.

Next: [Applying](06-applying.md).
