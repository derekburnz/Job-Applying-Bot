# 1. How it works

The kit turns a job search into a pipeline that Claude runs while you do other things. You approve access (sign-ins, permission prompts) and answer one short list at the end of each run. Everything else, from finding postings to submitting applications, is done by five agents that follow plain Markdown instructions.

## The five agents

| Agent | What it owns |
|---|---|
| Job Hunter | Finding postings, checking they're open, scoring them and saving the ones you pick |
| Tailoring | A resume and cover letter per pick, built from your bases and checked by a script |
| Applying | Submitting picked jobs in your browser, with proof saved for each one |
| Review and Skills List | The Waiting On You list, the end-of-run review and your Master Skills List |
| Kit and Setup | Setup, health checks, updates and changes to the kit itself |

Each agent is one file in `job-hunt/Kit/Agents/`. The agents never talk to the hiring side on their own: they draft, fill and submit only what you picked, and they never create accounts, pay, solve captchas or send email without you (`Kit/Rules/Safety Rules.md`).

## The hand-off chain

```mermaid
flowchart LR
    JH[Job Hunter] -- "picked #s" --> T[Tailoring]
    T -- "tailored #s" --> A[Applying]
    A -- "run #s" --> R[Review and Skills List]
    R -- "rebuilds" --> T
    R -- "unblocked jobs" --> A
```

A full run ("find and apply") starts at Job Hunter and travels to Review and Skills List, which sends you one grouped message. Your reply to that message is the only thing the pipeline waits for, and it waits without blocking anything else. When an employer gets back to you, tell Claude ("12 wants an interview") and it updates the job's status in the tracker.

## State lives in files, not chat

Chats get long, get summarized and sometimes stop. Files don't. Everything an agent needs to pick up work is in the home folder:

```
Job Hunt/
  Kit/                    instructions, rules, templates and tools (the kit itself)
  My Files/               your facts: Master Skills List, context file, Standard Answers, Checker Rules, bases
  Job Tracker.xlsx        Jobs, Waiting On You and Portal Accounts sheets
  Applications/           one folder per picked job: posting, notes, resume, letter, proof
  Reports/                scan results and one log per agent thread
```

Three rules keep it consistent when several agents work at once:

1. **The tracker is written only through `tracker_tool.py`.** It locks the file, reloads it, changes only the cells named and hands out the # numbers. Two agents can't overwrite each other, and every job and blocker keeps one number forever, so "apply to 12" means the same thing in every chat.
2. **Facts come only from My Files.** Agents never fill a gap with a guess. A missing answer becomes an item on the Waiting On You list and the run keeps going.
3. **Every thread logs one dated line per task** in `Reports/Thread Log - <agent>.md`. A replacement thread reads the top ten lines and carries on.

## Hands-off, but never out of control

The design goal is that you never babysit a run, yet nothing irreversible happens without you.

- **Decided by the agents:** which postings to show, how to score them, which base and bullets to use, every word of a letter (within the rules), every form field Standard Answers covers.
- **Decided by you, once:** settings in Standard Answers (submit on your own or stop before Submit, cover letter rule, applications per run, auto-pick).
- **Always yours:** picks (unless you turn on auto-pick), accounts, passwords, verification codes, captchas, assessments, ID numbers, payments and any email that leaves your mailbox.

Questions that come up mid-run don't stop the run. They become numbered items on the Waiting On You sheet, and Review and Skills List sends them as one message at the end. That single design choice is what makes "start a run and walk away" work.

## Where the work runs

| Where | Has | Used for |
|---|---|---|
| A cloud thread in a Claude project | The folder, Python tools, connectors (Drive, Indeed) | Searching, tailoring, checking, reviewing |
| A cloud thread linked to your computer | Folder tools on your computer and Claude in Chrome in your browser | Reading postings that block the cloud, filling forms |
| A Remote Control session on your computer | Claude Code running locally with your browser and files | Applications that need file uploads |
| Another AI app that works with files (Codex, Cursor, Gemini CLI) | Your Job Hunt folder, the Python tools and any browser tool it has | Everything; without a browser tool you press Submit |
| A chat app with projects but no lasting files (ChatGPT) | The tools while a chat is open, and a saved zip of your files between chats | Everything; without a browser tool you press Submit |

Many career sites block cloud traffic, and uploads need a real file system, which is why applying moves to your computer while everything else stays in the cloud. The Coordinator's "Where the kit runs" section has the rules for each kind of app.

## Standing threads

You can run the whole kit in one chat. It works better with one standing thread per agent: you always know where a process lives, and each thread's context stays focused. The Coordinator (`Kit/00 Coordinator.md`) holds a table of the five thread ids and routes every request to its thread. Two limits apply: Applying and Kit and Setup never run at the same time, and only one thread drives your browser at a time.

Next: [Set it up](02-set-up.md).
