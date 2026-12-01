#!/usr/bin/env python3
"""Make clean, ATS-safe Word documents for the job hunt, and read Word files.

Usage (run from the Job Hunt Kit folder, the one that holds Kit and My Files):
  python3 "Kit/Tools/make_documents.py" resume  spec.json  "Name - Resume - Company.docx"  [--pdf] [--pages N]
  python3 "Kit/Tools/make_documents.py" letter  spec.json  "Name - Cover Letter - Company.docx"  [--pdf] [--pages 1]
  python3 "Kit/Tools/make_documents.py" skills-list  "My Files/Master Skills List.md"  "My Files/Master Skills List.docx"
  python3 "Kit/Tools/make_documents.py" text  "any file.docx"            plain text of a Word file (old resumes, edits)
  python3 "Kit/Tools/make_documents.py" pdf   "file.docx" [--pages N]     PDF and page check for an existing file
  python3 "Kit/Tools/make_documents.py" estimate "file.docx"             estimated page count, no PDF needed

The JSON formats are in Kit/Tools/README.md, with filled-in examples in Kit/Tools/examples/.

What it guarantees:
  - one column, no tables, text boxes, headers or footers (easy for screening software to read)
  - Calibri throughout, plain round bullets, consistent spacing
  - the file's author and title set to the person's name, not a tool name

Needs only Python 3. --pdf also needs LibreOffice and the Calibri or Carlito font. Without them the PDF step is
skipped with a note and the page count is estimated instead.
"""
import argparse
import datetime
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from xml.sax.saxutils import escape

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG_R = 'http://schemas.openxmlformats.org/package/2006/relationships'
BLUE = '17365D'
FONT = 'Calibri'

# Sizes are in half-points (21 = 10.5 pt). Spacing and margins are in twentieths of a point (720 = 0.5 inch).
DENSITY = {
    'compact': dict(body=20, name=36, section=24, line=240, after_header=40, before_section=120, after_section=40,
                    before_entry=60, after_entry_head=20, after_bullet=0, after_text=20, margin_tb=720,
                    margin_lr=720),
    'standard': dict(body=21, name=40, section=26, line=240, after_header=40, before_section=140, after_section=40,
                     before_entry=80, after_entry_head=20, after_bullet=0, after_text=20, margin_tb=720,
                     margin_lr=792),
    'roomy': dict(body=22, name=40, section=26, line=252, after_header=60, before_section=200, after_section=60,
                  before_entry=120, after_entry_head=20, after_bullet=20, after_text=40, margin_tb=864,
                  margin_lr=1008),
}
LETTER = dict(body=22, name=40, line=264, after_header=40, margin_tb=1296, margin_lr=1440)
PAGE = {'letter': (12240, 15840), 'a4': (11906, 16838)}


class SpecError(Exception):
    pass


# ---------- small XML builders ----------

def clean(text):
    """One line of text: no line breaks, no doubled spaces."""
    if text is None:
        return ''
    if not isinstance(text, str):
        raise SpecError(f'Expected text but found {type(text).__name__}: {text!r}')
    return re.sub(r'\s+', ' ', text).strip()


def rpr(size, bold=False, color='000000', italic=False):
    return (f'<w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:eastAsia="{FONT}" w:cs="{FONT}"/>'
            + ('<w:b/><w:bCs/>' if bold else '')
            + ('<w:i/><w:iCs/>' if italic else '')
            + f'<w:color w:val="{color}"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr>')


