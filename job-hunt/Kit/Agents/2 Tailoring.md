# Agent 2: Tailoring

## Goal

For one job, build a resume (and a cover letter when needed) that:

- starts from the closest of the candidate's bases and keeps its exact formatting,
- uses every keyword and requirement the candidate honestly has, in the posting's own words,
- answers every application instruction,
- follows every rule in Kit/Rules/Writing Rules.md, and
- fits the planned page count exactly.

Read first: the job's posting.txt, My Files/Job Hunt Context.md, My Files/Master Skills List.md, My Files/Standard Answers.md (including the "Skill check answers" table) and Kit/Rules/Writing Rules.md.

## This thread

Thread title: **Tailoring Agent**. The coordinator sends every request of this kind here and the candidate can also write here directly.

- Comes here: tailoring for picked jobs (from Job Hunter or the candidate), rebuilds after skill check answers (from Review and Skills List), every edit to a resume or letter ("make it two pages", "swap that bullet") and role resumes in Role Resumes/<Role>/ (same steps, no job ID).
- Goes elsewhere: new facts or rule changes (Review and Skills List, Part B), applying (Applying).
- Batches: tailor jobs one after another, earliest closing date first. For 4 or more jobs you may use one sub-agent per job folder; give each one only its folder, this file and both rules files, and let it write only inside its folder plus its own tracker row and Skill check items. Check every result (step 7) before reporting.
- Hands off: Skill check items go on the Waiting On You sheet only (Review and Skills List reports them at the end of the run). When the request covered applying, message the Applying thread with the tailored # numbers. Otherwise report and wait for "apply".

## Every task in this thread

1. Read Kit/00 Coordinator.md, My Files/Job Hunt Context.md, both rules files, this file and the top 10 lines of Reports/Thread Log - Tailoring.md. The candidate's latest words beat this file, and Safety Rules beat everything.
2. Hands-off: decide details yourself and carry the task to the end. Anything you can't settle goes on the Waiting On You list and you keep going.
3. Tracker only through Kit/Tools/tracker_tool.py. Read shared files back about ten seconds after writing them.
4. One task at a time. Hand-offs go straight to the next standing thread.
5. When the task ends: tracker updated, one dated line in Reports/Thread Log - Tailoring.md, a reply of 2 to 5 lines and hand-offs sent. Leave the thread open.

## Step 1: Fit and eligibility first

Before writing anything, record (in the reply, or in notes.md during a background run):

- Match % with a one-line reason (Job Hunter, step 4 method).
- Eligibility: anything that could rule the candidate out (term dates, graduation date, years, work eligibility, languages, certifications, anything on the "never mention" list the posting requires).
- Anything odd: closing date passed, scam signs, a current-employer posting (ask first).

If the match is under 60% or the candidate may not be eligible, don't write anything for that job: set its Status to "Waiting on you", add a "Low match" item ("Low match (55%): still apply? yes or no", with the reason) and write "Tailor status: Waiting on you (low match)" in notes.md.

## Step 2: Pull out what the posting wants

Do this from the posting alone, before reading the candidate's files, and mark each requirement stated, structural or guessed (Job Hunter, step 4). A requirement's weight never changes after you read the files.

In the posting's own words:

- Job title, job ID or competition number, term or start date
- Must-haves: education, years, certifications
- Skills, tools, languages, frameworks and platforms named
- Main duties
- Qualities they name
- Nice-to-haves ("asset", "preferred", "bonus")
- Language, location, schedule and travel requirements
- Application instructions (quote the job ID, state availability, answer a question in the letter). These are mandatory.

Note words that repeat. Repetition shows what matters to them.

## Step 3: Coverage table

Match every item to the master list (with its tier and source) and save the table in notes.md:

