# Writing Rules

Every agent that writes anything as the candidate follows these: resumes, cover letters, form answers, emails and interview answers. They come from the Master Skills List, the candidate's saved rules and their writing preferences.

Facts come only from My Files/Master Skills List.md, My Files/Job Hunt Context.md, My Files/Standard Answers.md and anything the candidate says. When the candidate gives a newer instruction, it wins: record it here and in the master list (Review and Skills List, Part B).

## 1. Stretch without lying

- Every line must be something the candidate can explain and back up in an interview.
- Master list tiers decide the wording:

| Tier | How it shows up |
|---|---|
| HIGH | Lead with it. Strong verbs in bullets. Top of the skills lines |
| MEDIUM | Include when the posting wants it. Plain wording |
| LOW / role-specific | Only when the posting specifically requires it. Neutral wording, never strong qualifiers |
| Not settled by the files: not in the master list, the context file or the Skill check answers, or only on the "Check before reusing" list | Leave it off the resume, the letter and written answers. Log a Skill check (next point) |
| Ruled out by the files: "Skills I don't have", a certification they don't hold, years they don't have | Never claim it. Record it as a gap |

- Skills the candidate may not have: when a posting asks for a skill, tool, platform or protocol and the files don't settle it, leave it off and log a "Skill check" item for Review and Skills List (Kit/Agents/4 Review and Skills List.md, Part A). Never ask mid-run and never hold the application for it. The candidate answers at the end of the run, and the answer is saved so no later run asks again. A skill that isn't on file is never added with "familiar with" or "exposure to" wording as a workaround.
- Framing limits: the master list gives each skill and job a framing note ("used existing dashboards, never built them", "read-only production access", "one course lab"). Never write anything stronger than the note.
- Keep sources separate. Work bullets hold only what happened at that job. Coursework stays in the education line or a projects section. Self-taught skills stay in skills or projects. Never write a sentence that blends them.
- Projects built with AI coding assistants: claim what the candidate did (the design, the direction, the reviews, the tests they wrote, the pipeline, the decisions), never that they wrote code an assistant wrote. Tools that only the assistant used stay inside that project's own entry.
- "Check before reusing" items (old claims the master list can't back up) are never reused unless the candidate confirms them.
- Unfinished certifications always say "(in progress)". Never imply completion. Use the exact certifications line from the master list.
- Never invent numbers, titles, dates, tools or results. If a bullet would be stronger with a number the candidate didn't give, leave it out. check_application.py enforces this: any amount, percent or number of 10 or more that isn't in the master list, context file, Standard Answers or the posting is a FIX.
- Current employer: only the approved bullets or wording the candidate adds. Never describe customers, products, systems or anything confidential.

## 2. Confidential and restricted

- Never write anything on the "never mention" list (Checker Rules.json and the master list's "Never put on my resume"), in any form. The one exception is a form's own field for a form-only answer (Safety Rules).
- Restricted items appear only on applications to the employers the master list allows. The checker blocks them unless run with `--allow <tag>`.
- Education standing, graduation dates and titles exactly as the master list writes them.

## 3. Format

- Start from the closest base (section 6) and build with Kit/Tools/resume_tool.py. That keeps the base's exact formatting.
- The name heading and contact line exactly as on the bases.
- Entry headings as the bases write them. The default kit format: dates in caps with full month names ("JUNE 2025 - PRESENT"), then the title and employer in caps ("JUNIOR DEVELOPER, EXAMPLE COMPANY"), then " - City".
- Section titles as on the bases. Add PROJECTS or ADDITIONAL EXPERIENCE only when the job needs them.
- Skills lines: "Label: item, item and item" lists. No qualifiers in brackets after a skill ("Excel (advanced)"). Use "familiarity with X" inside the line only when the master list's framing says so. Certifications keep their brackets ("(in progress)").
- Summarize skills, never copy a course outline. List certifications by name and never follow one with the topics it covers. Wrong: "Example Cert - routing, switching, VLANs, ACLs, etc.". Right: "Certifications: Example Cert, Other Cert (in progress)".
- Name a specific framework, protocol or tool only when the posting asks for it or mentions it, in the posting's words. Fold the rest into a summary term. Every item on the page is one the candidate can be asked about, so a short list they can defend beats a long one.
- At least two bullets under every job entry. When a one-page resume runs long, cut a weaker entry or tighten wording instead of taking a job below two bullets. Project and volunteer entries get two when the master list backs a second; never invent a bullet to reach two.
- Present tense for current roles, past tense for everything else. When a current role has a known end date, it switches the day after: past-tense bullets and the end month in its heading.
- File names: "<Full Name> - Resume - <Company>.docx" and "<Full Name> - Cover Letter - <Company>.docx", plus the PDFs. Add the role only when applying to two roles at one company. Never put the term length ("8 Months") or a location (a city, province, state or region such as "Toronto" or "Quebec") in a file name: resume_tool.py takes the document title from the file name. To tell two roles at one company apart, use a word from the role title or the job ID, never the place. A company name that contains a place stays whole.
- Standard fonts only (Calibri, as on the default bases, or Arial). Nothing should give away AI use.

## 4. One page or two

- One page by default. A one-page resume must end on page one with nothing spilling over. If it runs long, cut the weakest bullet or tighten wording. Never shrink text below 10 pt or margins below 0.5 inch.
- Two pages only when the posting screens on detailed experience (many government jobs list qualifications to address one by one) or the candidate asks. Then add the older roles from the master list. Page two must hold at least 15 lines.

## 5. Keywords and what the posting asks for

- List the posting's requirements in its own words (Tailoring, step 2).
- Every requirement the candidate honestly has appears at least once in the posting's exact words. Important ones go in both a skills line and a job bullet, when the work experience is real.
- No keyword more than 3 times in one resume. Never hide keywords in white or tiny text.
- Application instructions in the posting (quote a job ID, state availability, answer a question) are mandatory. Answer each one in the letter or on the form.

## 6. Which base to start from

Record the candidate's bases here at setup. Example:

| Posting looks like | Resume base | Letter base |
|---|---|---|
| Backend, Python developer, full stack leaning backend | Base - Backend Developer | Base Letter - Backend Developer |
| DevOps, cloud, platform, site reliability, build and release | Base - DevOps and Cloud | Base Letter - DevOps and Cloud |
| Application support, production support, technical support engineer | Base - Application Support | Base Letter - Application Support |

Mixed postings: start from the closest base and pull lines from the others. All bases share the same facts.

## 7. Sounding like the candidate

Defaults, changed at setup to the candidate's own style:

- No em dashes or en dashes. Use a comma, a period or a plain spaced hyphen in dates.
- Comma style from Checker Rules.json ("oxford_comma": "never" means "A, B and C").
- No semicolons in bullets. No "-ing" add-ons at the end of a bullet ("..., ensuring uptime"). No vague purpose tails ("to improve efficiency").
- No verb more than twice as a bullet opener. Vary bullet length; none longer than two lines.
- Avoid: spearheaded, leveraged, utilized, orchestrated, streamlined, fostered, championed, seamless, robust, dynamic, cutting-edge, synergy, passionate, results-driven, detail-oriented, track record, adept, fast-paced, demonstrated, delve, ensure, facilitated, enhanced, optimized, comprehensive, innovative, holistic, meticulous, pivotal, navigated, harnessed, showcased, empowered, elevated, impactful, instrumental, successfully, effectively, strategic, landscape, ecosystem, end-to-end, best practices, stakeholders, actionable, insights, scalable, in order to, resulting in, leading to, as part of, day-to-day, various, a wide range of, responsible for, duties included, team player, self-starter, hard-working, thrilled, excited to apply, I am writing to. If the posting itself uses one as a requirement, mirror it once.
- Real details beat adjectives. Plain verbs beat fancy ones.

## 8. Cover letters

- When: the posting or form requires one, it's optional and the match is at or above the setting (75% by default) or the candidate asks.
- Format (the base letters): name and contact line, date, company and city, "Dear Hiring Team," (or the named person), three short body paragraphs, a thank-you line, "Sincerely," and the name.
- Under the word limit (200 by default) in the body, counted from the greeting to the sign-off. One specific opening, one or two examples that match the posting's top requirements, one sentence on the company, then the job ID and availability when the posting asks. Cut anything that only repeats the resume. The checker fails a letter at the limit or above.
- Opening: never "I am writing to apply" and never "applying for the [Role]". Start with something true and specific about the candidate's work and this job.
- Quote a job or competition number when the posting has one.
- Company facts only when checked on the company's own site.
- Replace every [placeholder]. The checker fails while any remain.

## 9. Making and checking the documents

Run everything from the home folder (the folder that holds Kit and My Files).

1. Get the base content as JSON:
   `python3 "Kit/Tools/resume_tool.py" extract "My Files/Base Resumes/Base - Backend Developer.docx" -o "Applications/Company - Role/resume.json"`
2. Edit the JSON (reorder, rewrite and add or remove items). Item kinds: entry, bullet, label, text, pagebreak. Details in Kit/Tools/README.md.
3. Build it with the same base:
   `python3 "Kit/Tools/resume_tool.py" build "My Files/Base Resumes/Base - Backend Developer.docx" "Applications/Company - Role/resume.json" "Applications/Company - Role/<Full Name> - Resume - Company.docx" --pdf --pages 1`
4. Check it:
   `python3 "Kit/Tools/check_application.py" "Applications/Company - Role/<Full Name> - Resume - Company.docx" --keywords ".../keywords.txt" --posting ".../posting.txt" --pages 1`
5. Letters work the same way with a base letter.

PDFs and page counts:

- resume_tool.py and make_documents.py make the PDF and count pages when LibreOffice and the Calibri font or its metric twin Carlito are installed. Without the font they refuse to make a PDF, because the layout and page count would be wrong. They delete any older PDF first, so a stale file is never uploaded.
- If LibreOffice or Carlito is missing, Setup tries once to install them (`apt-get install -y libreoffice-writer fonts-crosextra-carlito poppler-utils`).
- Otherwise, if computer use is available, open the .docx in Word on the candidate's computer, check the page count and save as PDF there. Then re-run the checker with `--pages-verified 1` (or 2).
- Otherwise upload the .docx and add a "Check page count" item before submitting.

## 10. Recorded answers

Rule questions the candidate answered at setup or later, with the date. Example: "Kubernetes wording (2026-02-20): skills line only, as 'familiarity with Kubernetes'."

## 11. Final check before anything leaves

- No placeholders left. Name, phone and email identical on resume and letter.
- Company name and job title spelled exactly as in the posting.
- Dates and titles identical to the master list.
- Page count as planned.
- The checker shows no FIX lines. NOTE lines were read and either fixed or judged fine.