def run(text, size, bold=False, color='000000', italic=False, keep_spaces=False):
    """One run of text. keep_spaces keeps the spaces around separators like ' · ' and ' - '."""
    text = re.sub(r'\s+', ' ', text) if keep_spaces else clean(text)
    return f'<w:r>{rpr(size, bold, color, italic)}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def para(runs, size, line, before=0, after=0, jc=None, border=False, keep_next=False, bullet=False, level=0,
         indent=0, page_break=False, style=None):
    ppr = ''
    if style:
        ppr += f'<w:pStyle w:val="{style}"/>'
    elif bullet:
        ppr += '<w:pStyle w:val="ListParagraph"/>'
    if keep_next:
        ppr += '<w:keepNext/>'
    if page_break:
        ppr += '<w:pageBreakBefore/>'
    if bullet:
        ppr += f'<w:numPr><w:ilvl w:val="{level}"/><w:numId w:val="1"/></w:numPr>'
    if border:
        ppr += '<w:pBdr><w:bottom w:val="single" w:color="auto" w:sz="4" w:space="1"/></w:pBdr>'
    ppr += f'<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/>'
    if bullet:
        left = 360 * (level + 1)
        ppr += f'<w:ind w:left="{left}" w:hanging="360"/><w:contextualSpacing w:val="0"/>'
    elif indent:
        ppr += f'<w:ind w:left="{indent}"/>'
    if jc:
        ppr += f'<w:jc w:val="{jc}"/>'
    ppr += rpr(size)
    return f'<w:p><w:pPr>{ppr}</w:pPr>{runs}</w:p>'


class Links:
    """Collects hyperlinks so they can be written to the relationships file."""

    def __init__(self, mapping):
        self.mapping = {clean(k): v.strip() for k, v in (mapping or {}).items()}
        self.rels = []

    def wrap(self, text, run_xml):
        url = self.mapping.get(clean(text))
        if not url:
            return run_xml
        if not re.match(r'^(https?://|mailto:)', url):
            url = 'https://' + url
        rid = f'rIdLink{len(self.rels) + 1}'
        self.rels.append((rid, url))
        return f'<w:hyperlink r:id="{rid}" w:history="1">{run_xml}</w:hyperlink>'


def header_xml(spec, size_name, size_body, line, after_header, links):
    name = clean(spec.get('name'))
    if not name:
        raise SpecError('The spec needs a "name".')
    contact = [clean(c) for c in spec.get('contact', []) if clean(c)]
    out = para(run(name, size_name, bold=True), size_body, line, 0, 0, jc='center')
    if contact:
        runs = ''
        for i, item in enumerate(contact):
            if i:
                runs += run(' · ', size_body, keep_spaces=True)
            runs += links.wrap(item, run(item, size_body))
        out += para(runs, size_body, line, 20, after_header, jc='center')
    return out


def sect_pr(margin_tb, margin_lr, page_size):
    if page_size not in PAGE:
        raise SpecError(f'"page_size" must be "letter" or "a4", not {page_size!r}.')
    w, h = PAGE[page_size]
    return (f'<w:sectPr><w:pgSz w:w="{w}" w:h="{h}"/>'
            f'<w:pgMar w:top="{margin_tb}" w:right="{margin_lr}" w:bottom="{margin_tb}" w:left="{margin_lr}" '
            f'w:header="360" w:footer="360" w:gutter="0"/><w:cols w:space="720"/></w:sectPr>')


# ---------- resume ----------

