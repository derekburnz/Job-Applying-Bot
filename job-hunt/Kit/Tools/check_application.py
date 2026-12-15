#!/usr/bin/env python3
"""Check a resume or cover letter (.docx) before it goes out.

General checks plus your own rules. Your rules live in "My Files/Checker Rules.json" (copy
Kit/Templates/Checker Rules - TEMPLATE.json): the name heading, file author and file names, the
Oxford comma style, things never to mention, restricted items that only some applications may use,
claims your master list says to check before reusing and lines every resume should have.

Usage (run from the job hunt home folder, the one that holds Kit and My Files):
  python3 "Kit/Tools/check_application.py" "Resume.docx" --keywords keywords.txt --posting posting.txt --pages 1
  python3 "Kit/Tools/check_application.py" "Cover Letter.docx" --posting posting.txt
  add --allow TAG to permit a restricted item (for example --allow healthcare)

Every option except the file is optional:
  --keywords  text file, one keyword or phrase per line, that must appear in the document
  --posting   the saved job posting; words the posting itself uses are allowed even if they're on the avoid list
  --pages     expected page count (counted with LibreOffice when it's installed, otherwise estimated)
  --letter    treat the file as a cover letter (automatic when the file name contains "Letter")
  --allow     a restricted item tag from Checker Rules.json that this application may use (repeatable)
  --rules     your rules file (default: My Files/Checker Rules.json)
  --never     a file with "Never put on my resume" and "Skills I don't have" lists (default: the Master Skills List)
  --pages-verified N   the page count was checked another way (Word) when LibreOffice can't count it
  --max-words cover letter body limit, counted from the greeting to the sign-off (default: rules file, then 200)
  --facts     a source file for the fact check (repeatable). Default: the Master Skills List, the context file and
              Standard Answers in My Files. Every amount, percent or number of 10 or more must appear in one of them
              or in the posting.

A PDF with the same name next to the .docx is also read the way screening software reads it (needs pdftotext).

Output lines:
  OK    passed
  FIX   must be fixed before sending
  NOTE  worth a look, may be fine
The exit code is 1 when anything needs fixing, otherwise 0. Needs only Python 3.
"""
import argparse
import glob
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from make_documents import estimate_pages
except ImportError:  # the checker still works on its own
    estimate_pages = None

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

# Strong signs of generated or padded writing: fix unless the posting itself uses the word.
STRONG = [
    r'spearhead\w*', r'leverag\w*', r'utiliz\w*', r'utilis\w*', r'orchestrat\w*', r'streamlin\w*', r'synerg\w*',
    r'passionate', r'passion', r'results-driven', r'detail-oriented', r'track record', r'delv(e|ed|ing)',
    r'seamless\w*', r'cutting-edge', r'holistic', r'meticulous\w*', r'pivotal', r'showcas\w*', r'empower\w*',
    r'impactful', r'instrumental', r'in order to', r'resulting in', r'as part of', r'a wide range of',
    r'responsible for', r'duties included', r'team player', r'go-getter', r'self-starter', r'thrilled',
    r'excited to apply', r'i am writing to', r'end-to-end', r'best practices', r'actionable', r'scalable',
    r'ecosystem', r'unique blend', r'align(s|ed)? (well )?with', r'great fit',
]
# Often fine in context, but avoid unless the posting uses them.
SOFT = [
    r'ensur\w*', r'facilitat\w*', r'enhanc\w*', r'optimi[sz]\w*', r'comprehensive', r'innovative',
    r'navigat(e|ed|es|ing)', r'harness(ed|ing)', r'elevat(e|ed|es|ing)', r'successfully', r'effectively',
    r'strategic\w*', r'landscape', r'stakeholders?', r'insights?', r'dynamic', r'robust', r'adept',
    r'fast-paced', r'demonstrat(ed|ing|es)', r'foster(ed|ing|s)?', r'champion(ed|ing)?', r'various',
    r'day-to-day', r'leading to', r'hard-?working',
]
LETTER_OPENERS = [r'^i am writing', r"^i'm writing", r'^i am applying', r"^i'm applying", r'applying for the',
                  r'^please accept', r'^my name is']
PURPOSE_TAIL = (r'\bto (ensure|maintain|improve|enhance|drive|optimi[sz]e|support|streamline|foster|facilitate|'
                r'minimi[sz]e|maximi[sz]e|increase|reduce|boost)\b')
OK_FONTS = {'calibri', 'arial', 'helvetica', 'cambria', 'georgia', 'garamond', 'times new roman', 'verdana',
            'tahoma', 'aptos', 'carlito', 'liberation sans'}
