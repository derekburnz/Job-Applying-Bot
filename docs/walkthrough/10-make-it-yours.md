# 10. Make it yours and share it safely

## Adapting the kit

The kit ships tuned for early-career tech roles, but almost everything that's field-specific lives in a few files:

| To change | Edit |
|---|---|
| Role families, levels, locations, pay floor | My Files/Standard Answers.md, "Job search targets" |
| What the scan keeps | Kit/Tools/scan_settings.json (`title_include`, `title_exclude`, locations, searches) |
| Which employers it reads | Kit/Reference/Target Companies.md |
| Which base fits which posting | Kit/Rules/Writing Rules.md, section 6 |
| Your writing style and banned words | Writing Rules section 7 and My Files/Checker Rules.json |
| Interview drill topics | Kit/Reference/Interview Topics.md |
| Your hard limits | My Files/Checker Rules.json (`never_mention`, `restricted`, `check_claims`) |

For a non-technical field, swap the interview topics, rewrite the base resumes in make_documents.py JSON and drop the internship feed from the scan.

## Sharing a copy with a friend

Give them the `job-hunt` folder and the project instructions, not your My Files, tracker or Applications. Their own Setup builds their files from the templates.

## Publishing a fork without leaking yourself

A job search folder is full of personal details: your name in file names and document authors, employers in bullets, your city in scan settings, real form answers, portal account emails, links to private chats. Before you push anything public:

1. **Work on a copy that has never held your files**, or start from this repository and add only kit changes.
2. **Write a deny list outside the repository** (`~/private/deny.txt`): your name and nicknames, email addresses and handles, phone numbers, street and city, school and program, every employer and project name, colleague names, account names and anything else that points to you.
3. **Run the scan, including git history:**

   ```
   python3 job-hunt/Kit/Tools/privacy_scan.py . --deny ~/private/deny.txt --git
   ```

   It checks text files, the text and author fields inside Word, Excel and PowerPoint files, PDF text and metadata, email addresses outside the example domains, phone numbers outside the fictional 555-0100 to 555-0199 range, home folder paths and links to private chats and documents. A clean run prints `Result: 0 finding(s)`.
4. **Check your commit identity** (`git config user.name` and `user.email`). GitHub's noreply address keeps your real email out of history.
5. **Use made-up examples.** The example person in this repository uses reserved example.com addresses, 555-01xx phone numbers and invented employers, schools and towns. Copy that pattern for any example you add.

Back to the [walkthrough index](README.md).
