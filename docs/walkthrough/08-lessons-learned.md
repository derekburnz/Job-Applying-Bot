# 8. Lessons learned

Most rules in the kit exist because something went wrong once. Here's the reasoning behind the ones that aren't obvious.

## About the person

- **Never ask mid-run.** Early versions stopped to ask about each unknown skill. Runs stalled for hours while the person was away. Now unknowns become Skill checks, the job goes ahead without the skill and the questions wait for one list at the end.
- **The person's only job is approving access.** Asking them to paste postings, copy files or check documents defeats the point. If a site blocks the cloud, the kit tries mirrors, connectors and their browser before ever asking.
- **A standing thread never ends on an open question.** A thread waiting on an answer looks stuck in the thread list. Questions go on the Waiting On You list and the thread finishes its task.

- **Titles hide the work.** A "business analyst" posting can be mostly Python and automation, and a "systems" title can be a help desk. Skipping by title alone loses good fits, so borderline titles get their duties read before they're dropped.

## About honesty

- **Bullets drift up unless something stops them.** "Supported a dashboard" becomes "built dashboards" by the third rewrite. Framing limits in the master list, and checker patterns that enforce the worst ones, stop the drift.
- **Numbers need a source.** The fact check (every figure must appear in your files or the posting) catches invented percentages that read well and can't be defended.
- **Old resumes lie a little.** Anything an old resume claims that nothing else backs goes under "Check before reusing", not under a job.
- **AI-assisted work is still your work, but only the part you did.** Claim the design, direction, tests and pipeline. Never claim code an assistant wrote.
- **A current job ends.** When a contract has an end date, the bullets switch to past tense and the heading gets its end month the day after, so nothing claims a job you no longer hold.
- **Specific beats complete.** Listing every protocol or tool you've touched means being quizzed on all of them. Name what the posting names and summarize the rest.

## About documents

- **The file name becomes the document title.** A resume called "... Software Engineering 4-8 Months.docx" shows that title in the applicant system. File names never carry the term length, and never a place either: "... Developer Quebec.docx" tells a recruiter in another city to pass. To tell two roles at one company apart, use a word from the title or the job ID.
- **Stale PDFs get uploaded.** The build tools delete the old PDF before making a new one, so a failed conversion leaves no PDF rather than an old one.
- **Wrong fonts change page counts.** PDFs made without Calibri or its metric twin Carlito run long or short. The tools refuse to make one rather than report a wrong count.
- **Screening software reads the PDF, not the Word file.** The checker reads the PDF text the same way and fails headings or keywords that don't come through.
- **Every job gets at least two bullets.** A single bullet reads as filler; when a page runs long, cut a weaker entry instead.

## About forms

- **Forms time out.** A session that paused on a question it already had an answer for lost the whole form. Saved form-only answers are filled immediately, without waiting.
- **Parsers mangle resumes.** Autofilled work history routinely splits dates, drops words from titles and merges employers. Check every field.
- **Empty role description boxes hurt.** Parsers often leave them blank. Fill each one from that job's bullets on the resume being sent.
- **Multi-select questions want every allowed option** (both term lengths, every location you'd take), not the first one.
- **Work history on forms follows a rule, not a guess.** Decide once which jobs belong on tech forms and save it.

## About the browser

- **Never close tabs during a run.** Closing or moving tabs can drop the extension's link to its whole tab group. Leave tabs open, keep one "CLAUDE ANCHOR - keep open" tab and let the person tidy up afterwards.
- **One thread in the browser at a time.** Two threads in one browser fight over tabs.
- **Tabs that need the person say so.** "NEEDS YOU: Create account" in the tab title, open on the exact step, listed in the summary.

## About shared files

- **Last write wins.** On a shared project folder, two threads saving the same file means one change silently disappears. The tracker tool locks and merges cell by cell; for every other shared file, read it back ten seconds after writing and re-apply if needed.
- **State in chat is state you'll lose.** Long chats get summarized. Thread logs, notes.md and the tracker survive.
- **Applying and kit changes never overlap.** Changing a tool or rule mid-run gives the run two versions of the truth.

## About cost

- **Do the cheap work without a model.** The scan reads a thousand postings for free; the model reads only the dozens worth reading.
- **Cap runs.** Browser work uses a lot of plan usage. "Applications per run" keeps a run inside limits, and a usage warning means finish the current form, save and stop.

Next: [Make it yours and share it safely](09-make-it-yours.md).