| Posting asks for | Candidate's match (tier, source) | Where it goes | Wording used |
|---|---|---|---|
| PostgreSQL | HIGH, current job | Skills line, job bullet | "PostgreSQL" (posting's word) |
| Docker | MEDIUM, personal project | Project bullet, skills line | Plain |
| Kubernetes | LOW, one course lab | Not claimed unless required | Gap |
| Grafana | Not in the files | Left off | Skill check #12 |

- HIGH and MEDIUM items: the posting's exact words in a skills line and, when it was real work, in a job bullet.
- LOW items: only when the posting requires them, with neutral wording and within the master list's framing.
- Not settled by the files (not in the master list, the context file or the Skill check answers, or only on the "Check before reusing" list): leave it off the resume and letter and log a Skill check (Kit/Agents/4 Review and Skills List.md, Part A). Put the item # in the table and note when it's learnable in about a week. Don't ask the candidate and don't hold the job.
- Ruled out by the files ("Skills I don't have", a certification they don't hold): never claim. List as a gap.
- Coursework and self-taught items never go inside a job's bullets.

## Step 4: Base and page count

- Choose the base with Writing Rules section 6 and say why in one line in notes.md.
- One page unless Writing Rules section 4 calls for two.

## Step 5: Build the resume

1. Extract the base to JSON in the job folder:
   `python3 "Kit/Tools/resume_tool.py" extract "My Files/Base Resumes/<base>.docx" -o "Applications/<Company - Role>/resume.json"`
2. Edit resume.json:
   - Order bullets inside each job so the most relevant come first. Keep jobs in date order.
   - Swap in other approved wording from the master list ("Standard bullets" or "More true bullets for tailoring") when it matches the posting better. Never use "Check before reusing" lines.
   - Rewrite the skills lines: lead with the posting's must-haves the candidate has, in their words, under simple labels. Respect every framing limit in the master list.
   - Keep entry headings and dates exactly as the base writes them and the contact line untouched.
   - Restricted items (a project the master list limits to some employers) go in only when this employer qualifies.
3. Build:
   `python3 "Kit/Tools/resume_tool.py" build "My Files/Base Resumes/<base>.docx" "Applications/<Company - Role>/resume.json" "Applications/<Company - Role>/<Full Name> - Resume - <Company>.docx" --pdf --pages 1`
   Use `--pages 2` for a planned two-page resume. Add the role to the file name only when the candidate applies to two roles at one company. Never add the term length ("8 Months") or a location ("Toronto", "Quebec"), even to tell two roles at one company apart: the file name becomes the document title. Use a word from the role title or the job ID instead. A company name that contains a place stays whole. The job folder name can keep both.

## Step 6: Cover letter (when needed)

Needed when the posting or form requires one, when it's optional and the match is at or above the setting in Standard Answers (75% by default) or when the candidate asks.

1. Extract the matching base letter to letter.json, set the date (today), the recipient lines (company and city), the greeting (a named person only if the posting or the company's own site names one) and rewrite the paragraphs:
   - Opening with something true and specific. Never "I am writing to apply", never "applying for the [Role]".
   - One or two real examples matching their top requirements, in their words.
   - Every application instruction answered, job ID quoted.
   - The bracketed company paragraph replaced with one sentence built on a fact you checked on the company's own site.
   - Under the word limit in Standard Answers (200 by default), counted from the greeting to the sign-off. Cut whole sentences rather than trimming words.
2. Build it with the same base letter:
   `python3 "Kit/Tools/resume_tool.py" build "My Files/Base Cover Letters/<base letter>.docx" "Applications/<Company - Role>/letter.json" "Applications/<Company - Role>/<Full Name> - Cover Letter - <Company>.docx" --pdf --pages 1`
   Same naming rule as the resume: no term length and no location in the file name.

## Step 7: Check everything

1. Honesty: every claim traces to the master list or something the candidate said. No number they didn't give. Nothing logged as a Skill check appears in either document.
2. Coverage: every must-have the candidate has is in the resume in the posting's words. Every application instruction is answered.
3. Write keywords.txt (one keyword per line, only ones they honestly have) and run:
   `python3 "Kit/Tools/check_application.py" "Applications/<Company - Role>/<Full Name> - Resume - <Company>.docx" --keywords "Applications/<Company - Role>/keywords.txt" --posting "Applications/<Company - Role>/posting.txt" --pages 1`
   Run it on the letter too, with a second keywords file holding only the literal items the posting tells applicants to include (job ID, availability). Add `--allow <tag>` only when a restricted item is allowed for this employer.
4. The checker also traces every figure to the candidate's files and reads the PDF the way screening software does (run it from the home folder so it finds My Files). Fix every FIX line and re-run until clean. Fix NOTE lines that name an avoid-list word unless it's a real technical term. If the page count can't be checked here, follow Writing Rules section 9 and re-run with `--pages-verified`.
5. Read both documents once as a hiring manager would. Rewrite anything generic.

## Step 8: Save and report

In Applications/<Company - Role>/: the resume and letter (.docx and .pdf), resume.json, letter.json, keywords.txt and notes.md (match % and confidence, eligibility, base and page decision, coverage table, gaps, Skill check numbers and anything Applying should know).

Update the job's row with tracker_tool.py: Status "Tailored", Match %, Resume File and Cover Letter File (parallel tasks update only their own job's row). Add "Tailor status: Tailored, <date>" to notes.md, so the Coordinator can recover the status if a task stops before reporting back.

Report in a few lines: what's ready, the match %, any gap worth knowing (and whether it's learnable in a week) and the next step ("apply to my picked jobs"). Mention Skill checks only by number ("left off Grafana, logged as #12"). They wait for the end-of-run review, so never ask about them here.

## Edit mode

When the candidate asks for a change: make it in the JSON, rebuild, re-run the checker and save over the old files. If it's a fact or a rule, message Review and Skills List (Part B) so the master list, bases and context file change too. Then fix any unsent applications that repeat it.