def resume_body(spec, links):
    density = spec.get('density', 'standard')
    if density not in DENSITY:
        raise SpecError(f'"density" must be one of {", ".join(DENSITY)}, not {density!r}.')
    P = DENSITY[density]
    body, line = P['body'], P['line']
    sections = spec.get('sections')
    if not sections:
        raise SpecError('A resume spec needs "sections".')

    out = header_xml(spec, P['name'], body, line, P['after_header'], links)

    def bullet(text, keep_next=False):
        return para(run(text, body), body, line, 0, P['after_bullet'], keep_next=keep_next, bullet=True)

    def plain(text, after=None, italic=False):
        return para(run(text, body, italic=italic), body, line, 0, P['after_text'] if after is None else after)

    def label_line(label, text):
        label, text = clean(label), clean(text)
        runs = (run(f'{label}: ', body, bold=True, keep_spaces=True) if label else '') + run(text, body)
        return para(runs, body, line, 0, P['after_bullet'])

    for sec in sections:
        title = clean(sec.get('title'))
        if not title:
            raise SpecError('Every section needs a "title".')
        out += para(run(title.upper(), P['section'], bold=True), body, line, P['before_section'],
                    P['after_section'], border=True, keep_next=True, page_break=bool(sec.get('page_break_before')))
        for text in sec.get('paragraphs', []):
            out += plain(text)
        for e in sec.get('entries', []):
            heading = clean(e.get('title'))
            if not heading:
                raise SpecError(f'Every entry in "{title}" needs a "title".')
            if clean(e.get('org')):
                heading += f', {clean(e["org"])}'
            tail = clean(e.get('location')) or clean(e.get('tail'))
            runs = ''
            if clean(e.get('dates')):
                runs += run(e['dates'], body, bold=True) + '<w:r><w:br/></w:r>'
            runs += run(heading, body, bold=True, color=BLUE)
            if tail:
                runs += run(f' - {tail}', body, bold=True, keep_spaces=True)
            out += para(runs, body, line, P['before_entry'], P['after_entry_head'], keep_next=True,
                        page_break=bool(e.get('page_break_before')))
            if clean(e.get('text')):
                out += plain(e['text'])
            bullets = [b for b in e.get('bullets', []) if clean(b)]
            for i, b in enumerate(bullets):
                # keep a short job block together on one page
                out += bullet(b, keep_next=(len(bullets) <= 5 and i < len(bullets) - 1))
        for b in sec.get('bullets', []):
            if clean(b):
                out += bullet(b)
        for ln in sec.get('lines', []):
            if isinstance(ln, str):
                out += label_line('', ln)
            else:
                out += label_line(ln.get('label', ''), ln.get('text', ''))
    out += sect_pr(P['margin_tb'], P['margin_lr'], spec.get('page_size', 'letter'))
    return out


# ---------- cover letter ----------

def letter_body(spec, links):
    P = LETTER
    body, line = P['body'], P['line']
    paragraphs = [p for p in spec.get('paragraphs', []) if clean(p)]
    if not paragraphs:
        raise SpecError('A cover letter spec needs "paragraphs".')
    out = header_xml(spec, P['name'], body, line, P['after_header'], links)

    def plain(text, before=0, after=0):
        return para(run(text, body), body, line, before, after)

    today = datetime.date.today()
    date = clean(spec.get('date')) or f'{today:%B} {today.day}, {today.year}'
    out += plain(date, before=280, after=240)
    for ln in spec.get('recipient', []):
        if clean(ln):
            out += plain(ln)
    out += plain(spec.get('greeting', 'Dear Hiring Manager,'), before=240, after=200)
    for text in paragraphs:
        out += plain(text, after=200)
    out += plain(spec.get('closing', 'Sincerely,'), before=80, after=120)
    out += plain(spec.get('signature', spec.get('name')))
    out += sect_pr(P['margin_tb'], P['margin_lr'], spec.get('page_size', 'letter'))
    return out


# ---------- Master Skills List (Markdown to Word) ----------

def inline_runs(text, size, bold=False, italic=False, color='000000'):
    """Plain text with **bold** parts."""
    text = text.replace('`', '')
    out = ''
    for i, part in enumerate(re.split(r'\*\*', text)):
        if part:
            out += run(part, size, bold=bold or i % 2 == 1, italic=italic, color=color, keep_spaces=True)
    return out


