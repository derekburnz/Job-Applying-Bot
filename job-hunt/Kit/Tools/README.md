# Tools

Small, dependency-light scripts the agents run. Run every one from the home folder (the folder that holds Kit and My Files).

| Tool | Needs | Job |
|---|---|---|
| make_documents.py | Python 3 | Builds clean, screening-friendly resumes and letters from JSON. Use it to make bases |
| resume_tool.py | Python 3 | Tailors from a base .docx: extract to JSON, edit, build with the base's exact formatting |
| check_application.py | Python 3 (pdftotext for the PDF check) | Checks a resume or letter before it goes out: style, layout, keywords, facts and your own rules |
| tracker_tool.py | openpyxl | The only way anything writes Job Tracker.xlsx: locks, reloads, changes only named cells, hands out # numbers |
| scan_jobs.py | Python 3, plus git and Node 22.13+ for the employer feed | Zero-token job scan of employer boards, a community internship list and LinkedIn and Indeed public listings |
| merge_tracker.py | openpyxl | Merges a tracker copy edited on another computer back into the main tracker, one cell at a time |
| privacy_scan.py | Python 3 (pdftotext and pdfinfo for PDFs) | Finds personal details in a folder before you share or publish it |

PDFs and page counts need LibreOffice (`soffice`) and the Calibri font or its metric twin Carlito. Without them the tools say so and fall back to an estimate or a FIX line, never a silent pass (Writing Rules, section 9).

## make_documents.py: build a base from JSON

| Command | What it does |
|---|---|
| `resume SPEC.json OUT.docx [--pdf] [--pages N]` | Builds a resume. `--pdf` also saves a PDF next to it. `--pages N` checks the page count |
| `letter SPEC.json OUT.docx [--pdf] [--pages 1]` | Builds a cover letter |
| `skills-list LIST.md OUT.docx` | A readable Word copy of a Markdown file such as the Master Skills List. `<!-- -->` notes are left out |
| `text FILE.docx` | Plain text of any Word file (old resumes the candidate shares) |
| `pdf FILE.docx [--pages N]` | PDF and page check for an existing Word file |
| `estimate FILE.docx [--pages N]` | Estimated page count, no PDF needed |

The layout is fixed on purpose: one column, Calibri, plain round bullets, section titles with a thin line under them, entry headings in the accent colour, contact details in the page body and the file's author set to the person's name. That is also the layout resume_tool.py reads, so a base built here can be tailored there.

Resume JSON (see examples/resume example.json for a full one):

```json
{
  "name": "CASEY ROWAN",
  "author": "Casey Rowan",
  "contact": ["Riverton", "(555) 555-0147", "casey.rowan@example.com", "linkedin.com/in/casey-rowan-example"],
  "links": {"linkedin.com/in/casey-rowan-example": "https://www.linkedin.com/in/casey-rowan-example"},
  "density": "standard",
  "sections": [
    {"title": "Experience", "entries": [
      {"dates": "JUNE 2025 - PRESENT", "title": "JUNIOR APPLICATION SUPPORT DEVELOPER", "org": "HARBOURLINE SYSTEMS",
       "location": "Riverton", "bullets": ["Bullet one.", "Bullet two."]}
    ]},
    {"title": "Technical Skills", "lines": [{"label": "Languages", "text": "Python, SQL and Bash"}]},
    {"title": "Volunteer and Activities", "entries": [
      {"title": "VOLUNTEER MENTOR", "org": "RIVERTON PUBLIC LIBRARY CODE CLUB", "tail": "2023 - PRESENT", "bullets": ["One line."]}
    ]}
  ]
}
```

- Sections print in the order given. Inside a section: paragraphs, entries, bullets, lines.
- An entry with "dates" gets the date on its own line above the title. Without dates, the title, organization and "tail" share one line (volunteer roles and projects).
- "density": "standard" (10.5 pt), "roomy" (11 pt, more space) or "compact" (10 pt, only when one page runs over by a line or two).
- Two pages: add `"page_break_before": true` to a section or entry.
- Optional: "page_size" ("letter" or "a4"), "language" (default "en-US") and "author" (defaults to "name").

Letter JSON (examples/letter example.json): name, contact, date (today if left out), recipient lines, greeting, paragraphs, closing and signature.

## resume_tool.py: tailor from a base .docx

