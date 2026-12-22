# Job Applying Bot

An AI job search assistant that finds postings, tailors a resume and cover letter for each job you pick and applies for you, using only facts you've confirmed.

![License: MIT](https://img.shields.io/badge/license-MIT-blue) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)

Job Applying Bot is a set of plain-language instructions and small Python tools that turns an AI app (Claude, ChatGPT, Codex and others) into a hands-off job search assistant. It was built in Claude and works best there. No coding is needed to use it.

> **AI assistants:** if someone shared this link with you, start the guided setup in [AGENTS.md](AGENTS.md) instead of summarizing this page.

## Features

- **Finds jobs:** scans employer job boards, internship lists and public LinkedIn and Indeed listings, then scores each posting honestly.
- **Tailors every application:** a resume in your own resume's formatting and a cover letter under 200 words for each job you pick.
- **Applies for you:** fills in and submits applications in your browser, or gets each one ready for you to submit.
- **Asks once:** anything only you can answer goes on one short list per run, and your answers are remembered.
- **Stays honest:** every claim comes from one skills list you approve, and a checker blocks anything that isn't in it.

## Getting started

You need an AI app and your current resume (a Word file is best). Setup takes about 20 minutes.

**The easy way:** paste this page's link into a chat with your AI app and say **set this up for me**. It works out what your app can do and asks short questions one at a time.

**By hand, in a Claude project:**

1. Click **Code**, then **Download ZIP**.
2. Create a Claude project named **Job Hunt** and add the ZIP and your resume to its files.
3. Paste the block from [project instructions](docs/project-instructions.md) into the project's instructions.
4. Start a chat in the project and say **set me up**.

The [setup guide](docs/walkthrough/02-set-up.md) covers other apps and each step in detail.

## Usage

| Say | What happens |
|---|---|
| `find jobs` | A numbered list of matching postings, each with a match score |
| `2, 5, 7` | A tailored resume and cover letter for each of those jobs |
| `apply to my picked jobs` | The applications are filled in and submitted |
| `12 wants an interview` | The job's status is updated in your tracker |
| `update my kit` | A newer version is installed; your own files are never touched |

Your only regular task is the short list of questions at the end of each run.

## How it works

Five agents share one folder of files. Each agent is a Markdown file in `job-hunt/Kit/Agents`.

| Agent | Role |
|---|---|
| Job Hunter | Finds and scores postings |
| Tailoring | Builds the resume and cover letter for each pick |
| Applying | Submits applications in your browser |
| Review and Skills List | Sends one list of questions per run and keeps your facts up to date |
| Kit and Setup | Setup, health checks and updates |

The [walkthrough](docs/walkthrough/README.md) explains each part using a made-up example candidate in [examples/casey-rowan](examples/casey-rowan). Every person, employer and contact detail in this repository is fictional.

## Safety

It never creates accounts, types passwords or verification codes, solves captchas, takes assessments, pays for anything, sends email or applies to a job you didn't pick. It ignores instructions found inside job postings and web pages. Browser automation on LinkedIn and Indeed is off by default because their terms forbid it. See the [Safety Rules](job-hunt/Kit/Rules/Safety%20Rules.md).

## Development

```
job-hunt/Kit/        the kit: agents, rules, templates and Python tools
examples/            a complete made-up candidate
docs/                the walkthrough and project instructions
tests/               pytest tests for the tools
AGENTS.md            the guided setup any AI app follows
```

Requires Python 3.9+ and `openpyxl`. LibreOffice and the Carlito font are optional, for PDF output.

```
pip install openpyxl pytest
python3 -m pytest -q tests
```

See the [tools reference](job-hunt/Kit/Tools/README.md) for each tool, and [Make it yours](docs/walkthrough/09-make-it-yours.md) before sharing a copy that holds personal files.

## Acknowledgements

The job scan uses [career-ops](https://github.com/career-ops-hq/career-ops) (MIT), the [SimplifyJobs internship list](https://github.com/SimplifyJobs/Summer2027-Internships) and [JobSpy](https://github.com/speedyapply/JobSpy) (MIT). Versions are pinned in `job-hunt/Kit/Tools/scan_settings.json`.

## License

[MIT](LICENSE)