def table_xml(rows, size):
    def cell(text, header):
        shade = '<w:shd w:val="clear" w:color="auto" w:fill="DCE6F1"/>' if header else ''
        return (f'<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/>{shade}</w:tcPr>'
                + para(inline_runs(text, size, bold=header), size, 240, 20, 20) + '</w:tc>')

    border = ''.join(f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>'
                     for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'))
    cols = max(len(r) for r in rows)
    out = (f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{border}</w:tblBorders>'
           '<w:tblLayout w:type="autofit"/><w:tblCellMar><w:left w:w="80" w:type="dxa"/>'
           '<w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'
           + '<w:gridCol/>' * cols + '</w:tblGrid>')
    for i, r in enumerate(rows):
        r = r + [''] * (cols - len(r))
        out += '<w:tr>' + ''.join(cell(c, i == 0) for c in r) + '</w:tr>'
    out += '</w:tbl>'
    return out + para('', size, 240, 0, 60)


def markdown_body(md):
    """A small Markdown subset: # headings, - bullets (two levels), | tables |, > quotes, **bold**, paragraphs.
    HTML comments (notes for Claude in the template) are left out of the Word copy."""
    md = re.sub(r'<!--.*?-->', '', md, flags=re.S)
    size, line = 21, 252
    out, buf, table = '', [], []

    def flush():
        nonlocal out, buf
        if buf:
            out += para(inline_runs(' '.join(buf), size), size, line, 0, 100)
            buf = []

    def flush_table():
        nonlocal out, table
        if table:
            rows = [[c.strip() for c in t.strip().strip('|').split('|')] for t in table]
            rows = [r for r in rows if not all(re.fullmatch(r':?-{2,}:?', c) for c in r if c)]
            if rows:
                out += table_xml(rows, size - 1)
            table = []

    for raw in md.splitlines():
        s = raw.strip()
        if s.startswith('|'):
            flush()
            table.append(s)
            continue
        flush_table()
        if not s:
            flush()
            continue
        m = re.match(r'^(#{1,3})\s+(.*)$', s)
        if m:
            flush()
            level, text = len(m.group(1)), m.group(2)
            if level == 1:
                out += para(inline_runs(text, 32, bold=True, color=BLUE), size, line, 0, 120, style='Heading1')
            elif level == 2:
                out += para(inline_runs(text, 26, bold=True, color=BLUE), size, line, 280, 80, border=True,
                            keep_next=True, style='Heading2')
            else:
                out += para(inline_runs(text, 22, bold=True, color=BLUE), size, line, 160, 40, keep_next=True,
                            style='Heading3')
            continue
        m = re.match(r'^([-*])\s+(.*)$', s)
        if m:
            flush()
            level = 1 if len(raw) - len(raw.lstrip()) >= 2 else 0
            out += para(inline_runs(m.group(2), size), size, line, 0, 20, bullet=True, level=level)
            continue
        if s.startswith('>'):
            flush()
            out += para(inline_runs(s.lstrip('> ').strip(), size, italic=True), size, line, 0, 60, indent=360)
            continue
        buf.append(s)
    flush()
    flush_table()
    out += sect_pr(1080, 1080, 'letter')
    return out


# ---------- package ----------

def package(body_xml, links, author, title, lang):
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    files = {}
    files['[Content_Types].xml'] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
        '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
        '<Override PartName="/word/fontTable.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.fontTable+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '</Types>')
    files['_rels/.rels'] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{PKG_R}">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '</Relationships>')
    rels = (
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
        '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/fontTable" Target="fontTable.xml"/>')
    for rid, url in links.rels:
        rels += (f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" '
                 f'Target="{escape(url, {chr(34): "&quot;"})}" TargetMode="External"/>')
    files['word/_rels/document.xml.rels'] = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{PKG_R}">{rels}</Relationships>')
    files['word/document.xml'] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W}" xmlns:r="{R}"><w:body>{body_xml}</w:body></w:document>')
    files['word/styles.xml'] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:styles xmlns:w="{W}">'
        '<w:docDefaults><w:rPrDefault><w:rPr>'
        f'<w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:eastAsia="{FONT}" w:cs="{FONT}"/>'
        f'<w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="{lang}" w:eastAsia="en-US" w:bidi="ar-SA"/>'
        '</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/>'
        '</w:pPr></w:pPrDefault></w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
        '<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/>'
        '<w:basedOn w:val="Normal"/><w:uiPriority w:val="34"/><w:qFormat/>'
        '<w:pPr><w:ind w:left="720"/><w:contextualSpacing/></w:pPr></w:style>'
        + ''.join(f'<w:style w:type="paragraph" w:styleId="Heading{n}"><w:name w:val="heading {n}"/>'
                  '<w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="9"/><w:qFormat/>'
                  f'<w:pPr><w:keepNext/><w:outlineLvl w:val="{n - 1}"/></w:pPr></w:style>' for n in (1, 2, 3))
        + '<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont">'
        '<w:name w:val="Default Paragraph Font"/><w:uiPriority w:val="1"/><w:semiHidden/><w:unhideWhenUsed/></w:style>'
        '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/>'
        '<w:uiPriority w:val="99"/><w:semiHidden/><w:unhideWhenUsed/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/>'
        '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/>'
        '<w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>'
        '</w:styles>')
    files['word/numbering.xml'] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:numbering xmlns:w="{W}"><w:abstractNum w:abstractNumId="0">'
        '<w:multiLevelType w:val="hybridMultilevel"/>'
        '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="\u2022"/>'
        '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="360" w:hanging="360"/></w:pPr>'
        f'<w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:hint="default"/></w:rPr></w:lvl>'
        '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="o"/>'
        '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr>'
        f'<w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:hint="default"/></w:rPr></w:lvl>'
        '</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>')
    files['word/settings.xml'] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:settings xmlns:w="{W}"><w:zoom w:percent="100"/><w:defaultTabStop w:val="720"/>'
        '<w:characterSpacingControl w:val="doNotCompress"/><w:compat>'
        '<w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>'
        '</w:compat></w:settings>')
    files['word/fontTable.xml'] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:fonts xmlns:w="{W}"><w:font w:name="{FONT}"><w:panose1 w:val="020F0502020204030204"/>'
        '<w:charset w:val="00"/><w:family w:val="swiss"/><w:pitch w:val="variable"/></w:font></w:fonts>')
    files['docProps/core.xml'] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f'<dc:title>{escape(title)}</dc:title><dc:creator>{escape(author)}</dc:creator>'
        f'<cp:lastModifiedBy>{escape(author)}</cp:lastModifiedBy><cp:revision>1</cp:revision>'
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>'
        '</cp:coreProperties>')
    return files