| Command | What it does |
|---|---|
| `extract BASE.docx [-o SPEC.json] [--accent HEX]` | Prints (or saves) the content as editable JSON |
| `build BASE.docx SPEC.json OUT.docx [--pdf] [--pages N] [--title TEXT] [--author NAME] [--accent HEX]` | Builds OUT.docx with BASE.docx's formatting. `--pages N` also checks that a last page isn't nearly empty. Exit code 1 if a page check fails |
| `text FILE.docx` | Plain text of any Word file |
| `pdf FILE.docx [--pages N]` | PDF and page count for an existing file |

It works on bases made by make_documents.py and on most single-column resumes made in Word, as long as section titles are paragraphs with a bottom border, entry headings use one accent colour (default 17365D; pass `--accent` for another) and bullets are Word list paragraphs. Run `extract` on a new base and check every section, entry and bullet came through before relying on it.

The file author comes from `--author`, then the spec's "author", then the base file's own author. The document title comes from the output file name, which is why file names never carry a term length or a location. An older PDF next to the file is deleted before converting, so a stale PDF is never uploaded.

Resume JSON from `extract` (examples/tailored resume example.json):

```json
{
  "type": "resume",
  "sections": [
    {"title": "EXPERIENCE", "items": [
      {"kind": "entry", "dates": "JUNE 2025 - PRESENT", "title": "JUNIOR APPLICATION SUPPORT DEVELOPER, HARBOURLINE SYSTEMS", "tail": "Riverton"},
      {"kind": "bullet", "text": "Fix defects in a Python and Django freight booking application."}
    ]},
    {"title": "TECHNICAL SKILLS", "items": [
      {"kind": "label", "label": "Languages", "text": "Python, SQL and Bash"}
    ]}
  ]
}
```

Item kinds: `entry` (dates, title, tail; "" dates for the one-line style), `bullet`, `label` (bold label and its text), `text` (a plain paragraph) and `pagebreak`. Add `"page_break_before": true` to any item or section to start it on a new page. The header (name and contact line) always comes from the base.

## check_application.py: check before anything goes out

```
python3 "Kit/Tools/check_application.py" FILE.docx [--keywords keywords.txt] [--posting posting.txt] [--pages N]
        [--letter] [--allow TAG] [--rules RULES.json] [--never LIST.md] [--max-words N] [--pages-verified N] [--facts FILE]
```

It prints OK, FIX and NOTE lines and exits with 1 when anything needs fixing.

- General: placeholders, long dashes, avoid-list words (allowed when the posting itself uses them), bullet habits (semicolons, "-ing" add-ons, the same opener more than twice, bullets over two lines), mixed date styles, screening-software layout (tables, text boxes, images, columns, header or footer text, odd fonts, symbol bullets), file author, missing keywords and stuffing, letter length and opening, page count.
- Fact check: every amount, percent, multiple or number of 10 or more must appear in the Master Skills List, the context file, Standard Answers or the posting. A figure the candidate never gave is a FIX.
- PDF text check: when the PDF sits next to the .docx, it's read the way screening software reads it (pdftotext). FIX when the text barely extracts, has broken characters, or loses a heading or keyword the Word file has.
- Your rules, from My Files/Checker Rules.json (template in Kit/Templates): the name heading, the file author, file names (no term length and no place: provinces and states are built in, add your own cities to file_name_places), Oxford comma style, entry headings in caps, never_mention patterns (always FIX), restricted items (FIX unless `--allow <tag>`), check_claims (FIX or NOTE) and resume_should_have (NOTE).
- The master list's "Skills I don't have" and "Never put on my resume" lists (FIX on any match).

## tracker_tool.py: every change to Job Tracker.xlsx

Every write goes through this tool. It takes a lock, reloads the file, changes only the cells you name and saves, so parallel threads never overwrite each other. Before each save it keeps a copy in Reports/Job Tracker (backup).xlsx. If the file can't be saved (for example it's open in Excel), the change is queued in Reports/Pending Tracker Updates.jsonl and applied on the next write.