TOOL_NAMES = ['python-docx', 'docx4j', 'openpyxl', 'libreoffice', 'claude', 'anthropic', 'chatgpt', 'openai',
              'job hunt kit', 'apache poi']
ING_TAILS = ('ensuring|resulting|leading|improving|enhancing|increasing|reducing|providing|allowing|enabling|'
             'helping|supporting|maintaining|contributing|delivering|driving|creating|fostering|demonstrating|'
             'showcasing|keeping|making|achieving|boosting|saving|streamlining|minimi[sz]ing|maximi[sz]ing|'
             'preventing|reflecting|strengthening|promoting|guaranteeing|facilitating|optimi[sz]ing')
MONTHS_FULL = r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\b'
MONTHS_ABBR = r'\b(Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\.?(?= \d{4})'

CLAUSE_STARTERS = {'i', 'he', 'she', 'we', 'they', 'it', 'you', 'my', 'our', 'this', 'that', 'these', 'those',
                   'there', 'then'}

# ---------- your own rules (My Files/Checker Rules.json) ----------
DEFAULT_RULES_FILE = 'My Files/Checker Rules.json'
DEFAULT_RULES = {
    'name_heading': '',          # the resume's first line, exactly, for example "CASEY ROWAN"
    'author': '',                # the file author every document must show, for example "Casey Rowan"
    'file_prefix': '',           # file names start "<prefix> - Resume - " or "<prefix> - Cover Letter - "
    'oxford_comma': 'ignore',    # "never" (A, B and C), "always" (A, B, and C) or "ignore"
    'entry_caps': False,         # entry headings (accent colour) must be written in caps
    'accent_color': '17365D',
    'max_letter_words': 200,
    'never_mention': [],         # [{"pattern": regex, "why": text}]: always a FIX
    'restricted': [],            # [{"tag": name, "patterns": [regex], "why": text}]: FIX unless --allow tag
    'check_claims': [],          # [{"pattern": regex, "why": text, "level": "FIX" or "NOTE"}]
    'resume_should_have': [],    # [{"pattern": regex, "why": text}]: NOTE when a resume lacks it
    'file_name_places': [],      # your own cities and regions, kept out of file names (provinces and states are built in)
}

# Provinces, territories and states never belong in a resume or letter file name (Writing Rules, section 3).
BUILT_IN_PLACES = [
    'alberta', 'british columbia', 'manitoba', 'new brunswick', 'newfoundland', 'labrador', 'nova scotia',
    'ontario', 'prince edward island', 'quebec', 'québec', 'saskatchewan', 'yukon', 'nunavut',
    'northwest territories', 'alabama', 'alaska', 'arizona', 'arkansas', 'california', 'colorado', 'connecticut',
    'delaware', 'florida', 'georgia', 'hawaii', 'idaho', 'illinois', 'indiana', 'iowa', 'kansas', 'kentucky',
    'louisiana', 'maine', 'maryland', 'massachusetts', 'michigan', 'minnesota', 'mississippi', 'missouri',
    'montana', 'nebraska', 'nevada', 'new hampshire', 'new jersey', 'new mexico', 'new york', 'north carolina',
    'north dakota', 'ohio', 'oklahoma', 'oregon', 'pennsylvania', 'rhode island', 'south carolina',
    'south dakota', 'tennessee', 'texas', 'utah', 'vermont', 'virginia', 'washington', 'west virginia',
    'wisconsin', 'wyoming',
]


def place_in_name(base, extra):
    """The first place name found in a file name, or ''."""
    stem = re.sub(r'\.docx$', '', base)
    for place in sorted({p.strip().lower() for p in list(extra) + BUILT_IN_PLACES if p and p.strip()},
                        key=len, reverse=True):
        if re.search(r'(?<![a-z0-9])' + re.escape(place) + r'(?![a-z0-9])', stem):
            return place
    return ''


def load_rules(path):
    rules = dict(DEFAULT_RULES)
    if path and os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as f:
                data = json.load(f)
        except (OSError, ValueError) as exc:
            sys.exit(f'Could not read {path}: {exc}')
        rules.update({k: v for k, v in data.items() if not k.startswith('_')})
        rules['_file'] = path
    return rules


class Report:
    def __init__(self):
        self.fix = 0
        self.notes = 0

    def ok(self, msg):
        print(f'OK    {msg}')

    def bad(self, msg):
        self.fix += 1
        print(f'FIX   {msg}')

    def note(self, msg):
        self.notes += 1
        print(f'NOTE  {msg}')