def replace_file(src, dest):
    """Put src at dest. Some shared folders don't allow deleting or renaming over a file, so fall back to
    copying the content over the old file."""
    try:
        os.replace(src, dest)
    except OSError:
        shutil.copyfile(src, dest)
        try:
            os.remove(src)
        except OSError:
            pass


def write_docx(files, out_path):
    out_path = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix='.docx')
    os.close(fd)
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', files.pop('[Content_Types].xml'))
        for name, data in files.items():
            z.writestr(name, data)
    replace_file(tmp, out_path)
    return out_path


# ---------- reading Word files ----------

def xml_text(fragment):
    fragment = re.sub(r'<w:tab/>', '\t', fragment)
    fragment = re.sub(r'<w:br[^>]*/>', '\n', fragment)
    parts = re.findall(r'<w:t(?:\s[^>]*)?>([^<]*)</w:t>|(\t|\n)', fragment)
    text = ''.join(a or b for a, b in parts)
    return (text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"')
            .replace('&apos;', "'"))


def docx_text(path):
    """Plain text of a Word file: paragraphs in order, bullets as '- ', table rows as 'a | b | c'."""
    with zipfile.ZipFile(path) as z:
        doc = z.read('word/document.xml').decode('utf-8', 'replace')
    body = doc.split('<w:body>', 1)[-1]
    lines = []
    for m in re.finditer(r'<w:tbl>.*?</w:tbl>|<w:p[ >].*?</w:p>|<w:p/>', body, re.S):
        block = m.group(0)
        if block.startswith('<w:tbl>'):
            for i, row in enumerate(re.findall(r'<w:tr[ >].*?</w:tr>', block, re.S)):
                cells = [' '.join(xml_text(p).strip() for p in re.findall(r'<w:p[ >].*?</w:p>', c, re.S)).strip()
                         for c in re.findall(r'<w:tc>.*?</w:tc>', row, re.S)]
                lines.append('| ' + ' | '.join(cells) + ' |')
                if i == 0:
                    lines.append('|' + '---|' * len(cells))
            lines.append('')
            continue
        text = xml_text(block).strip()
        if not text:
            lines.append('')
            continue
        style = re.search(r'<w:pStyle w:val="([^"]+)"', block)
        name = style.group(1).lower() if style else ''
        if name.startswith('heading') and name[-1:].isdigit():
            text = '#' * int(name[-1]) + ' ' + text
        elif name == 'title':
            text = '# ' + text
        elif '<w:numPr>' in block:
            lvl = re.search(r'<w:ilvl w:val="(\d+)"', block)
            text = '  ' * (int(lvl.group(1)) if lvl else 0) + '- ' + text
        lines.append(text)
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(lines)).strip() + '\n'