| Command | What it does |
|---|---|
| `create` | Makes a new, empty Job Tracker.xlsx with every sheet |
| `upgrade` | Adds sheets and columns a newer kit needs to an older tracker. Existing rows stay |
| `add-job --set "Company=..." --set "Job Title=..."` | Adds a job, prints its new #, sets Status "Found" and today's Date Found unless given |
| `update-job 12 --set "Status=Applied" --set "Applied Date=2026-03-09"` | Changes cells on job 12 |
| `add-item --set "What's Needed=..." --set "Type=Question" --set "Job #=12"` | Adds a Waiting On You item. An identical open item reuses its # and adds the job to it |
| `update-item 3 --set "Done=Yes"` | Changes cells on item 3 |
| `add-row "Portal Accounts" --set ...` | Adds a row to Portal Accounts |
| `update-row "Portal Accounts" --match "Company or Site=..." --set "Account Created=Yes"` | Changes the first matching row |
| `find Jobs --where "Status=Tailored" [--not "Done=Yes"]` | Prints matching rows as JSON (any sheet) |
| `get-job 12` | Prints one job as JSON |
| `set-cell "How To Use" B13 "12"` | Sets one cell (B13 is "Applied before this tracker") |
| `count` | How many applied, interviews and offers, then every applied job |

Column names must match the sheet's header row exactly. The tool lists the valid names if one is wrong.

## scan_jobs.py: the zero-token job scan

Reads three free feeds with no AI calls, filters them to your levels, role focus and locations, drops jobs already in the tracker and prints one numbered list with links (about 2 minutes).

| Feed | What it reads | Needs |
|---|---|---|
| employers | Each Target Companies employer's own job board, through the career-ops portal scanner (github.com/career-ops-hq/career-ops, MIT). scan_jobs.py clones the release pinned in `career_ops.version` (1.38.0), installs it with npm and runs its scan.mjs | git, npm and Node 22.13+ |
| simplify | Community internship lists in the SimplifyJobs listings.json format (github.com/SimplifyJobs/Summer2027-Internships by default, in `simplify.lists`) | Python only |
| jobspy | LinkedIn and Indeed public listings near your city through JobSpy (github.com/speedyapply/JobSpy, MIT). scan_jobs.py installs the version pinned in `jobspy.version` (1.4.1) in its own virtualenv. No login, nothing in your browser | Python only |

| Command | What it does |
|---|---|
| `python3 "Kit/Tools/scan_jobs.py"` | New jobs only, and records them as seen in Reports/Job Scan Seen.json |
| `--all` | Also lists jobs seen in earlier scans that aren't in the tracker |
| `--no-save` | Doesn't record this scan as seen (for tests) |
| `--feeds employers,simplify` | Runs only the named feeds |
| `--json` | Prints the full results as JSON |

Every run also writes Reports/Job Scan Latest.json. Downloads go to ~/.cache/job-hunt (or $JOB_HUNT_CACHE), never into the project folder. Run it in a cloud thread; on your own computer it downloads those tools first.

Settings are in scan_settings.json (its "_how_to" key explains each one): title words that set the level, roles outside your focus, location words, the internship lists and the JobSpy searches. Employers come from the tables in Kit/Reference/Target Companies.md: a link on a supported ATS host is scanned as is, and `employers` holds fixes and skips. The "Not scanned" line is the list to search by hand. A board that fails prints a "Board error" line; a feed that can't run prints a FIX line and the others still run.

## merge_tracker.py

After an apply run that worked from a copy of the tracker on another computer, copies that copy's changes into the main tracker one cell at a time through tracker_tool.py, so changes other threads made in the meantime survive.

```
python3 -I "Kit/Tools/merge_tracker.py" SENT.xlsx COPY.xlsx [--apply]
```

SENT.xlsx is the snapshot sent before the run, COPY.xlsx the copy brought back. Without `--apply` it only prints the plan.

## privacy_scan.py

Before you share the kit, publish a fork or zip your files for someone, scan the copy:

```
python3 "Kit/Tools/privacy_scan.py" PATH --deny ../my-private-terms.txt [--deny-term "Your Name"] [--git]
```

It reads text files and the text and author fields inside .docx, .xlsx and .pptx files and PDFs, and reports your deny-list terms (one per line: name, employers, school, city, accounts, project names), email addresses outside the example domains, phone numbers outside the fictional 555-0100 to 555-0199 range, home folder paths with a user name and links to private chats or documents. `--git` also checks commit authors and messages. Keep the deny file outside the folder you scan and never commit it.

## Tests

From the repository root: `python3 -m pytest -q tests`. The tests build the example person's documents, tailor and check them, exercise the tracker, read a SimplifyJobs-format list offline and run the privacy scan on the repository.

`JOB_HUNT_LIVE=1 python3 -m pytest -q tests/test_live_scan.py` runs a real scan (about a minute, network needed): it installs career-ops and JobSpy into a temporary cache, reads two public Greenhouse boards, the SimplifyJobs list and LinkedIn and Indeed, and fails if any feed comes back empty or with a FIX line.
