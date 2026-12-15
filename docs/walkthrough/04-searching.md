# 4. Autonomous searching

Agent file: `Kit/Agents/1 Job Hunter.md`. Tool: `Kit/Tools/scan_jobs.py`.

## Start with zero tokens

Reading hundreds of postings with a model is slow and expensive. The scan does the first pass with no AI at all:

```
python3 "Kit/Tools/scan_jobs.py"
```

It reads three free feeds:

1. **Employer boards** from `Kit/Reference/Target Companies.md`, through the open-source [career-ops](https://github.com/career-ops-hq/career-ops) portal scanner, which knows how to read Workday, Greenhouse, Lever, Ashby, iCIMS, SmartRecruiters, Workable, BambooHR, Oracle and Eightfold boards directly. A job found here is live.
2. **Community internship lists** such as the [SimplifyJobs](https://github.com/SimplifyJobs/Summer2027-Internships) list, read from its listings.json (useful for students).
3. **LinkedIn and Indeed public listings** through [JobSpy](https://github.com/speedyapply/JobSpy): no login and nothing in your browser.

The scan downloads career-ops and JobSpy itself on first use, at the versions pinned in `scan_settings.json`, into a cache outside your files.

Then it filters by title words (levels in, senior and off-focus roles out), by location, drops anything already in the tracker or shown in an earlier scan and prints one list grouped by employer. A typical run reads over a thousand postings in about two minutes and keeps a few dozen.

Tune it in `Kit/Tools/scan_settings.json`: `title_include` sets the levels you want, `title_exclude` encodes your role focus, `location_include` and `home_country_words` set your area, and `jobspy.searches` sets the board searches.

## Triage, then read

Job Hunter triages the scan list by title and opens only postings that could fit. When a posting blocks the cloud it tries a public mirror and the Indeed connector, then your browser through Claude in Chrome. It never asks you to paste a posting.

Each kept posting must be current, inside your limits (location, commute, work mode, pay floor), at your level, eligible, not a scam and not a duplicate.

## Honest scoring in two passes

Scoring after reading your files pulls the weights toward what you have. So the posting is weighed first:

- **Pass 1, the posting only.** Each requirement is must-have or nice-to-have, with its evidence: *stated* (the posting says required, or it's in the title), *structural* (under a Requirements heading or repeated in the duties) or *guessed*. A guessed item is always a nice-to-have.
- **Pass 2, your files.** HIGH = 1, MEDIUM = 0.75, LOW = 0.5, learnable in a week = 0.25, missing = 0. Nice-to-haves count half. Weights never change in pass 2.

The result is rounded to 5 and comes with a confidence (High, Medium, Low) and up to three checks that could change it. From the example's notes:

> Match: 80% (High confidence). Every must-have is HIGH or MEDIUM in the master list. The nice-to-haves are where the gaps are.

## The list you see

```
12. Junior Backend Developer, Brightline Transit Labs (Riverton, hybrid) · Full-time · Match 80% (High) · Eligible: Yes
    Base: Backend Developer · Letter: required · Company site (Greenhouse, no account) · Closes Mar 20
    Why: Python, Django, PostgreSQL and pytest cover 5 of 6 must-haves. Missing: Kubernetes (LOW).
```

Every job is in the tracker before you see it, so its number is permanent. Reply "12, 15" to pick. Picks get a job folder with the full posting saved as `posting.txt` (postings disappear, and Tailoring, and you if an interview comes, need the exact words), and go to Tailoring in one message.

**Auto-pick** (off by default) picks jobs at or above a match you set, up to a daily cap, never a "Check" job or a current-employer posting.

## It learns

Employers that respond move up a tier. New employers you apply to are added with their ATS link so the next scan reads them. A role family that keeps scoring under 50% gets flagged once in the run summary.

Next: [Tailoring](05-tailoring.md).