# ---------- page estimate (when no PDF can be made) ----------

# Calibri advance widths in thousandths of an em. Close enough to estimate line wraps.
_W = {' ': 226, 'a': 479, 'b': 525, 'c': 423, 'd': 525, 'e': 498, 'f': 305, 'g': 471, 'h': 525, 'i': 229,
      'j': 239, 'k': 455, 'l': 229, 'm': 799, 'n': 525, 'o': 527, 'p': 525, 'q': 525, 'r': 349, 's': 391,
      't': 335, 'u': 525, 'v': 452, 'w': 715, 'x': 433, 'y': 453, 'z': 395, 'A': 579, 'B': 544, 'C': 533,
      'D': 615, 'E': 488, 'F': 459, 'G': 631, 'H': 623, 'I': 252, 'J': 319, 'K': 520, 'L': 420, 'M': 855,
      'N': 646, 'O': 662, 'P': 517, 'Q': 673, 'R': 543, 'S': 459, 'T': 487, 'U': 642, 'V': 567, 'W': 890,
      'X': 519, 'Y': 487, 'Z': 468, '.': 252, ',': 250, ':': 268, ';': 268, '-': 306, '(': 303, ')': 303,
      '/': 386, "'": 221, '"': 401, '&': 682, '%': 715, '$': 507, '@': 899, '·': 268, '+': 498, '#': 498}


def _text_width(text, size_pt, bold=False):
    units = sum(_W.get(ch, 507 if ch.isdigit() else 500) for ch in text)
    return units / 1000 * size_pt * (1.04 if bold else 1.0)


def estimate_pages(path):
    """Rough page count of a simple one-column Word file (like the ones this tool makes)."""
    with zipfile.ZipFile(path) as z:
        doc = z.read('word/document.xml').decode('utf-8', 'replace')
    sect = re.search(r'<w:pgSz w:w="(\d+)" w:h="(\d+)"', doc)
    mar = re.search(r'<w:pgMar[^>]*w:top="(\d+)"[^>]*w:right="(\d+)"[^>]*w:bottom="(\d+)"[^>]*w:left="(\d+)"', doc)
    page_w, page_h = (int(sect.group(1)), int(sect.group(2))) if sect else PAGE['letter']
    top, right, bottom, left = (int(x) for x in mar.groups()) if mar else (1440, 1440, 1440, 1440)
    usable_h = (page_h - top - bottom) / 20
    pages, y = 1, 0.0
    for p in re.findall(r'<w:p[ >].*?</w:p>|<w:p/>', doc, re.S):
        sp = re.search(r'<w:spacing([^>]*)/>', p)
        attrs = sp.group(1) if sp else ''
        get = lambda k, d: int(re.search(rf'w:{k}="(\d+)"', attrs).group(1)) if re.search(rf'w:{k}="(\d+)"', attrs) else d
        before, after, line = get('before', 0) / 20, get('after', 0) / 20, get('line', 240) / 240
        sizes = [int(s) / 2 for s in re.findall(r'<w:sz w:val="(\d+)"', p)]
        size = max(sizes) if sizes else 11
        ind = re.search(r'<w:ind w:left="(\d+)"', p)
        width = (page_w - left - right - (int(ind.group(1)) if ind else 0)) / 20
        segments = [[]]
        for r in re.findall(r'<w:r>.*?</w:r>|<w:r [^>]*>.*?</w:r>', p, re.S):
            rs = re.search(r'<w:sz w:val="(\d+)"', r)
            r_size = int(rs.group(1)) / 2 if rs else size
            bold = '<w:b/>' in r
            for i, piece in enumerate(re.split(r'<w:br[^>]*/>', r)):
                if i:
                    segments.append([])
                t = xml_text(piece)
                if t:
                    segments[-1].append((t, r_size, bold))
        lines = 0
        for seg in segments:
            words = [(w, s, b) for t, s, b in seg for w in re.split(r'(?<= )', t) if w]
            cur, n = 0.0, 1
            for w, s, b in words:
                wd = _text_width(w, s, b)
                if cur + _text_width(w.rstrip(), s, b) > width and cur > 0:
                    n += 1
                    cur = wd
                else:
                    cur += wd
            lines += n
        if '<w:pageBreakBefore/>' in p or 'w:type="page"' in p:
            pages, y = pages + 1, 0.0
        height = before + lines * size * 1.22 * line + after
        if y + height > usable_h and y > 0:
            pages += 1
            y = height - before
        else:
            y += height
    return round(pages - 1 + y / usable_h, 2)


