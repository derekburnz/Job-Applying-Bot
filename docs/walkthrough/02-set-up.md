# 2. Set it up

About 20 minutes, most of it answering short questions one at a time.

## The easy way: paste the link

Paste this repository's link into a chat with your AI app and say **set this up for me**. The AI reads [AGENTS.md](../../AGENTS.md) (Claude reads it through [CLAUDE.md](../../CLAUDE.md)), works out what your app can do and picks one of three paths:

| Your app can | Path | What happens |
|---|---|---|
| Work with files and run code (Claude Code, Cowork, Codex, Cursor, Gemini CLI, a project with a shared folder) | Full setup | It downloads the kit into a Job Hunt folder, adds instruction files so the app follows the kit whenever it's opened there, then runs setup |
| Run code, but keeps files only in a project (the Claude or ChatGPT app) | Set up a project | It walks you through making a project and pasting the instructions, one step per message, or does the download itself when it can |
| Only chat | Chat-only | A lighter version: it builds your skills list in the chat and writes each resume and cover letter; you submit them |

If its tools don't settle which app you're in, it asks one question: "Which app are you using to talk to me right now?" with four numbered answers. It also checks whether it can drive a browser. Without one, Applying prepares each application (link, files and every answer in order) and you press Submit.

How it talks during setup (Kit and Setup's "How setup talks"): one short question per message, each with a suggested answer you can accept with "ok", no jargon, and all the file, tool and install work done quietly. You see four steps: your resume, your details, what you're looking for, done. About ten questions in all; everything else keeps a sensible default and is asked later only if a form needs it.

The rest of this chapter is the same setup done by hand in a Claude project.

## What you need

- An AI app. Claude (Pro or Max) with Projects is what the kit was built in. Long apply runs use a lot of usage, so a higher tier helps.
- This repository as a ZIP: click the green **Code** button at the top of the repository page, then **Download ZIP**. No git or coding needed.
- Your current resume, ideally as a Word file (.docx).
- Optional but recommended: a browser tool such as the Claude in Chrome extension (applying and sites that block the cloud), a computer you can link to the project or run Remote Control on (file uploads), and the Google Drive and Indeed connectors.

## Step 1: Make the project and add the kit

1. Create a Claude project named "Job Hunt".
2. Add the ZIP you downloaded to the project's files, as it is. You don't need to unzip or rename anything: on the first chat, Claude unpacks it, takes out the `job-hunt` folder and names it "Job Hunt". (If your project has a shared folder and you're comfortable with files, you can instead copy the `job-hunt` folder in yourself as "Job Hunt".)
3. Add your own documents too: your current resume (.docx if you have it), a LinkedIn profile export, transcripts or certificates. Setup reads them so you don't have to retype anything.

## Step 2: Paste the project instructions

Open the project's settings and paste the block from [docs/project-instructions.md](../project-instructions.md) into its instructions. It tells every chat to read `Kit/00 Coordinator.md` first, unpack the kit zip if needed, never invent facts and keep runs hands-off.

## Step 3: Connect what you'll use

- **Google Drive:** a handy place to stage files for another computer.
- **Indeed connector:** Indeed's official search tool for Claude. Fine to use for searching; it returns full posting text.
- **Claude in Chrome:** lets a thread drive your real browser for applications.
- **Remote Control:** runs a session on your computer with your browser and files, for forms that need uploads.

## Step 4: Say "set me up"

In a new chat (or the Kit and Setup standing thread), say **set me up**. The Kit and Setup agent (`Kit/Agents/5 Kit and Setup.md`):

0. Works out what the app can do (files, code, browser, separate chats) and records it.
1. Creates My Files, Applications, Role Resumes and Reports, copies the templates and creates the tracker with `tracker_tool.py create`.
2. Tests the tools quietly: Python, openpyxl, LibreOffice and the Carlito font for PDFs, Node and git for the employer scan.
3. Checks the browser and connectors.
4. Reads your documents and drafts your Master Skills List, then asks about ten short questions, one per message: is the summary of your resume right, are your strongest skills right, is anything worded stronger than the real work, what should never be mentioned, what jobs, what level, where, can you work there, and whether it should submit for you.
5. Builds your bases (or adopts your own .docx resume as the base) and checks them.
6. Fills the target employers and the scan settings from your answers and runs a test scan.
7. Starts the standing threads when the app allows it.

Progress is saved after every step in `My Files/Setup Status.md`, so a new chat picks up where the last one stopped ("continue setup").

## Updating later

When a newer version comes out, download the ZIP again, add it to the project and say **update my kit**. The Kit and Setup agent backs up your current Kit, swaps in the new one, keeps any changes you'd asked for, asks only about new settings listed in `Kit/VERSION.txt` and runs a health check. My Files, your applications, reports and the tracker are never touched.

## Step 5: Standing threads (optional, recommended)

If you want one thread per agent, ask for them at the end of setup. Each gets the exact title from the Coordinator's table (Job Hunter Agent, Tailoring Agent, Applying Agent, Review and Skills List Agent, Kit and Setup Agent), and the Coordinator fills in their ids. From then on, nothing makes new threads: every request goes to its standing thread, and a thread that stops accepting messages gets one replacement with the same title.

## Try it without a project

If you're comfortable with a terminal, you can run every tool locally against the made-up example candidate first. You need Python 3.9+ and `pip install openpyxl`; LibreOffice and the Carlito font (`apt-get install libreoffice-writer fonts-crosextra-carlito poppler-utils`) add PDFs and exact page counts, and without them the tools estimate.

```
# a scratch home folder with the kit and the made-up candidate
cp -r job-hunt /tmp/try && cp -r examples/casey-rowan/* /tmp/try/ && cd /tmp/try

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

Next: [The Master Skills List](03-master-skills-list.md).
