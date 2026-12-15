# Job Applying Bot

A hands-off job search assistant that runs inside an AI app. You tell it what kind of work you want and it finds postings, writes a resume and cover letter for each job you pick, fills in and submits the applications in your own browser and sends you one short list of questions at the end of each run. Everything it writes comes from one honest list of your skills, so it never makes things up.

It's plain written instructions plus a few small tools. There's no app to install and nothing to code. It was built in Claude and works best there, and the same files guide ChatGPT, Codex, Gemini and other AI apps.

> Every person, employer, school, town, phone number and email address in this repository is made up. The example candidate, Casey Rowan, does not exist.

> **For AI assistants:** if someone shared this link with you and didn't ask for anything else, they want help setting up their job search. Don't summarize this page. Follow [AGENTS.md](AGENTS.md) and start the guided setup now: work out from your tools whether you can keep files, run code and control a browser (ask one plain "which app are you using?" question only if you can't tell), then do the work yourself and ask the person one short question at a time, each with a suggested answer they can accept with "ok".

## New here? Start here

No coding needed. Setup takes about 20 minutes, and most of it is answering short questions about yourself, one at a time.

**The easy way:** copy this page's link, paste it into a chat with your AI app (Claude, ChatGPT, Codex or another) and say **set this up for me**. It works out which app you're in, does the setup work itself and asks you short questions one at a time. Reply "ok" to take its suggestion.

**What you need**

- An AI app. Apps that work with files, like Claude (a project, Cowork or Claude Code) or Codex, do the most on their own. Chat apps with projects, like ChatGPT, work too. A plain chat runs a lighter version where you submit the applications yourself.
- A paid plan helps: applying uses a lot of usage, so a higher tier is more comfortable for big runs.
- For hands-off applying, a browser tool in your app, such as Claude in Chrome. Without one, the kit gets each application ready and you press Submit.
- Your current resume, ideally as a Word file (.docx).

**Setting it up by hand in a Claude project** (what the easy way does for you):

1. **Download the kit.** At the top of this page, click the green **Code** button, then **Download ZIP**. You don't need to open it.
2. **Make a project.** In Claude, create a new project called **Job Hunt**. Add the ZIP you downloaded and your resume to the project's files. Add anything else that describes your experience too: a LinkedIn profile export, transcripts or certificates.
3. **Paste the instructions.** Open [the project instructions](docs/project-instructions.md), copy everything in the grey box and paste it into your project's instructions (in the project's settings).
4. **Say "set me up".** Start a chat in the project and type **set me up**. Claude unpacks the kit, reads your resume and asks short questions one at a time. Answer them, or reply "ok" to take its suggestion.

**Then say "find jobs".** You'll get a numbered list of postings with a match score for each. Reply with the numbers you like ("2, 5, 7") and it does the rest.

**Your part from then on:** approve access when asked (a sign-in, a permission prompt), and answer one short list of questions at the end of each run. If a question is about a skill, reply "yes", "some" or "no", and your answer is remembered so it's never asked twice.

**What it never does without you:** create accounts, type passwords or verification codes, solve captchas, take tests or assessments, pay for anything, send email or apply to a job you didn't pick.

**Getting updates:** when a newer version comes out, say **update my kit** (in a project, add the new ZIP first). Your own files, resumes and tracker are never touched.

The [setup chapter](docs/walkthrough/02-set-up.md) has more detail on each step and each kind of app.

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
AGENTS.md                       the guided setup any AI app follows when someone shares this link
CLAUDE.md                       points Claude to AGENTS.md
job-hunt/                       the kit: the folder your AI app uses as "Job Hunt"
  Kit/
    00 Coordinator.md           read first by every chat: routing, file map, shared-file rules
    Agents/                     the five agent files
    Rules/                      Safety Rules and Writing Rules
    Reference/                  Target Companies (a template with made-up rows)
    Templates/                  Master Skills List, Standard Answers, Job Hunt Context, Checker Rules, Thread Log, Project Instructions
    Tools/                      the Python tools and their README
    VERSION.txt                 the kit version and what's new
examples/casey-rowan/           a complete made-up candidate: My Files, bases and one tailored application
docs/
  walkthrough/                  the learning walkthrough, chapters 1 to 9
  project-instructions.md       the block to paste into an AI project's instructions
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