def report_estimate(path, expected):
    est = estimate_pages(path)
    print(f'Estimated length: about {est:.2f} pages (an estimate, not an exact count).')
    if expected:
        if est > expected:
            print(f'FIX: it probably runs past {expected} page{"s" if expected > 1 else ""}. Cut the weakest bullet '
                  'or tighten wording, then build again.')
            return False
        if est > expected - 0.04:
            print(f'NOTE: very close to {expected} full page{"s" if expected > 1 else ""}. Cut a line to be safe, '
                  'since Word may wrap a little differently.')
        if expected > 1 and est < expected - 0.6:
            print(f'FIX: the last page is mostly empty. Cut to {expected - 1} page{"s" if expected > 2 else ""}, or '
                  'build the last page out with relevant content.')
            return False
        if expected == 1 and est < 0.66:
            print('NOTE: the page is only about two thirds full. Switch "density" to "roomy" or add relevant content.')
    return True


# ---------- PDF and page checks ----------

def find_soffice():
    for name in ('soffice', 'libreoffice'):
        found = shutil.which(name)
        if found:
            return found
    for path in ('/Applications/LibreOffice.app/Contents/MacOS/soffice',
                 r'C:\Program Files\LibreOffice\program\soffice.exe',
                 r'C:\Program Files (x86)\LibreOffice\program\soffice.exe'):
        if os.path.exists(path):
            return path
    return None


def calibri_available():
    """True when Calibri or its look-alike Carlito is installed, None when it can't be told."""
    exe = shutil.which('fc-list')
    if not exe:
        return None
    out = subprocess.run([exe], capture_output=True, text=True).stdout.lower()
    return 'carlito' in out or 'calibri' in out


def make_pdf(docx_path):
    """Make the PDF next to the Word file. Returns the PDF path, or None with a note."""
    pdf = os.path.splitext(docx_path)[0] + '.pdf'
    stale = os.path.exists(pdf)
    if stale:
        try:
            os.remove(pdf)
            stale = False
        except OSError:
            pass  # overwritten below if the conversion works
    exe = find_soffice()
    reason = None
    if not exe:
        reason = 'LibreOffice was not found'
    elif calibri_available() is False:
        reason = 'neither Calibri nor its look-alike Carlito is installed, so the PDF would use the wrong font'
    if reason:
        print(f'NOTE: no PDF was made ({reason}). Upload the Word file instead. Almost every job site takes it.')
        if stale:
            print(f'FIX: an older PDF is still next to the Word file and could not be removed: {pdf}. '
                  'Do not upload it.')
        return None
    with tempfile.TemporaryDirectory() as work:
        profile = os.path.join(work, 'profile')
        cmd = [exe, f'-env:UserInstallation={pathlib.Path(profile).as_uri()}', '--headless',
               '--convert-to', 'pdf', '--outdir', work, docx_path]
        try:
            subprocess.run(cmd, capture_output=True, timeout=180)
        except (subprocess.TimeoutExpired, OSError) as exc:
            print(f'NOTE: PDF conversion failed ({exc}). Upload the Word file instead.')
            return None
        made = os.path.join(work, os.path.basename(pdf))
        if not os.path.exists(made):
            print('NOTE: PDF conversion did not produce a file. Upload the Word file instead.')
            if stale:
                print(f'FIX: an older PDF is still next to the Word file: {pdf}. Do not upload it.')
            return None
        replace_file(made, pdf)
    return pdf


