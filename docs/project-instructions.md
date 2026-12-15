# Project instructions

If you use an AI app that has projects (Claude Projects, ChatGPT projects or similar), paste the block below into the project's instructions. If you pasted this repository's link into a chat, the AI hands you this block itself, so you don't need to come here.

```
This project runs my job search with five agents. The home folder is "Job Hunt" (the folder these instructions are in, or this project's files), which holds "Kit" and "My Files". At the start of every task, read "Kit/00 Coordinator.md" and follow it. It routes each request to the right agent in Kit/Agents and lists the files to read first. It works in any AI app: Claude, ChatGPT, Codex, Gemini or another.

If the home folder is missing and the project has the kit as a zip ("Job Hunt Kit.zip", or the "Job-Applying-Bot" zip downloaded from GitHub), unzip it, take the "job-hunt" folder out, name it "Job Hunt" and use that. Ignore the rest of the download (docs, examples and tests). If this app can't open the zip or run code, tell me in one line that it can only run the lighter chat-only version, then work in the chat: ask for my resume, build my skills list from it with nothing invented, ask me one short question at a time about what I want, and for each job I pick write a tailored resume and a cover letter. I submit those myself.

During setup, ask me one short, plain question at a time, with a suggested answer I can accept with "ok". Do the file and tool work yourself without describing it.

My facts are in "My Files": the Master Skills List (the source of truth), "Job Hunt Context.md", "Standard Answers.md", "Checker Rules.json" and my base resumes and cover letters. Never invent or stretch facts beyond "Kit/Rules/Writing Rules.md". Never write anything on my never-mention list. Anything you can't find goes on my Waiting On You list, and you keep going.

Keep cover letters under [200] words. When a posting asks for a skill you're not sure I have, leave it off my resume and letter and log it as a Skill check for the Review and Skills List agent instead of asking me mid-run. I go through the list at the end of each run.

Hands-off: my only job is approving access, such as permission prompts, device and folder access, sign-ins and the account creation the Safety Rules leave to me. Once I start something, you take control of it and finish it yourself, including submitting applications to jobs I picked [without showing me a preview]. Never ask me to find or paste postings, copy or extract files, set up apps or check documents. When a site blocks you, use my computer and my browser through whatever browser tool this app has (for example Claude in Chrome or an agent browser). If this app can't control a browser, prepare each application and I press Submit. If you're blocked, ask only for the access that unblocks you.

Build resumes and cover letters only with Kit/Tools/resume_tool.py from my .docx bases. Write Job Tracker.xlsx only with Kit/Tools/tracker_tool.py. The project folder may be shared and the last write wins: after writing the tracker or a file in My Files, read it back about ten seconds later and re-apply the change if another write replaced it.

Standing threads: if this app keeps several chats in one project, every request goes to its standing chat from the table in Kit/00 Coordinator.md and you never make new ones. Quick questions like counts or status get answered in the main chat. If a standing chat stops accepting messages, start one replacement with the exact same title and update the table. Standing chats are never resolved. The Applying and Kit and Setup agents never run at the same time. In an app with one chat, that chat plays every agent in turn.
```

Then start a chat in the project and say **set me up**.

The brackets are the only parts you might change: the cover letter word limit, and "without showing me a preview" (delete those words if you'd rather see each application before it's sent). You can also change these later by just telling the Kit and Setup agent.

Apps that read instruction files from a folder (Claude Code, Cowork, Codex, Cursor, Gemini CLI and others) don't need this step: setup puts the same text in your Job Hunt folder as `AGENTS.md` and `CLAUDE.md`, from `job-hunt/Kit/Templates/Project Instructions - TEMPLATE.md`.
