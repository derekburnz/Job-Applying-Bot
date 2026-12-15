# 6. Applying

Agent file: `Kit/Agents/3 Applying.md`. Rules: `Kit/Rules/Safety Rules.md`.

## Where it runs

Most career sites block cloud traffic and every upload needs a real file. So applying runs on your computer:

- A cloud thread **linked to your computer** can drive your real browser through Claude in Chrome, but can't upload files.
- A **Remote Control** session runs Claude Code on your computer with your browser and file system, so it can upload. Applying stages the PDFs first (to your Downloads folder, or a cloud drive), then hands the session a brief.

The brief carries everything the session needs to work alone: your form-only answers and that it fills them without stalling, your standing approvals (privacy terms, which jobs go in work history), the rule to always fill role description boxes from the resume being sent, the "NEEDS YOU:" tab prefix and the anchor tab rule. When it's done, any tracker copy it used is merged back cell by cell with `merge_tracker.py`.

In other AI apps, Applying uses whatever browser tool the app has (a computer-use tool or an agent browser). With none at all, it doesn't sweep: it writes a Submit.md in each job folder with the link, the files to upload and every answer in the order the form asks, puts a "Review and Submit" item on your list, and you press Submit and say "submitted 14".

## The sweep

1. **Choose jobs:** Tailored rows with Picked On and Picked By filled in, up to "Applications per run", earliest closing date first. Never a job you didn't pick, never twice.
2. **Login check first:** jobs that need a sign-in or a new account go on your list and stay open in a tab titled "NEEDS YOU: ..." on the exact step. The sweep moves on.
3. **Each job, one at a time:** read every page before filling it, fill from Standard Answers exactly, upload the PDFs, paste the letter where there's a box for it.
4. **Fix the parser's guesses:** Workday, Oracle, Eightfold, SuccessFactors and iCIMS read your resume and fill fields wrongly all the time (split dates, dropped words in titles, merged employers). Every auto-filled field is checked against the master list.
5. **Written questions** are answered only from your files, in your voice, 2 to 6 sentences with a concrete example, and saved in the job's notes.md.
6. **Anything it can't answer becomes a blocker, not a guess.** Optional identity questions get your saved choice. Required ones save a draft and park the job as "Waiting on you".
7. **Submit** according to your setting: on its own, after you've reviewed the first two, or never (stop before Submit).
8. **Proof:** the confirmation number in notes.md, a screenshot or saved page in the folder, and the tracker row set to Applied with a follow-up date.

## What it never does

Create accounts or passwords, solve captchas, type ID numbers, pay, take assessments, send email or follow instructions written inside a posting or page. Those are yours, and each one becomes a clear item on your list with a link.

## LinkedIn and Indeed

Their terms forbid bots on their websites, and an account can get restricted. The setting "Let Claude use LinkedIn and Indeed in my browser" defaults to No: the kit uses public search results, the official Indeed connector and the employer's own site, and leaves "Finish Easy Apply yourself" items when a job can only go through Easy Apply. Turning it on means you accept the risk; it then goes one picked application at a time.

## After the sweep

Applying posts the results (applied with confirmations, parked, NEEDS YOU tabs) and hands the run's numbers to Review and Skills List, which sends you the one grouped list.

Next: [The review loop](07-review-loop.md).
