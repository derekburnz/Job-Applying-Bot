# Master Skills List: Casey Rowan

Updated: March 2026

<!--
A filled-in example for a FICTIONAL person. Every name, employer, school, city, number and contact detail
here is made up. Copy Kit/Templates/Master Skills List - TEMPLATE.md for your own, not this file.
-->

This is the full record of my work life: every job, skill, course, certification and project, with the wording approved for my resumes and the limits on how far each claim can go. Every resume, cover letter and form answer is built from this file. Nothing goes on an application unless it is here or I said it.

## Contact details for my resume

- Name heading: CASEY ROWAN
- Contact line: Riverton | (555) 555-0147 | casey.rowan@example.com | linkedin.com/in/casey-rowan-example
- City shown on resume: Riverton (never a street address)

## Summary lines

<!-- Ready-to-use summary sentences by role family. Tailoring adapts them and never adds facts. -->

- Backend: Junior developer who fixes and tests a production Python and Django application, with a computer science degree and an AWS Cloud Practitioner certification.
- DevOps and cloud: Junior developer who works in Linux and GitLab every day, builds container and CI pipelines on personal projects and holds the AWS Cloud Practitioner certification.
- Application support: Application support developer who turns escalated tickets into tested fixes, with two years of help desk work before that.

## Work experience

### Junior Application Support Developer, Harbourline Systems

- Where: Riverton
- Dates: June 2025 - Present
- Type: Full-time
- Standard bullets (current wording, on the bases):
  - Fix defects in a Python and Django freight booking application and ship each fix through a GitLab merge request with code review.
  - Trace customer data problems with SQL queries in PostgreSQL and write up the cause for the support team.
  - Resolve about 25 escalated support tickets a month in Jira with the support team and two senior developers.
  - Write and update Confluence runbook pages for common fixes and release checks.
- More true bullets for tailoring:
  - Add a pytest test for each defect fixed, so the same bug fails the build if it comes back.
  - Read application logs on Linux servers over SSH to find the cause of failed bookings.
  - Check fixes in the staging environment and join the weekly release call.
  - Updated a Bash script that rotates application log files after a staging disk filled up.
- Framing limits (never stronger than this):
  - Production access is read-only. Never write that I deploy to production or administer servers.
  - The platform team runs Kubernetes here. I have never worked on it, so it never goes under this job.
- Tools used here: Python, Django, PostgreSQL, GitLab, Jira, Confluence, Linux (SSH and logs), Bash, pytest, Docker (local development only)
- Numbers I gave: about 25 escalated tickets a month, 2 senior developers on the team
- Confidential: never name Harbourline's customers, carriers, prices or internal system names.
- Current employer: ask me before applying to any Harbourline posting. Approved bullets only.

### Software Development Intern, Pinecrest Credit Union

- Where: Riverton
- Dates: May 2024 - August 2024
- Type: Internship (4 months)
- Standard bullets (current wording, on the bases):
  - Built an internal Flask dashboard that shows the results of 12 nightly batch jobs for the IT operations team.
  - Automated a weekly branch report with Python and pandas, replacing a manual spreadsheet that took about 3 hours a week.
  - Wrote pytest unit tests for the dashboard and a GitHub Actions workflow that runs them on every pull request.
- More true bullets for tailoring:
  - Presented the dashboard to the IT operations team at the end of the term.
  - Documented setup steps in the team wiki so the next intern could run it.
- Framing limits: the dashboard was internal and read-only. Never claim it handled member data or money.
- Tools used here: Python, Flask, pandas, pytest, GitHub Actions, SQL (read-only queries)
- Numbers I gave: 12 nightly batch jobs, about 3 hours a week saved

### IT Help Desk Assistant (Part-time), Northgate Polytechnic

- Where: Riverton
- Dates: September 2022 - April 2024
- Type: Part-time, during school
- Standard bullets (current wording, on the bases):
  - Answered walk-in and ticket requests from students and staff for account resets, Wi-Fi and printing.
  - Reimaged about 40 lab computers each term and kept the lab software list current.
- More true bullets for tailoring:
  - Wrote short how-to pages for the most common student questions.
- Framing limits: no server or network administration here. Active Directory was password resets only.
- Tools used here: Windows 11, macOS, Active Directory (password resets), the college ticketing system
- Numbers I gave: about 40 lab computers

### Server, Harbour Lane Diner

- Where: Riverton
- Dates: June 2019 - August 2021
- Type: Part-time
- Standard bullets (two-page resumes only):
  - Served tables on busy weekend shifts and handled cash and card payments.
  - Trained new servers on the point of sale system.
- Use: two-page resumes only. Never in the work history of tech job forms.

## Gaps between jobs

- None

## Education

### Bachelor of Computer Science, Northgate Polytechnic

- Where: Riverton
- Dates: September 2021 - May 2025
- Status: Finished
- Coursework line (current wording): Coursework in data structures and algorithms, databases, operating systems, software engineering, computer networks and cloud computing.
- GPA: not recorded. Never on a resume.

## Certifications (exact wording)