def pdf_pages(pdf):
    exe = shutil.which('pdfinfo')
    if exe:
        res = subprocess.run([exe, pdf], capture_output=True, text=True)
        m = re.search(r'^Pages:\s+(\d+)', res.stdout, re.M)
        if m:
            return int(m.group(1))
    data = open(pdf, 'rb').read()
    pages = len(re.findall(rb'/Type\s*/Page(?![a-zA-Z])', data))
    return pages or None


def last_page_lines(pdf, pages):
    exe = shutil.which('pdftotext')
    if not exe or not pages:
        return None
    res = subprocess.run([exe, '-f', str(pages), '-l', str(pages), '-layout', pdf, '-'], capture_output=True,
                         text=True)
    return len([ln for ln in res.stdout.splitlines() if ln.strip()])


def pdf_and_pages(docx_path, expected):
    """Make the PDF and check the page count. Falls back to an estimate. Returns False when a FIX was printed."""
    pdf = make_pdf(docx_path)
    if not pdf:
        return report_estimate(docx_path, expected)
    pages = pdf_pages(pdf)
    print(f'Saved {pdf} ({pages if pages else "unknown number of"} page{"" if pages == 1 else "s"})')
    ok = True
    if expected and pages and pages != expected:
        print(f'FIX: it came out at {pages} pages but should be {expected}. Cut or tighten content '
              '(never go below 10 pt text or 0.5 inch margins), or switch "density".')
        ok = False
    if pages and pages > 1:
        lines = last_page_lines(pdf, pages)
        if lines is not None and lines < 15:
            print(f'FIX: the last page has only {lines} lines. Cut to {pages - 1} page'
                  f'{"" if pages - 1 == 1 else "s"}, or build the last page out with relevant content.')
            ok = False
    return ok


def main():
    ap = argparse.ArgumentParser(description='Make ATS-safe job documents, or read a Word file.')
    ap.add_argument('kind', choices=['resume', 'letter', 'skills-list', 'text', 'pdf', 'estimate'])
    ap.add_argument('src', help='JSON spec, Markdown file or Word file')
    ap.add_argument('out', nargs='?', help='Where to save the .docx')
    ap.add_argument('--pdf', action='store_true', help='Also save a PDF next to it (needs LibreOffice)')
    ap.add_argument('--pages', type=int, help='Expected number of pages')
    ap.add_argument('--name', help='skills-list: the person\'s name for the file details')
    args = ap.parse_args()

    if args.kind == 'text':
        sys.stdout.write(docx_text(args.src))
        return
    if args.kind == 'estimate':
        sys.exit(0 if report_estimate(args.src, args.pages) else 1)
    if args.kind == 'pdf':
        sys.exit(0 if pdf_and_pages(os.path.abspath(args.src), args.pages) else 1)

    if not args.out or not args.out.lower().endswith('.docx'):
        sys.exit('Give the output file name, ending in .docx')

    if args.kind == 'skills-list':
        with open(args.src, encoding='utf-8') as f:
            md = f.read()
        name = clean(args.name or '')
        if not name:
            m = re.search(r'^#\s+Master Skills List:\s*(.+)$', md, re.M)
            name = clean(m.group(1)) if m else 'Master Skills List'
        files = package(markdown_body(md), Links({}), name, f'{name} - Master Skills List', 'en-US')
        print(f'Saved {write_docx(files, args.out)}')
        return

    try:
        with open(args.src, encoding='utf-8') as f:
            spec = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        sys.exit(f'Could not read the spec: {exc}')

    links = Links(spec.get('links'))
    try:
        body = resume_body(spec, links) if args.kind == 'resume' else letter_body(spec, links)
    except SpecError as exc:
        sys.exit(f'Problem in the spec: {exc}')
    name = clean(spec.get('name'))
    author = clean(spec.get('author')) or name
    title = f'{name} - {"Resume" if args.kind == "resume" else "Cover Letter"}'
    path = write_docx(package(body, links, author, title, spec.get('language', 'en-US')), args.out)
    print(f'Saved {path}')

    ok = pdf_and_pages(path, args.pages) if args.pdf else report_estimate(path, args.pages)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
