# Target Companies

Employers in the candidate's area (or remote in their country) that hire for their role families. Setup fills this in; Job Hunter keeps it current. scan_jobs.py reads every table below that has an "Employer" column and a "Careers" column.

- **Tier A:** check every Job Hunter run.
- **Tier B:** check at least once a week.
- Prefer the ATS board link (myworkdayjobs, icims, lever, greenhouse, ashby, smartrecruiters, workable, bamboohr, oraclecloud, eightfold): scan_jobs.py reads those without any extra settings, and many company career pages block automated reading. Other boards need an entry in Kit/Tools/scan_settings.json, or they show on the scan's "Not scanned" line for a search by hand.

<!--
The rows below are FICTIONAL examples that show the format. Every company and link is made up. Replace them
with real employers at setup. Find an employer's ATS link by opening one of its postings and copying the
address of the job board it lives on, for example https://boards.greenhouse.io/<company> or
https://<company>.wd5.myworkdayjobs.com/<site>.
-->

## Software and platform companies

| Employer | Tier | Why it fits | Careers / job board | ATS | Junior or new grad | Notes |
|---|---|---|---|---|---|---|
| Brightline Transit Labs | A | Python backend team, hires juniors | https://boards.greenhouse.io/example-brightline | Greenhouse | Yes | Example row |
| Example Cloud Co | A | Cloud support and platform roles | https://jobs.lever.co/example-cloud-co | Lever | Yes | Example row |
| Example Software | B | Large engineering office | https://example-software.wd1.myworkdayjobs.com/Careers | Workday | Some | Example row |

## Banks, insurers and public sector

| Employer | Tier | Why it fits | Careers / job board | ATS | Junior or new grad | Notes |
|---|---|---|---|---|---|---|
| Example Bank | B | Graduate developer program | https://careers.example.com/bank | Own site | Yes | Search by hand, or add a provider entry |
| Example City Government | B | IT and application support | https://jobs.example.com/city | Own site | Some | Example row |

## Current and past employers

| Employer | Tier | Why it fits | Careers / job board | ATS | Junior or new grad | Notes |
|---|---|---|---|---|---|---|
| Harbourline Systems | B | Current employer | https://jobs.example.com/harbourline | Own site | Yes | Ask the candidate before applying. Skipped in scan_settings.json |

## Added by Job Hunter

| Employer | Tier | Why it fits | Careers / job board | ATS | Junior or new grad | Notes |
|---|---|---|---|---|---|---|
