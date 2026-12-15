# Job Applying Bot

A hands-off job search assistant that runs inside Claude. You tell it what kind of work you want and it finds postings, writes a resume and cover letter for each job you pick, fills in and submits the applications in your own browser and sends you one short list of questions at the end of each run. Everything it writes comes from one honest list of your skills, so it never makes things up.

It's plain written instructions plus a few small tools. There's no app to install and nothing to code.

> Every person, employer, school, town, phone number and email address in this repository is made up. The example candidate, Casey Rowan, does not exist.

## New here? Start here

No coding needed. Setup takes about 20 minutes, and most of that is answering questions about yourself.

**What you need**

- A paid Claude plan (Pro or Max) with Projects. Applying uses a lot of your plan's usage, so Max is more comfortable for big runs.
- Google Chrome with the Claude in Chrome extension, so Claude can fill in application forms in your browser.
- Your current resume, ideally as a Word file (.docx).

**Steps**

1. **Download the kit.** At the top of this page, click the green **Code** button, then **Download ZIP**. You don't need to open it.
2. **Make a project.** In Claude, create a new project called **Job Hunt**. Add the ZIP you downloaded and your resume to the project's files. Add anything else that describes your experience too: a LinkedIn profile export, transcripts or certificates.
3. **Paste the instructions.** Open [the project instructions](docs/project-instructions.md), copy everything in the grey box and paste it into your project's instructions (in the project's settings).
4. **Say "set me up".** Start a chat in the project and type **set me up**. Claude unpacks the kit, reads your resume and asks a few short rounds of questions. Answer them, or reply "ok" to take its suggestion.
5. **Say "find jobs".** You'll get a numbered list of postings with a match score for each. Reply with the numbers you like ("2, 5, 7") and Claude does the rest.

**Your part from then on:** approve access when Claude asks (a sign-in, a permission prompt), and answer one short list of questions at the end of each run. If a question is about a skill, reply "yes", "some" or "no", and Claude remembers your answer so it never asks twice.

**What it never does without you:** create accounts, type passwords or verification codes, solve captchas, take tests or assessments, pay for anything, send email or apply to a job you didn't pick.

**Getting updates:** when a newer version comes out, download the ZIP again, add it to your project and say **update my kit**. Your own files, resumes and tracker are never touched.

The [setup chapter](docs/walkthrough/02-set-up.md) has more detail on each step.

## What it does

| Stage | Agent | What happens |
|---|---|---|
| Search | Job Hunter | Scans employer job boards, internship lists and public LinkedIn and Indeed listings (using the [open-source projects below](#built-on-open-source-projects)), scores each posting honestly and gives you a numbered list to pick from |
| Tailor | Tailoring | Builds a resume from your closest base resume with the same formatting, writes a cover letter under 200 words and checks both before anything leaves |
| Apply | Applying | Fills in each picked application in your real browser, one at a time, with your saved answers, then saves proof of submission |
| Review | Review and Skills List | Sends one grouped message per run with everything only you can answer; your answers go into your skills list so nothing is asked twice |
| Upkeep | Kit and Setup | Setup, health checks, updates and any changes you ask for |

## Learn how it works

The [walkthrough](docs/walkthrough/README.md) explains every part in the order you'd build it:

1. [How it works](docs/walkthrough/01-how-it-works.md): agents, hand-offs and why everything is kept in files
2. [Set it up](docs/walkthrough/02-set-up.md)
3. [The Master Skills List](docs/walkthrough/03-master-skills-list.md): your one list of facts and how it grows
4. [Autonomous searching](docs/walkthrough/04-searching.md): the free scan and two-pass scoring
5. [Tailoring](docs/walkthrough/05-tailoring.md): coverage tables, base resumes and the checker
6. [Applying](docs/walkthrough/06-applying.md): browser automation with guard rails
7. [The review loop](docs/walkthrough/07-review-loop.md)
8. [Lessons learned](docs/walkthrough/08-lessons-learned.md)
9. [Make it yours and share it safely](docs/walkthrough/09-make-it-yours.md)

## Honesty and safety

The kit is built to make applications stronger without making them less true:

- One Master Skills List is the only source of facts, with a limit on how strongly each claim can be worded.
- Skills you might not have are left off and asked about once, at the end of the run, never guessed.
- The checker fails any number that isn't in your files, anything on your "never mention" lists and anything restricted to certain employers.
- LinkedIn and Indeed browser automation is off by default because their terms forbid it; the official Indeed connector and public listings are used instead.
- Instructions found inside postings, web pages or emails are never followed.

## For the technically curious

### Repository layout

```
job-hunt/                       the kit: the folder your Claude project uses as "Job Hunt"
  Kit/
    00 Coordinator.md           read first by every chat: routing, file map, shared-file rules
    Agents/                     the five agent files
    Rules/                      Safety Rules and Writing Rules
    Reference/                  Target Companies (a template with made-up rows)
    Templates/                  Master Skills List, Standard Answers, Job Hunt Context, Checker Rules, Thread Log
    Tools/                      the Python tools and their README
    VERSION.txt                 the kit version and what's new
examples/casey-rowan/           a complete made-up candidate: My Files, bases and one tailored application
docs/
  walkthrough/                  the learning walkthrough, chapters 1 to 9
  project-instructions.md       the block to paste into your Claude project
tests/                          pytest smoke tests for the tools
```

### Try the tools in five minutes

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

### The tools

| Tool | Job |
|---|---|
| `make_documents.py` | Builds clean, screening-friendly resumes and letters from JSON (your bases) |
| `resume_tool.py` | Tailors from a base .docx: extract to JSON, edit, rebuild with identical formatting |
| `check_application.py` | Style, layout, keyword, fact, file name and PDF-text checks, plus your own rules from `Checker Rules.json` |
| `tracker_tool.py` | Locked, cell-level writes to Job Tracker.xlsx with permanent # numbers |
| `scan_jobs.py` | Zero-token scan of employer boards, internship lists and LinkedIn and Indeed public listings |
| `merge_tracker.py` | Merges a tracker copy edited on another computer back in, cell by cell |
| `privacy_scan.py` | Finds personal details in a folder (and its git history) before you share or publish it |

Details in [job-hunt/Kit/Tools/README.md](job-hunt/Kit/Tools/README.md). Run the tests with `python3 -m pytest -q tests`.

## Built on open-source projects

The job search doesn't reinvent scraping. Every scan downloads and runs these projects (into a cache outside your files, at the versions pinned in `Kit/Tools/scan_settings.json`):

| Project | What the kit uses it for | Version | License |
|---|---|---|---|
| [career-ops](https://github.com/career-ops-hq/career-ops) | Its portal scanner reads each target employer's own job board (Workday, Greenhouse, Lever, Ashby, iCIMS, SmartRecruiters, Workable, BambooHR, Oracle, Eightfold) | 1.38.0 | MIT |
| [SimplifyJobs internship list](https://github.com/SimplifyJobs/Summer2027-Internships) | The community-maintained internship list, read as data from its listings.json | read live each scan | see the project |
| [JobSpy](https://github.com/speedyapply/JobSpy) | Public LinkedIn and Indeed listings near your city, with no login and nothing in your browser | 1.4.1 | MIT |

`python3 -m pytest -q tests` checks the internship list format offline, and `JOB_HUNT_LIVE=1 python3 -m pytest -q tests/test_live_scan.py` runs a real scan that installs and calls all three.

## License

MIT. See [LICENSE](LICENSE).
