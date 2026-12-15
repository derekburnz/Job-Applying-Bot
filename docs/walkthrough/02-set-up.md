# 2. Set it up

About 20 minutes, most of it answering questions.

## What you need

- A paid Claude plan (Pro or Max) with Projects. Long apply runs use a lot of usage, so a higher tier helps.
- This repository as a ZIP: click the green **Code** button at the top of the repository page, then **Download ZIP**. No git or coding needed.
- Your current resume, ideally as a Word file (.docx).
- Optional but recommended: the Claude in Chrome extension (applying and sites that block the cloud), a computer you can link to the project or run Remote Control on (file uploads), and the Gmail, Google Calendar, Google Drive and Indeed connectors.

## Step 1: Make the project and add the kit

1. Create a Claude project named "Job Hunt".
2. Add the ZIP you downloaded to the project's files, as it is. You don't need to unzip or rename anything: on the first chat, Claude unpacks it, takes out the `job-hunt` folder and names it "Job Hunt". (If your project has a shared folder and you're comfortable with files, you can instead copy the `job-hunt` folder in yourself as "Job Hunt".)
3. Add your own documents too: your current resume (.docx if you have it), a LinkedIn profile export, transcripts or certificates. Setup reads them so you don't have to retype anything.

## Step 2: Paste the project instructions

Open the project's settings and paste the block from [docs/project-instructions.md](../project-instructions.md) into its instructions. It tells every chat to read `Kit/00 Coordinator.md` first, unpack the kit zip if needed, never invent facts and keep runs hands-off.

## Step 3: Connect what you'll use

- **Gmail and Google Calendar:** for Inbox and Outreach (job email, interview events). Drafts only; nothing is sent without you.
- **Google Drive:** a handy place to stage files for another computer.
- **Indeed connector:** Indeed's official search tool for Claude. Fine to use for searching; it returns full posting text.
- **Claude in Chrome:** lets a thread drive your real browser for applications.
- **Remote Control:** runs a session on your computer with your browser and files, for forms that need uploads.

## Step 4: Say "set me up"

In a new chat (or the Kit and Setup standing thread), say **set me up**. The Kit and Setup agent (`Kit/Agents/7 Kit and Setup.md`):

1. Creates My Files, Applications, Interview Prep and Reports, copies the templates and creates the tracker with `tracker_tool.py create`.
2. Tests the tools: Python, openpyxl, LibreOffice and the Carlito font for PDFs, Node and git for the employer scan.
3. Checks the browser and connectors.
4. Reads your documents and drafts your Master Skills List, then asks a few short batches of questions: what's confidential at each job, which claims are stronger than the real work, which skills are actually strong, what you never want written.
5. Builds your bases (or adopts your own .docx resume as the base) and checks them.
6. Asks your settings and targets, fills the target employers and the scan settings, and runs a test scan.
7. Offers to start the standing threads.

Progress is saved after every step in `My Files/Setup Status.md`, so a new chat picks up where the last one stopped ("continue setup").

## Updating later

When a newer version comes out, download the ZIP again, add it to the project and say **update my kit**. The Kit and Setup agent backs up your current Kit, swaps in the new one, keeps any changes you'd asked for, asks only about new settings listed in `Kit/VERSION.txt` and runs a health check. My Files, your applications, reports and the tracker are never touched.

## Step 5: Standing threads (optional, recommended)

If you want one thread per agent, ask for them at the end of setup. Each gets the exact title from the Coordinator's table (Job Hunter Agent, Tailoring Agent, Applying Agent, Review and Skills List Agent, Interview Coach Agent, Inbox and Outreach Agent, Kit and Setup Agent), and the Coordinator fills in their ids. From then on, nothing makes new threads: every request goes to its standing thread, and a thread that stops accepting messages gets one replacement with the same title.

## Try it without a project

If you're comfortable with a terminal, you can run every tool locally against the example person first:

```
cp -r job-hunt /tmp/try && cp -r examples/casey-rowan/* /tmp/try/ && cd /tmp/try
python3 Kit/Tools/tracker_tool.py create
python3 Kit/Tools/check_application.py "Applications/Brightline Transit Labs - Junior Backend Developer/Casey Rowan - Resume - Brightline Transit Labs.docx" \
  --keywords "Applications/Brightline Transit Labs - Junior Backend Developer/keywords.txt" \
  --posting "Applications/Brightline Transit Labs - Junior Backend Developer/posting.txt" --pages 1
```

Next: [The Master Skills List](03-master-skills-list.md).