def read_docx(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        doc = z.read('word/document.xml').decode('utf-8')
        parts = {n: z.read(n).decode('utf-8', 'replace') for n in names
                 if re.match(r'word/(header|footer)\d*\.xml$', n)}
        numbering = z.read('word/numbering.xml').decode('utf-8', 'replace') if 'word/numbering.xml' in names else ''
        core = z.read('docProps/core.xml').decode('utf-8', 'replace') if 'docProps/core.xml' in names else ''
    import xml.etree.ElementTree as ET
    root = ET.fromstring(doc)
    paragraphs = []
    for p in root.iter(f'{W}p'):
        text = ''
        for node in p.iter():
            if node.tag == f'{W}t' and node.text:
                text += node.text
            elif node.tag in (f'{W}br', f'{W}tab'):
                text += ' '
        ppr = p.find(f'{W}pPr')
        style = ppr.find(f'{W}pStyle') if ppr is not None else None
        style_name = (style.get(f'{W}val') or '').lower() if style is not None else ''
        is_bullet = (ppr is not None and ppr.find(f'{W}numPr') is not None) or 'list' in style_name \
            or 'bullet' in style_name
        if text.strip():
            paragraphs.append((re.sub(r'\s+', ' ', text).strip(), is_bullet))
    return doc, parts, numbering, core, paragraphs


def used_bullet_problems(doc, numbering):
    """True when a list format actually used in the document draws its bullet from Symbol or Wingdings,
    or uses a private-use character that copies out as garbage."""
    if not numbering:
        return False
    import xml.etree.ElementTree as ET
    used = set(re.findall(r'<w:numPr><w:ilvl w:val="(\d+)"/><w:numId w:val="(\d+)"/>', doc))
    used |= {(lvl, num) for num, lvl in re.findall(r'<w:numPr><w:numId w:val="(\d+)"/><w:ilvl w:val="(\d+)"/>', doc)}
    if not used:
        return False
    root = ET.fromstring(numbering)
    num_to_abs = {n.get(f'{W}numId'): n.find(f'{W}abstractNumId').get(f'{W}val') for n in root.findall(f'{W}num')
                  if n.find(f'{W}abstractNumId') is not None}
    levels = {}
    for a in root.findall(f'{W}abstractNum'):
        for lvl in a.findall(f'{W}lvl'):
            text = lvl.find(f'{W}lvlText')
            fonts = lvl.find(f'{W}rPr/{W}rFonts')
            levels[(a.get(f'{W}abstractNumId'), lvl.get(f'{W}ilvl'))] = (
                text.get(f'{W}val') if text is not None else '',
                (fonts.get(f'{W}ascii') or '') if fonts is not None else '')
    for ilvl, num in used:
        text, font = levels.get((num_to_abs.get(num), ilvl), ('', ''))
        if font.lower() in ('symbol', 'wingdings') or re.search('[\ue000-\uf8ff]', text or ''):
            return True
    return False


def normal(s):
    s = s.lower().replace('\u2019', "'").replace('\u2010', '-').replace('\u2011', '-')
    return re.sub(r'\s+', ' ', s)


def snippet(text, match, width=40):
    start = max(0, match.start() - width)
    end = min(len(text), match.end() + width)
    return ('...' if start else '') + text[start:end] + ('...' if end < len(text) else '')


def count_pages(path):
    fc = shutil.which('fc-list')
    if fc:
        fonts = subprocess.run([fc], capture_output=True, text=True).stdout.lower()
        if 'carlito' not in fonts and 'calibri' not in fonts:
            return None
    exe = shutil.which('soffice') or shutil.which('libreoffice')
    for alt in ('/Applications/LibreOffice.app/Contents/MacOS/soffice',
                r'C:\Program Files\LibreOffice\program\soffice.exe'):
        if not exe and os.path.exists(alt):
            exe = alt
    if not exe:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        profile = pathlib.Path(tmp, 'profile').as_uri()
        try:
            subprocess.run([exe, f'-env:UserInstallation={profile}', '--headless', '--convert-to', 'pdf',
                            '--outdir', tmp, path], capture_output=True, timeout=180)
        except (subprocess.TimeoutExpired, OSError):
            return None
        pdf = os.path.join(tmp, os.path.splitext(os.path.basename(path))[0] + '.pdf')
        if not os.path.exists(pdf):
            return None
        info = shutil.which('pdfinfo')
        if info:
            m = re.search(r'^Pages:\s+(\d+)', subprocess.run([info, pdf], capture_output=True, text=True).stdout,
                          re.M)
            if m:
                return int(m.group(1))
        return len(re.findall(rb'/Type\s*/Page(?![a-zA-Z])', open(pdf, 'rb').read())) or None


def default_facts():
    """The Master Skills List (.md or .docx), the context file and Standard Answers in My Files."""
    found = []
    for pattern in ('My Files/*Master Skills List*.md', 'My Files/*Master Skills List*.docx',
                    'My Files/*Job Hunt Context*.md', 'My Files/Standard Answers.md'):
        found += sorted(glob.glob(pattern))
    return found


def never_terms(path):
    """Lines under "Never put on my resume" and "Skills I don't have" in the Master Skills List (.md)."""
    terms, keep = [], False
    with open(path, encoding='utf-8', errors='replace') as f:
        text = re.sub(r'<!--.*?-->', '', f.read(), flags=re.S)
    for line in text.splitlines():
        s = line.strip()
        if s.startswith('#'):
            keep = bool(re.search(r"never put on|skills i don't have|skills i do not have", s, re.I))
            continue
        if not keep or not s:
            continue
        if s.startswith('|'):
            cells = [c.strip() for c in s.strip('|').split('|')]
            first = cells[0] if cells else ''
            if not first or re.fullmatch(r':?-{2,}:?', first) or first.lower() in ('skill', 'item', 'what'):
                continue
            terms.append(first)
        elif re.match(r'^[-*]\s+', s):
            item = re.sub(r'^[-*]\s+', '', s)
            item = re.split(r'\s+\(|:\s', item)[0].strip(' .')
            if item and not item.lower().startswith(('none', 'nothing')):
                terms.append(item)
    return [t for t in terms if len(t) > 1]
# A figure in the document: 40%, $65,000, 300+, 3x, 7750. Digits inside words (IPv4, ABC1234) and ranges are skipped.
FIGURE = re.compile(r'(?<![\w.$/-])(\$\s?)?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(\s?(?:%|percent\b|\+|x\b|k\b))?(?![\w/]|-\w)',
                    re.I)


def fact_key(m):
    return (m.group(2).replace(',', '') + (m.group(3) or '')).rstrip('0').rstrip('.') if m.group(3) else \
        m.group(2).replace(',', '')


def is_checked_figure(m):
    """Amounts, percents and multiples always; plain numbers from 10 up except years."""
    if m.group(1) or m.group(4):
        return True
    n = m.group(2).replace(',', '')
    if len(n) == 4 and ',' not in m.group(2) and 1950 <= int(n) <= 2039:
        return False
    return int(n) >= 10


NOT_FACTS = re.compile(r"check before reusing|skills i don't have|skills i do not have|never put on", re.I)


def drop_non_facts(md):
    """Leave out master list sections that hold claims NOT to use, so their numbers don't count as facts."""
    out, skip, level = [], False, 0
    for line in md.splitlines():
        m = re.match(r'^(#+)\s+(.*)', line)
        if m:
            if skip and len(m.group(1)) > level:
                continue
            skip = bool(NOT_FACTS.search(m.group(2)))
            level = len(m.group(1))
            if skip:
                continue
        if not skip:
            out.append(line)
    return '\n'.join(out)


def source_text(path):
    if path.lower().endswith('.docx'):
        text = ' '.join(t for t, _ in read_docx(path)[4])
    else:
        text = drop_non_facts(open(path, encoding='utf-8', errors='replace').read())
    # Sources are read loosely: every digit run counts, even inside words like Windows 10/11.
    return text + ' ' + ' '.join(re.findall(r'\d[\d,]*(?:\.\d+)?', text))


def pdf_text(pdf):
    exe = shutil.which('pdftotext')
    if not exe:
        return None
    try:
        return subprocess.run([exe, '-layout', '-enc', 'UTF-8', pdf, '-'], capture_output=True, timeout=60).stdout.decode(
            'utf-8', 'replace')
    except (subprocess.TimeoutExpired, OSError):
        return None


def main():
    ap = argparse.ArgumentParser(description='Check a resume or cover letter before sending.')
    ap.add_argument('file')
    ap.add_argument('--keywords')
    ap.add_argument('--posting')
    ap.add_argument('--pages', type=int)
    ap.add_argument('--letter', action='store_true')
    ap.add_argument('--allow', action='append', default=[], help='restricted item tag this application may use')
    ap.add_argument('--rules', default=DEFAULT_RULES_FILE)
    ap.add_argument('--never', help='file with "Never put on my resume" and "Skills I don\'t have" lists')
    ap.add_argument('--max-words', type=int)
    ap.add_argument('--pages-verified', type=int)
    ap.add_argument('--facts', action='append', help='source file for the fact check (repeatable)')
    args = ap.parse_args()

    if not args.file.lower().endswith('.docx') or not os.path.exists(args.file):
        sys.exit('Give the path to an existing .docx file.')
    base = os.path.basename(args.file).lower()
    is_letter = args.letter or 'cover letter' in base or 'letter' in base
    doc, parts, numbering, core, paragraphs = read_docx(args.file)
    full = ' '.join(t for t, _ in paragraphs)
    bullets = [t for t, b in paragraphs if b]
    posting = normal(open(args.posting, encoding='utf-8', errors='replace').read()) if args.posting else ''
    rules = load_rules(args.rules)
    r = Report()
    print(f'Checking: {os.path.basename(args.file)}' + (' (cover letter)' if is_letter else ''))
    if '_file' not in rules:
        r.note(f'No rules file at {args.rules}, so only the general checks ran. Copy Kit/Templates/Checker Rules - '
               'TEMPLATE.json there and fill it in.')

    # 1. leftover placeholders
    found = re.findall(r'\[[^\]]{2,90}\]', full)
    if found:
        r.bad(f'{len(found)} placeholder(s) left in the text, for example {found[0]}')
    else:
        r.ok('No placeholders left')

    # 2. long dashes
    dashes = [m for m in re.finditer('[\u2014\u2013]', full)]
    if dashes:
        r.bad(f'{len(dashes)} long dash(es). Use a comma, a period or a plain hyphen. First: "{snippet(full, dashes[0])}"')
    else:
        r.ok('No long dashes')

    # 3. words and phrases to avoid
    text_norm = normal(full)
    strong_hits, soft_hits = [], []
    for pattern, bucket in [(p, strong_hits) for p in STRONG] + [(p, soft_hits) for p in SOFT]:
        for m in re.finditer(r'\b' + pattern + r'\b', text_norm):
            word = m.group(0)
            if posting and word in posting:
                r.note(f'"{word}" is on the avoid list but the posting uses it, so it can stay (once).')
                continue
            bucket.append((word, snippet(text_norm, m)))
    for word, ctx in strong_hits:
        r.bad(f'Avoid "{word}": "{ctx}"')
    for word, ctx in soft_hits:
        r.note(f'Usually better without "{word}": "{ctx}"')
    if not strong_hits and not soft_hits:
        r.ok('No words from the avoid list')

    # 4. bullet habits
    if bullets:
        problems = 0
        for b in bullets:
            if ';' in b:
                problems += 1
                r.bad(f'Semicolon in a bullet: "{b[:90]}"')
            m = re.search(r',\s+(' + ING_TAILS + r')\b[^.]*\.?$', b, re.I)
            if m:
                problems += 1
                r.bad(f'Bullet ends with an "-ing" add-on ("{m.group(1)}..."). End the sentence instead: "{b[:90]}"')
            if re.search(PURPOSE_TAIL, b, re.I):
                r.note(f'Vague purpose phrase. Say what actually happened instead: "{b[:90]}"')
            if re.match(r"^(i|i'm|i've|my)\b", b, re.I):
                r.note(f'Resume bullets usually leave out "I" and "my": "{b[:60]}"')
            if len(b) > 240:
                problems += 1
                r.bad(f'Bullet is probably longer than two lines ({len(b)} characters): "{b[:60]}..."')
        starts = {}
        for b in bullets:
            first = re.sub(r'[^a-z-]', '', b.split(' ')[0].lower())
            starts[first] = starts.get(first, 0) + 1
        for verb, n in starts.items():
            if n > 2 and verb:
                problems += 1
                r.bad(f'{n} bullets start with "{verb}". Use a different verb for some of them.')
        if not problems:
            r.ok(f'{len(bullets)} bullets look fine (no semicolons, no "-ing" add-ons, varied first words)')

    # 5. dates written one way
    if re.search(MONTHS_FULL + r' \d{4}', full) and re.search(MONTHS_ABBR, full):
        r.note('Dates mix full month names and short ones (June 2024 and Jun 2024). Pick one style.')

    # 6. layout that screening software reads badly
    layout = 0
    for tag, label in [('w:tbl', 'a table'), ('w:txbxContent', 'a text box'), ('w:drawing', 'an image or shape'),
                       ('w:pict', 'an image or shape')]:
        if f'<{tag}' in doc:
            layout += 1
            r.bad(f'Contains {label}. Screening software often can\'t read these. Use plain paragraphs.')
    if re.search(r'<w:cols [^>]*w:num="([2-9])"', doc):
        layout += 1
        r.bad('Uses more than one column. Use a single column.')
    for name, xml in parts.items():
        if re.search(r'<w:t[ >][^<]*\w', xml):
            layout += 1
            r.bad(f'Text in the {"header" if "header" in name else "footer"}. Move contact details into the page body.')
            break
    fonts = {f.lower() for f in re.findall(r'w:ascii="([^"]+)"', doc)}
    odd = sorted(f for f in fonts if f not in OK_FONTS)
    if odd:
        layout += 1
        r.bad(f'Unusual font(s): {", ".join(odd)}. Use Calibri or Arial.')
    bad_bullets = used_bullet_problems(doc, numbering)
    if re.search('[\ue000-\uf8ff]', full) or bad_bullets:
        layout += 1
        r.bad('Symbol-font bullets or special characters that copy out as garbage. Use plain round bullets.')
    elif numbering and not re.search(r'<w:numPr>', doc) and re.search(r'w:ascii="(Symbol|Wingdings)', numbering):
        r.note('The bullet list may use a Symbol-font bullet. Plain round bullets (make_documents.py) are safer.')
    if '\u00a0' in full:
        r.note('Contains non-breaking spaces. Usually harmless, but plain spaces are safer.')
    if not layout:
        r.ok('Layout is screening-software friendly (one column, no tables, text boxes, images or odd fonts)')

    # 7. file details
    author = re.search(r'<dc:creator>([^<]*)</dc:creator>', core)
    modified_by = re.search(r'<cp:lastModifiedBy>([^<]*)</cp:lastModifiedBy>', core)
    details = ' '.join(m.group(1) for m in (author, modified_by) if m).lower()
    bad_tools = [t for t in TOOL_NAMES if t in details]
    want = (rules.get('author') or '').strip()
    if bad_tools:
        r.bad(f'File details name a tool ({", ".join(bad_tools)}). Rebuild with resume_tool.py --author so the '
              'author is your name.')
    elif author and '[' in author.group(1):
        r.bad(f'File author is still a placeholder ({author.group(1)}). Rebuild with resume_tool.py --author, or set '
              'it in File > Info > Properties.')
    elif not author or not author.group(1).strip():
        r.note('File details have no author. resume_tool.py --author sets it.')
    elif want and author.group(1).strip() != want:
        r.bad(f'File author is "{author.group(1)}". It must be {want} (resume_tool.py --author sets it).')
    else:
        r.ok(f'File author: {author.group(1)}')

    # 8. keywords
    if args.keywords:
        words = [w.strip() for w in open(args.keywords, encoding='utf-8', errors='replace')
                 if w.strip() and not w.strip().startswith('#')]
        keyword_list = words
        missing, stuffed = [], []
        for w in words:
            hits = len(re.findall(r'(?<![a-z0-9])' + re.escape(normal(w)) + r'(?![a-z0-9])', text_norm))
            if hits == 0:
                missing.append(w)
            elif hits > 3:
                stuffed.append((w, hits))
        if missing:
            r.bad(f'Missing {len(missing)} of {len(words)} keywords: {"; ".join(missing)}. Add each one you honestly '
                  'have, using the posting\'s exact words, or take it out of keywords.txt.')
        else:
            r.ok(f'All {len(words)} keywords are in the document')
        for w, n in stuffed:
            r.note(f'"{w}" appears {n} times. More than 3 can read as stuffing.')

    # 9. cover letter checks
    if is_letter:
        body, started = [], False
        for t, _ in paragraphs:
            if re.match(r'^dear\b', t, re.I):
                started = True
                continue
            if started and re.match(r'^(sincerely|regards|best regards|kind regards|thank you|yours truly),?$', t,
                                    re.I):
                break
            if started:
                body.append(t)
        words = sum(len(t.split()) for t in body)
        if not body:
            r.note('Could not find the letter body (no "Dear ..." line).')
        else:
            # Under the limit from the greeting to the sign-off, brief and to the point.
            limit = args.max_words or int(rules.get('max_letter_words') or 200)
            if words >= limit and base.startswith('base letter'):
                r.note(f'The base letter body is {words} words. Tailored letters must be cut to under {limit}.')
            elif words >= limit:
                r.bad(f'The letter body is {words} words. Keep it under {limit} (Writing Rules, section 8).')
            elif words < min(120, limit - 40):
                r.note(f'The letter body is only {words} words. {limit - 50} to {limit - 1} works best.')
            else:
                r.ok(f'Letter length is fine ({words} words, under {limit})')
            opening = normal(body[0])
            if any(re.search(p, opening) for p in LETTER_OPENERS):
                r.bad(f'Weak opening line: "{body[0][:80]}". Start with something true and specific about you '
                      'and the job.')
            else:
                r.ok('Opening line avoids the usual stock phrases')

    # 10. your own rules (Checker Rules.json) and the master list's never lists
    own = 0
    low = text_norm

    def compile_rule(pattern):
        try:
            return re.compile(pattern, re.I)
        except re.error as exc:
            r.note(f'Rules file: bad pattern {pattern!r} ({exc}), skipped.')
            return None

    for rule in rules.get('never_mention', []):
        rx = compile_rule(rule.get('pattern', ''))
        m = rx.search(low) if rx else None
        if m:
            own += 1
            r.bad(f'{rule.get("why", "On your never-mention list.")} Found: "{snippet(low, m)}"')
    allowed = {a.lower() for a in args.allow}
    for rule in rules.get('restricted', []):
        if str(rule.get('tag', '')).lower() in allowed:
            continue
        for pattern in rule.get('patterns', []):
            rx = compile_rule(pattern)
            m = rx.search(low) if rx else None
            if m:
                own += 1
                r.bad(f'{rule.get("why", "Restricted item.")} (allowed only with --allow {rule.get("tag")}). '
                      f'Found: "{snippet(low, m)}"')
                break
    for rule in rules.get('check_claims', []):
        rx = compile_rule(rule.get('pattern', ''))
        m = rx.search(low) if rx else None
        if m:
            own += 1
            (r.bad if str(rule.get('level', 'NOTE')).upper() == 'FIX' else r.note)(
                f'{rule.get("why", "Check this claim against the master list.")} Found: "{snippet(low, m)}"')
    never_file = args.never or next(iter(sorted(glob.glob('My Files/*Master Skills List*.md'))), None)
    if never_file and os.path.exists(never_file):
        for term in never_terms(never_file):
            m = re.search(r'(?<![a-z0-9])' + re.escape(normal(term)) + r'(?![a-z0-9])', low)
            if m:
                own += 1
                r.bad(f'"{term}" is on the master list\'s "never put on my resume" or "skills I don\'t have" list: '
                      f'"{snippet(low, m)}"')
    style = str(rules.get('oxford_comma', 'ignore')).lower()
    if style in ('never', 'always'):
        for sentence in re.split(r'(?<=[.!?])\s+|\n', ' '.join(t for t, _ in paragraphs).lower()):
            hit = None
            if style == 'never':
                for m in re.finditer(r',\s+(and|or)\s+(\w+)', sentence):
                    before = sentence[:m.start()]
                    if ',' not in before:
                        continue
                    last_item = before[before.rfind(',') + 1:]
                    if re.search(r'\b(and|or)\b', last_item) or m.group(2) in CLAUSE_STARTERS:
                        continue
                    hit = sentence[max(0, m.start() - 60):m.end() + 20]
                    break
            else:
                m = re.search(r'\b(\w+), (\w+(?: \w+)?) (and|or) (\w+)', sentence)
                if m and m.group(4) not in CLAUSE_STARTERS:
                    hit = sentence[max(0, m.start() - 30):m.end() + 20]
            if hit:
                own += 1
                r.bad(('Oxford comma. Your style is "A, B and C"' if style == 'never' else
                       'Missing Oxford comma. Your style is "A, B, and C"') + f': "...{hit}..."')
                break
    if not is_letter:
        first = paragraphs[0][0] if paragraphs else ''
        want_name = (rules.get('name_heading') or '').strip()
        if want_name and first != want_name:
            own += 1
            r.bad(f'The resume must start with {want_name} (found "{first[:30]}").')
        if rules.get('entry_caps'):
            accent = str(rules.get('accent_color') or '17365D').lstrip('#')
            pat = r'<w:r>(?:(?!</w:r>).)*?w:val="%s"(?:(?!</w:r>).)*?<w:t[^>]*>([^<]*)</w:t>' % re.escape(accent)
            for t in re.findall(pat, doc, re.S | re.I):
                if re.search(r'[a-z]', t):
                    own += 1
                    r.bad(f'Job titles and company names in entry headings are written in caps: "{t[:60]}"')
                    break
        for rule in rules.get('resume_should_have', []):
            rx = compile_rule(rule.get('pattern', ''))
            if rx and not rx.search(low):
                r.note(rule.get('why', f'No line matching {rule.get("pattern")!r}.'))
    prefix = (rules.get('file_prefix') or '').strip().lower()
    if prefix and not is_letter and not re.match(re.escape(prefix) + r' - resume - .+\.docx$', base) \
            and not base.startswith('base -'):
        r.note(f'File name should be "{rules["file_prefix"]} - Resume - Company.docx".')
    elif prefix and is_letter and not re.match(re.escape(prefix) + r' - cover letter - .+\.docx$', base) \
            and not base.startswith('base letter'):
        r.note(f'File name should be "{rules["file_prefix"]} - Cover Letter - Company.docx".')
    if prefix and re.search(r'\b\d+(-\d+)?[ -]months?\b', base):
        r.note('Leave the term length ("8 Months") out of the file name. It becomes the document title.')
    place = '' if base.startswith('base') else place_in_name(base, rules.get('file_name_places') or [])
    if place:
        r.note(f'The file name has a place in it ("{place}"). Leave locations out of file names; to tell two roles '
               'at one company apart, use a word from the role title or the job ID. Ignore this if the place is '
               'part of the company\'s name.')
    if not own:
        r.ok('Your rules: nothing on the never lists, no restricted items, no flagged claims' +
             (', comma style matches' if style in ('never', 'always') else ''))

    # 11. pages
    if args.pages and args.pages_verified == args.pages:
        r.ok(f'Page count checked another way: {args.pages} page(s)')
    elif args.pages:
        pages = count_pages(args.file)
        if pages is not None and pages != args.pages:
            r.bad(f'It runs to {pages} page(s) but should be {args.pages}.')
        elif pages is not None:
            r.ok(f'Fits on {pages} page(s) as planned')
        elif estimate_pages:
            est = estimate_pages(args.file)
            if est > args.pages:
                r.bad(f'Probably runs past {args.pages} page(s) (estimated {est:.2f}). Cut the weakest bullet or '
                      'tighten wording.')
            elif est > args.pages - 0.04:
                r.note(f'Estimated {est:.2f} pages: very close to the limit. Cut a line to be safe, or check in Word '
                       f'and re-run with --pages-verified {args.pages}.')
            else:
                r.note(f'Estimated {est:.2f} pages, inside {args.pages}. No LibreOffice here, so check it in Word '
                       f'and re-run with --pages-verified {args.pages} before sending.')
        else:
            r.bad('Could not count pages here (no LibreOffice, or no Calibri or Carlito font). Check the page count '
                  f'another way (Writing Rules, section 9), then re-run with --pages-verified {args.pages}.')

    # 12. every figure traces to your files (idea from career-ops's fact gate)
    sources = args.facts or default_facts()
    if not sources:
        r.note('Fact check skipped: run from the job hunt home folder or give --facts "My Files/Master Skills List.md".')
    else:
        known = set()
        for path in sources + ([args.posting] if args.posting else []):
            known |= {fact_key(m) for m in FIGURE.finditer(source_text(path))}
        unknown = []
        for m in FIGURE.finditer(full):
            if is_checked_figure(m) and fact_key(m) not in known:
                unknown.append(snippet(full, m, 30))
        for ctx in unknown:
            r.bad(f'Figure not in the master list, context file, Standard Answers or posting. Use only numbers you '
                  f'gave: "{ctx}"')
        if not unknown:
            r.ok(f'Every figure traces to your files ({len(sources)} source file(s)' +
                 (' and the posting)' if args.posting else ')'))

    # 13. the PDF reads the way screening software reads it
    pdf = os.path.splitext(args.file)[0] + '.pdf'
    if os.path.exists(pdf):
        extracted = pdf_text(pdf)
        if extracted is None:
            r.note('PDF text check skipped: pdftotext (poppler-utils) is not installed here.')
        else:
            # A word broken at a line end may be a real hyphenated word or a split one, so read it both ways.
            flat = normal(extracted.replace('-\n', '-').replace('\n', ' ')) + ' | ' + \
                normal(re.sub(r'-\n(?=[a-z])', '', extracted).replace('\n', ' '))
            problems = 0
            if len(flat) < 300:
                problems += 1
                r.bad('The PDF has almost no extractable text. Screening software would see an empty page. Rebuild it '
                      'with resume_tool.py --pdf.')
            if re.search('[-�]', extracted):
                problems += 1
                r.bad('The PDF text has broken characters (often Symbol-font bullets). Rebuild with plain bullets.')
            headings = [t for t, b in paragraphs if not b and t.isupper() and len(t) < 45 and not re.search(r'\d', t)]
            lost = [h for h in headings if normal(h) not in flat]
            if lost:
                problems += 1
                r.bad(f'These headings don\'t come through as plain text in the PDF: {"; ".join(lost)}')
            if args.keywords:
                gone = [w for w in keyword_list if normal(w) in text_norm and normal(w) not in flat]
                if gone:
                    problems += 1
                    r.bad(f'Keywords in the Word file but split or lost in the PDF text: {"; ".join(gone)}')
            if not problems:
                r.ok('PDF text reads cleanly (headings' + (' and keywords' if args.keywords else '') +
                     ' come through as plain text)')
    elif not is_letter:
        r.note('No PDF next to the Word file, so the PDF text check was skipped. Build with --pdf.')

    print(f'Result: {r.fix} thing(s) to fix, {r.notes} note(s).')
    sys.exit(1 if r.fix else 0)


if __name__ == '__main__':
    main()