| Name | Issued by | Status | Date |
|---|---|---|---|
| AWS Certified Cloud Practitioner | Amazon Web Services | Complete | March 2025 |
| CompTIA Linux+ (in progress) | CompTIA | In progress | Expected 2027 |

Certifications line: "AWS Certified Cloud Practitioner, CompTIA Linux+ (in progress)". Never follow a certification with a list of the topics it covers.

## Projects

### Transit Delay Notifier, Personal Project (2025)

- Approved bullets:
  - Created a FastAPI service that polls an open transit data feed and sends a message when a saved route runs late.
  - Packaged it with Docker and set up GitHub Actions to run the tests and build the container on every push.
  - Run it on a small AWS EC2 instance in my own account.
- Framing limits: an AI coding assistant wrote most of the small web page. I designed the service and wrote the API, the tests and the Docker and CI setup. Claim those, never the page.

### Campus Food Bank Inventory App, Capstone Project (2025)

- Approved bullets:
  - Built the Django models and REST endpoints for stock levels in a team of 4.
  - Wrote the PostgreSQL migration scripts and the seed data for testing.
- Framing limits: team project. Always say "in a team of 4" or "with three classmates" once.

### Clinic Wait Time Charts, Research Assistant Project (2023)

- Approved bullet:
  - Charted clinic wait times from anonymized data with Python and pandas for a faculty research lab.
- Restricted (tag: healthcare): the lab asked that this appear only on applications to healthcare employers. The checker blocks it unless run with --allow healthcare.

## Volunteering and activities

### Volunteer Mentor, Riverton Public Library Code Club

- When: 2023 - Present
- Approved bullets:
  - Help teens with beginner Python projects two Saturdays a month.
  - Prepare short exercises for each session with the club lead.

## Skills by tier

### HIGH: lead with these

| Skill | Where I used it | Framing (never stronger than this) |
|---|---|---|
| Python | Harbourline, Pinecrest, projects | Daily at work |
| Django | Harbourline, capstone | Maintain and fix an existing app; built models and endpoints in the capstone |
| SQL and PostgreSQL queries | Harbourline, capstone | Querying and migrations. Never database administration or tuning |
| Git and GitLab merge requests | Harbourline | Every fix goes through review |
| Linux command line and logs | Harbourline | Reading logs and running scripts over SSH. Never server administration |
| Jira | Harbourline | Ticket work every day |
| Troubleshooting production defects | Harbourline | Read-only production access |

### MEDIUM: include when the posting wants it

| Skill | Where I used it | Framing |
|---|---|---|
| pytest | Harbourline, Pinecrest | Unit tests for my own fixes and the dashboard |
| GitHub Actions | Pinecrest, Transit Delay Notifier | Test and build workflows |
| Docker | Transit Delay Notifier, local development at Harbourline | Never "managed containers in production" |
| Flask | Pinecrest | One internal dashboard |
| FastAPI | Transit Delay Notifier | One personal service |
| REST APIs | Capstone, Transit Delay Notifier | Built small ones |
| Bash | Harbourline | Small scripts only |
| pandas | Pinecrest, research project | Reports and charts |
| Confluence | Harbourline | Runbook pages |

### LOW / role-specific: only when the posting requires it, plain wording

| Skill | Where I used it | Framing |
|---|---|---|
| AWS | Certification and one EC2 instance for a personal project | Never production AWS work |
| Kubernetes | One course lab | Never "managed" or "administered". Skills line only, as "familiarity with Kubernetes" |
| JavaScript and React | Coursework | Skills line only |
| Terraform | Followed one tutorial | Skills line only, only when the posting requires it |
| Active Directory | Help desk password resets | Never "administered Active Directory" |

## Languages

| Language | Speaking | Reading and writing |
|---|---|---|
| English | Fluent | Fluent |
| Spanish | Conversational | Basic |

## Check before reusing

<!-- Claims from old resumes that this list can't back up. Never reuse them unless Casey confirms. -->

- "Led the migration to microservices" (an old resume said this; it was a class discussion, not work)
- "Cut page load time by 40%" (no source for the number)

## Skills I don't have

- Java (beyond intro coursework; said no on 2026-02-20)
- Go (said no on 2026-02-20)
- C# (said no on 2026-02-20)
- ServiceNow (said no on 2026-03-04)

## Never put on my resume

- GPA
- microservices migration

## Tailoring reminders

- Backend roles: lead with Python, Django and PostgreSQL. DevOps roles: lead with Linux, Docker, GitHub Actions and GitLab. Support roles: lead with tickets, troubleshooting and runbooks.
- Name a framework, tool or protocol only when the posting asks for it or mentions it. Fold the rest into a summary term.
- At least two bullets under every job entry.
- Work bullets hold only what happened at that job. Coursework stays in the education line, personal work stays in Projects.
- One page unless the posting screens on detailed experience.

## Change log

- 2026-02-14: Created from Casey's old resume, LinkedIn profile and answers.
- 2026-02-20: Skill check answers: Java, Go and C# no. Kubernetes some (course lab), added as LOW.
- 2026-03-04: Skill check answer: ServiceNow no. Added the research project as restricted (healthcare only).
