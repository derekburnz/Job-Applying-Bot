# 3. The Master Skills List

The master list is the heart of the kit. Every resume, letter, form answer and interview script is built from it, and nothing goes on an application that isn't in it. Get this file right and tailoring becomes safe to automate.

File: `My Files/Master Skills List.md`. Template: `Kit/Templates/Master Skills List - TEMPLATE.md`. Filled-in example: [`examples/casey-rowan/My Files/Master Skills List.md`](../../examples/casey-rowan/My%20Files/Master%20Skills%20List.md).

## Why one list

Without it, every tailored resume drifts a little further from the truth: a bullet gets stronger, a tool sneaks into the wrong job, a number appears that you never gave. With an automated pipeline sending dozens of applications, drift compounds fast. A single source of truth with explicit limits lets the agents push hard on wording while staying inside what you can defend in an interview.

## What goes in it

It holds more than fits on any resume, on purpose:

- **Per job:** standard bullets (on the bases), more true bullets for tailoring (the bullet bank), tools, the numbers you gave, what's confidential and whether it's your current employer.
- **Framing limits:** the line each claim can't cross. Casey's says "Production access is read-only. Never write that I deploy to production or administer servers." The fact (Casey fixes production defects) is true; the bigger claim isn't.
- **Skills in tiers:**

| Tier | Meaning | How Tailoring uses it |
|---|---|---|
| HIGH | Real, regular, defensible | Lead with it, strong verbs, top of the skills lines |
| MEDIUM | Used it, can do the basics | Include when the posting wants it, plain wording |
| LOW | Tried it, coursework, one lab | Only when the posting requires it, neutral wording, within its framing note |

- **Check before reusing:** claims from old resumes that nothing backs up. Casey's old resume said "Led the migration to microservices"; it was a class discussion. It stays here, never on an application, until confirmed.
- **Skills I don't have** and **Never put on my resume:** the checker reads both and fails any document containing an item from them.
- **Restricted items:** facts allowed only for some employers. Casey's clinic wait time project is for healthcare applications only, and the checker blocks it unless run with `--allow healthcare`.
- **Tailoring reminders** and a **change log.**

## Framing limits worth copying

These patterns come up for almost everyone:

- Read-only access is not administration. "Used existing dashboards" is not "built dashboards".
- A course lab is not experience with a tool. Write "familiarity with X" in a skills line, never a bullet.
- Team projects say so once ("in a team of 4").
- AI-assisted projects: claim the design, the direction, the tests you wrote and the pipeline, never code an assistant wrote. Casey's notifier page was written by an assistant, so it's never claimed.
- Coursework stays in the education line, personal work stays in Projects, work bullets hold only what happened at that job.
- Certifications by exact name, "(in progress)" until finished, never followed by a topic list.

## How it grows: the Skill check loop

Postings constantly ask for things your files don't settle. The kit never guesses and never stops a run to ask:

1. Tailoring meets "Grafana" in a posting. It isn't in the master list, the context file or the Skill check answers.
2. It leaves Grafana off the resume and logs `Skill check: have you used Grafana?` on the Waiting On You sheet (one item, shared by every job that asks).
3. At the end of the run, Review and Skills List asks: "6. Have you used Grafana? (Brightline Transit Labs, Example Cloud Co; learnable in about a week)".
4. You reply "6 some, I built one dashboard at work" (or "yes", or "no").
5. The answer is saved in the Skill check answers table in Standard Answers, so it's never asked again. "Yes" and "some" go into the master list with your framing; "no" goes under "Skills I don't have".
6. Unsent applications that asked for it are rebuilt with the skill included.

After a few runs the master list covers nearly everything postings in your field ask for, and the end-of-run list gets short.

## Keeping everything in sync

The master list changes first, then everything that repeats it (Review and Skills List, Part B): the context file, the bases, Standard Answers, Checker Rules.json and any unsent applications. Bases built with make_documents.py keep their JSON sources in `My Files/Base Resumes/source/`, so a change is one edit and a rebuild.

Next: [Autonomous searching](04-searching.md).
