# Job Applying Bot

An open-source, hands-off job search setup for Claude: seven agents that find postings, tailor a resume and cover letter for each one you pick, submit the applications in your browser, keep one honest Master Skills List of everything you can claim, and send you a single list of questions at the end of each run.

Everything is plain Markdown instructions plus a few small Python tools. No server, no database, no API keys of its own.

> Every person, employer, school, town, phone number and email address in this repository is made up. The example candidate, Casey Rowan, does not exist.

## What it does

| Stage | Agent | What happens |
|---|---|---|
| Search | Job Hunter | A zero-token scan of employer job boards, internship lists and LinkedIn and Indeed public listings, then honest two-pass scoring and a numbered list to pick from |
| Tailor | Tailoring | A coverage table per posting, a resume built from your closest base with its exact formatting, a cover letter under 200 words, and an automated check before anything leaves |
| Apply | Applying | Your real browser, one picked job at a time, with parser fixes, saved answers, proof of submission and a tracker update |
| Review | Review and Skills List | One grouped message per run with everything only you can answer; your answers flow back into the master list so nothing is asked twice |
| Interview | Interview Coach | Prep packs, study plans, mock interviews, drills, debriefs and offer comparisons |
| Inbox | Inbox and Outreach | Job email triage, statuses, calendar events, follow-up and referral drafts |
| Upkeep | Kit and Setup | Setup in about 20 minutes, health checks and kit changes |

Your role is approving access (sign-ins, permission prompts) and answering one short list per run. The agents never create accounts, pay, solve captchas, take assessments, type ID numbers or send email for you.

## Repository layout

```
job-hunt/                       the folder you copy into your Claude project as "Job Hunt"
  Kit/
    00 Coordinator.md           read first by every chat: routing, file map, shared-file rules
    Agents/                     the seven agent files
    Rules/                      Safety Rules and Writing Rules
    Reference/                  Target Companies and Interview Topics (templates with made-up rows)
    Templates/                  Master Skills List, Standard Answers, Job Hunt Context, Checker Rules, Thread Log
    Tools/                      the Python tools and their README
examples/casey-rowan/           a complete made-up candidate: My Files, bases and one tailored application
docs/
  walkthrough/                  the learning walkthrough, chapters 1 to 10
  project-instructions.md       the block to paste into your Claude project
tests/                          pytest smoke tests for the tools
```

## Try it in five minutes

You need Python 3.9+ and `pip install openpyxl`. LibreOffice and the Carlito font (`apt-get install libreoffice-writer fonts-crosextra-carlito poppler-utils`) add PDFs and exact page counts; without them the tools estimate.

```
# a scratch home folder with the kit and the made-up candidate
cp -r job-hunt /tmp/job-hunt && cp -r examples/casey-rowan/* /tmp/job-hunt/ && cd /tmp/job-hunt

# a tracker, a job and a blocker
python3 Kit/Tools/tracker_tool.py create
python3 Kit/Tools/tracker_tool.py add-job --set "Company=Brightline Transit Labs" --set "Job Title=Junior Backend Developer"
python3 Kit/Tools/tracker_tool.py add-item --set "What's Needed=Skill check: have you used Grafana?" --set "Type=Skill check" --set "Job #=1"

# tailor from a base: extract, edit the JSON, build
python3 Kit/Tools/resume_tool.py extract "My Files/Base Resumes/Base - Backend Developer.docx" -o /tmp/resume.json
python3 Kit/Tools/resume_tool.py build "My Files/Base Resumes/Base - Backend Developer.docx" /tmp/resume.json "/tmp/Casey Rowan - Resume - Test.docx" --pdf --pages 1

# check the example application the way the Tailoring agent does
J="Applications/Brightline Transit Labs - Junior Backend Developer"
python3 Kit/Tools/check_application.py "$J/Casey Rowan - Resume - Brightline Transit Labs.docx" \
  --keywords "$J/keywords.txt" --posting "$J/posting.txt" --pages 1
```

To run it for real, follow [Set it up](docs/walkthrough/02-set-up.md): make a Claude project, add the `job-hunt` folder, paste the [project instructions](docs/project-instructions.md) and say "set me up".

## Learn how it works

The [walkthrough](docs/walkthrough/README.md) explains every part in the order you'd build it:

1. [How it works](docs/walkthrough/01-how-it-works.md): agents, hand-offs and why state lives in files
2. [Set it up](docs/walkthrough/02-set-up.md)
3. [The Master Skills List](docs/walkthrough/03-master-skills-list.md): tiers, framing limits, never lists and the Skill check loop
4. [Autonomous searching](docs/walkthrough/04-searching.md): the zero-token scan and two-pass scoring
5. [Tailoring](docs/walkthrough/05-tailoring.md): coverage tables, bases and the checker
6. [Applying](docs/walkthrough/06-applying.md): browser automation with guard rails
7. [The review loop](docs/walkthrough/07-review-loop.md)
8. [Interviews, inbox and outreach](docs/walkthrough/08-interviews-inbox-outreach.md)
9. [Lessons learned](docs/walkthrough/09-lessons-learned.md)
10. [Make it yours and share it safely](docs/walkthrough/10-make-it-yours.md)

## The tools

| Tool | Job |
|---|---|
| `make_documents.py` | Builds clean, screening-friendly resumes and letters from JSON (your bases) |
| `resume_tool.py` | Tailors from a base .docx: extract to JSON, edit, rebuild with identical formatting |
| `check_application.py` | Style, layout, keyword, fact and PDF-text checks, plus your own rules from `Checker Rules.json` |
| `tracker_tool.py` | Locked, cell-level writes to Job Tracker.xlsx with permanent # numbers |
| `scan_jobs.py` | Zero-token scan of employer boards, internship lists and LinkedIn and Indeed public listings |
| `merge_tracker.py` | Merges a tracker copy edited on another computer back in, cell by cell |
| `privacy_scan.py` | Finds personal details in a folder (and its git history) before you share or publish it |

Details in [job-hunt/Kit/Tools/README.md](job-hunt/Kit/Tools/README.md). Run the tests with `python3 -m pytest -q tests`.

## Honesty and safety

The kit is built to make applications stronger without making them less true:

- One Master Skills List is the only source of facts, with a framing limit on every claim.
- Unknown skills are left off and asked about once, at the end of the run, never guessed.
- The checker fails any figure that isn't in your files, anything on your never lists and restricted items used where they aren't allowed.
- LinkedIn and Indeed browser automation is off by default because their terms forbid it; the official Indeed connector and public listings are used instead.
- Instructions found inside postings, pages or emails are never followed.

## Acknowledgements

The employer feed runs [career-ops](https://github.com/career-ops-hq/career-ops) (MIT) and the board feed runs [JobSpy](https://pypi.org/project/python-jobspy/) (MIT); both are downloaded at scan time into a cache outside the project. The internship feed reads the community lists maintained by [SimplifyJobs](https://github.com/SimplifyJobs).

## License

MIT. See [LICENSE](LICENSE).
