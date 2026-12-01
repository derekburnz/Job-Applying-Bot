#!/usr/bin/env python3
"""Tailor from your own base Word files. Rebuilds a resume or cover letter from a base .docx,
so every tailored document keeps the base's exact formatting (fonts, spacing, bullets, colours, margins).

Works with bases made by make_documents.py and with most single-column resumes: section titles are
paragraphs with a bottom border, entry headings use the accent colour (default 17365D, change it with
--accent) and bullets are Word list paragraphs.

Commands
  extract BASE.docx [-o SPEC.json]
      Print (or save) the content of a resume or letter as editable JSON.
  build BASE.docx SPEC.json OUT.docx [--pdf] [--pages N] [--title TEXT] [--author NAME]
      Make OUT.docx from SPEC.json using BASE.docx for all formatting. The file author comes from
      --author, then the spec's "author", then the base file's own author.
  text FILE.docx
      Plain text of any Word file (use it to read the Master Skills List).
  pdf FILE.docx [--pages N]
      Make a PDF next to the Word file and report the page count.

Standard library only. PDFs need LibreOffice (soffice) on the PATH.
"""
import argparse
import datetime
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

BLUE = '17365D'   # accent colour of entry headings; --accent changes it
AUTHOR = ''       # set in cmd_build from --author, the spec or the base file
MONTHS = ('JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER')
CLOSINGS = re.compile(r'^(Sincerely|Regards|Best regards|Kind regards|Warm regards|Respectfully|Best),?$', re.I)


# ---------- low-level XML helpers (string based, so Word's namespace prefixes survive) ----------

def read_part(zf, name):
    return zf.read(name).decode('utf-8')


def split_body(doc_xml):
    """Return (prefix, [top-level body elements], sectPr, suffix)."""
    start = doc_xml.index('<w:body>') + len('<w:body>')
    end = doc_xml.rindex('</w:body>')
    body = doc_xml[start:end]
    elems, pos, sect = [], 0, ''
    while pos < len(body):
        lt = body.find('<', pos)
        if lt == -1:
            break
        m = re.match(r'<([\w:]+)', body[lt:])
        tag = m.group(1)
        if tag in ('w:p', 'w:tbl', 'w:sdt'):
            self_closing = re.match(r'<%s(\s[^>]*)?/>' % tag, body[lt:])
            if self_closing:
                elems.append(body[lt:lt + self_closing.end()])
                pos = lt + self_closing.end()
                continue
            depth, i = 0, lt
            pat = re.compile(r'<(/?)%s(?=[\s>/])[^>]*?(/?)>' % re.escape(tag))
            for mm in pat.finditer(body, lt):
                if mm.group(1):
                    depth -= 1
                elif not mm.group(2):
                    depth += 1
                if depth == 0:
                    i = mm.end()
                    break
            elems.append(body[lt:i])
            pos = i
        elif tag == 'w:sectPr':
            close = body.index('</w:sectPr>', lt) + len('</w:sectPr>')
            sect = body[lt:close]
            pos = close
        else:
            gt = body.index('>', lt)
            if body[gt - 1] == '/':
                pos = gt + 1
            else:
                close = body.find('</%s>' % tag, gt)
                pos = (close + len(tag) + 3) if close != -1 else gt + 1
    return doc_xml[:start], elems, sect, doc_xml[end:]


def ppr_of(p):
    m = re.search(r'<w:pPr>.*?</w:pPr>|<w:pPr/>', p, re.S)
    return m.group(0) if m else ''


def runs_of(p):
    """List of runs: dict(rpr, text, br, page_break)."""
    out = []
    for m in re.finditer(r'<w:r(?:\s[^>]*)?>(.*?)</w:r>', p, re.S):
        inner = m.group(1)
        rpr = re.search(r'<w:rPr>.*?</w:rPr>|<w:rPr/>', inner, re.S)
        texts = re.findall(r'<w:t(?:\s[^>]*)?>(.*?)</w:t>|<w:t(?:\s[^>]*)?/>', inner, re.S)
        text = ''.join(html.unescape(t) for t in texts)
        if '<w:tab/>' in inner:
            text = text or '\t'
        out.append({'rpr': rpr.group(0) if rpr else '', 'text': text,
                    'br': bool(re.search(r'<w:br/>|<w:br w:type="textWrapping"/>', inner)),
                    'page_break': '<w:br w:type="page"/>' in inner})
    return out


def para_text(p):
    return ''.join(r['text'] for r in runs_of(p))


def is_bold(rpr):
    return bool(re.search(r'<w:b/>|<w:b w:val="(1|true|on)"/>', rpr))


def is_blue(rpr):
    return ('w:val="%s"' % BLUE) in rpr


def esc(text):
    return html.escape(text, quote=False)


def run_xml(rpr, text):
    return '<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, esc(text))


def with_page_break_before(ppr):
    if not ppr or ppr == '<w:pPr/>':
        return '<w:pPr><w:pageBreakBefore/></w:pPr>'
    if '<w:pageBreakBefore/>' in ppr:
        return ppr
    for anchor in ('<w:keepLines/>', '<w:keepNext/>'):
        if anchor in ppr:
            return ppr.replace(anchor, anchor + '<w:pageBreakBefore/>', 1)
    m = re.match(r'(<w:pPr>(?:<w:pStyle [^>]*/>)?)', ppr)
    return ppr[:m.end()] + '<w:pageBreakBefore/>' + ppr[m.end():]


def strip_lang(rpr):
    rpr = re.sub(r'<w:lang [^>]*/>', '', rpr)
    return '' if rpr in ('<w:rPr></w:rPr>', '<w:rPr/>') else rpr


# ---------- resumes ----------

def classify_resume(paras):
    """Label every top-level paragraph of a base resume."""
    kinds, seen_section = [], False
    for p in paras:
        if not p.startswith('<w:p'):
            kinds.append('other')
            continue
        ppr, runs = ppr_of(p), runs_of(p)
        text = ''.join(r['text'] for r in runs).strip()
        if '<w:pBdr>' in ppr and '<w:bottom' in ppr:
            kinds.append('section')
            seen_section = True
        elif not seen_section:
            kinds.append('header')
        elif any(r['page_break'] for r in runs) and not text:
            kinds.append('pagebreak')
        elif not text:
            kinds.append('blank')
        elif '<w:numPr>' in ppr:
            kinds.append('bullet')
        elif any(is_blue(r['rpr']) for r in runs):
            kinds.append('entry')
        elif runs and is_bold(runs[0]['rpr']) and runs[0]['text'].rstrip().endswith(':') and len(runs) > 1:
            kinds.append('label')
        else:
            kinds.append('text')
    return kinds


def parse_entry(p):
    runs = runs_of(p)
    dates, title, tail, phase = '', '', '', 'dates'
    if not any(r['br'] for r in runs):
        phase = 'title'
    for r in runs:
        if phase == 'dates':
            if r['br']:
                phase = 'title'
                continue
            dates += r['text']
        elif phase == 'title':
            if is_blue(r['rpr']):
                title += r['text']
            elif title:
                phase = 'tail'
                tail += r['text']
        else:
            tail += r['text']
    tail = re.sub(r'^\s*-\s*', '', tail)
    return {'kind': 'entry', 'dates': dates.strip(), 'title': title.strip(), 'tail': tail.strip()}


def extract_resume(paras, kinds):
    spec = {'type': 'resume', 'sections': []}
    current = None
    for p, k in zip(paras, kinds):
        if k == 'section':
            current = {'title': para_text(p).strip(), 'items': []}
            spec['sections'].append(current)
            continue
        if current is None or k in ('header', 'other'):
            continue
        if k == 'entry':
            current['items'].append(parse_entry(p))
        elif k == 'bullet':
            current['items'].append({'kind': 'bullet', 'text': para_text(p).strip()})
        elif k == 'label':
            runs = runs_of(p)
            current['items'].append({'kind': 'label', 'label': runs[0]['text'].strip().rstrip(':'),
                                     'text': ''.join(r['text'] for r in runs[1:]).strip()})
        elif k == 'text':
            current['items'].append({'kind': 'text', 'text': para_text(p).strip()})
        elif k == 'pagebreak':
            current['items'].append({'kind': 'pagebreak'})
        elif k == 'blank':
            current['items'].append({'kind': 'blank'})
    if current is not None:
        # a page break paragraph right before a section belongs to the next section
        pass
    return spec


def resume_exemplars(paras, kinds):
    ex = {}
    for p, k in zip(paras, kinds):
        runs = runs_of(p)
        if k == 'section' and 'section' not in ex:
            ex['section'] = (ppr_of(p), runs[0]['rpr'] if runs else '')
        elif k == 'entry':
            has_date = any(r['br'] for r in runs)
            key = 'entry' if has_date else 'entry_nd'
            if key in ex:
                continue
            title_rpr = next((r['rpr'] for r in runs if is_blue(r['rpr'])), '')
            plain = [r for r in runs if not is_blue(r['rpr']) and not r['br'] and r['text']]
            date_rpr = plain[0]['rpr'] if (has_date and plain) else ''
            tail_rpr = plain[-1]['rpr'] if plain else title_rpr.replace('w:val="%s"' % BLUE, 'w:val="000000"')
            ex[key] = (ppr_of(p), date_rpr, title_rpr, tail_rpr)
        elif k == 'bullet' and 'bullet' not in ex:
            ex['bullet'] = (ppr_of(p), runs[0]['rpr'])
        elif k == 'label' and 'label' not in ex:
            ex['label'] = (ppr_of(p), runs[0]['rpr'], runs[1]['rpr'])
        elif k == 'text' and 'text' not in ex:
            ex['text'] = (ppr_of(p), runs[0]['rpr'])
        elif k == 'blank' and 'blank' not in ex:
            ex['blank'] = p
    if 'entry_nd' not in ex and 'entry' in ex:
        ppr, _, title_rpr, tail_rpr = ex['entry']
        ex['entry_nd'] = (ppr, '', title_rpr, tail_rpr)
    if 'entry' not in ex and 'entry_nd' in ex:
        ppr, _, title_rpr, tail_rpr = ex['entry_nd']
        ex['entry'] = (ppr, tail_rpr, title_rpr, tail_rpr)
    if 'text' not in ex:
        if 'label' in ex:
            ex['text'] = (ex['label'][0], ex['label'][2])
        elif 'bullet' in ex:
            ex['text'] = ('', ex['bullet'][1])
    if 'label' not in ex and 'text' in ex:
        bold = ex['text'][1].replace('<w:rPr>', '<w:rPr><w:b w:val="1"/><w:bCs w:val="1"/>', 1) \
            if ex['text'][1] else '<w:rPr><w:b/></w:rPr>'
        ex['label'] = (ex['text'][0], bold, ex['text'][1])
    missing = [k for k in ('section', 'entry', 'bullet', 'label', 'text') if k not in ex]
    if missing:
        sys.exit('The base resume is missing these paragraph types: %s' % ', '.join(missing))
    return ex


def build_resume_body(header_paras, spec, ex):
    out = list(header_paras)
    for si, sec in enumerate(spec.get('sections', [])):
        ppr, rpr = ex['section']
        if sec.get('page_break_before'):
            ppr = with_page_break_before(ppr)
        out.append('<w:p>%s%s</w:p>' % (ppr, run_xml(rpr, sec['title'].upper())))
        for item in sec.get('items', []):
            kind = item.get('kind')
            pb = item.get('page_break_before')
            if kind == 'entry':
                if item.get('dates'):
                    ppr, date_rpr, title_rpr, tail_rpr = ex['entry']
                    runs = run_xml(date_rpr, item['dates']) + '<w:r><w:br/></w:r>'
                else:
                    ppr, _, title_rpr, tail_rpr = ex['entry_nd']
                    runs = ''
                runs += run_xml(title_rpr, item['title'])
                if item.get('tail'):
                    runs += run_xml(tail_rpr, ' - ' + item['tail'])
            elif kind == 'bullet':
                ppr, rpr = ex['bullet']
                runs = run_xml(rpr, item['text'])
            elif kind == 'label':
                ppr, lab_rpr, txt_rpr = ex['label']
                runs = run_xml(lab_rpr, item['label'].rstrip(':') + ': ') + run_xml(txt_rpr, item['text'])
            elif kind == 'text':
                ppr, rpr = ex['text']
                runs = run_xml(rpr, item['text'])
            elif kind == 'pagebreak':
                out.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
                continue
            elif kind == 'blank':
                out.append(ex.get('blank', '<w:p/>'))
                continue
            else:
                sys.exit('Unknown item kind in section "%s": %r' % (sec.get('title'), kind))
            if pb:
                ppr = with_page_break_before(ppr)
            out.append('<w:p>%s%s</w:p>' % (ppr, runs))
    return out


# ---------- cover letters ----------

def extract_letter(paras):
    texts = [para_text(p).strip() for p in paras]
    idx = [i for i, t in enumerate(texts) if t]
    if len(idx) < 6:
        sys.exit('This does not look like a cover letter base (name, contact line, date, greeting, body, signature).')
    name_i, contact_i, date_i = idx[0], idx[1], idx[2]
    greet_i = next((i for i in idx if texts[i].lower().startswith('dear ')), None)
    if greet_i is None:
        sys.exit('No greeting ("Dear ...") found in the letter.')
    sig_i = idx[-1]
    close_i = idx[-2]
    if not CLOSINGS.match(texts[close_i]):
        close_i = None
    body_end = close_i if close_i is not None else sig_i
    spec = {
        'type': 'letter',
        'date': texts[date_i],
        'recipient': [texts[i] for i in idx if date_i < i < greet_i],
        'greeting': texts[greet_i],
        'paragraphs': [texts[i] for i in idx if greet_i < i < body_end],
        'closing': texts[close_i] if close_i is not None else '',
        'signature': texts[sig_i],
    }
    roles = {'name': name_i, 'contact': contact_i, 'date': date_i, 'greeting': greet_i, 'signature': sig_i}
    rec = [i for i in idx if date_i < i < greet_i]
    body = [i for i in idx if greet_i < i < body_end]
    if rec:
        roles['recipient'] = rec[0]
        roles['recipient_last'] = rec[-1]
    if body:
        roles['body'] = body[0]
    if close_i is not None:
        roles['closing'] = close_i
    return spec, roles


def build_letter_body(paras, roles, spec):
    def ex(role, fallback='body'):
        i = roles.get(role, roles.get(fallback))
        p = paras[i]
        runs = runs_of(p)
        rpr = strip_lang(runs[0]['rpr']) if runs else ''
        return ppr_of(p), rpr

    def para(role, text, fallback='body'):
        ppr, rpr = ex(role, fallback)
        return '<w:p>%s%s</w:p>' % (ppr, run_xml(rpr, text))

    out = [paras[roles['name']], paras[roles['contact']]]
    out.append(para('date', spec['date']))
    rec = spec.get('recipient', [])
    for n, line in enumerate(rec):
        role = 'recipient_last' if n == len(rec) - 1 else 'recipient'
        out.append(para(role, line, 'date'))
    out.append(para('greeting', spec['greeting']))
    for text in spec.get('paragraphs', []):
        out.append(para('body', text))
    if spec.get('closing'):
        out.append(para('closing', spec['closing']))
    out.append(para('signature', spec.get('signature', AUTHOR)))
    return out


# ---------- packaging ----------

def update_core(core_xml, title):
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

    def set_tag(xml, tag, value, attrs=''):
        pat = re.compile(r'<%s(\s[^>]*)?(/>|>.*?</%s>)' % (re.escape(tag), re.escape(tag)), re.S)
        new = '<%s%s>%s</%s>' % (tag, attrs, esc(value), tag)
        if pat.search(xml):
            return pat.sub(lambda m: new, xml, count=1)
        return xml.replace('</cp:coreProperties>', new + '</cp:coreProperties>') \
            if '</cp:coreProperties>' in xml else xml.replace('</coreProperties>', new + '</coreProperties>')

    core_xml = set_tag(core_xml, 'dc:title', title)
    if AUTHOR:
        core_xml = set_tag(core_xml, 'dc:creator', AUTHOR)
        for tag in ('cp:lastModifiedBy', 'lastModifiedBy'):
            if '<%s' % tag in core_xml:
                core_xml = set_tag(core_xml, tag, AUTHOR)
    core_xml = re.sub(r'(<dcterms:modified[^>]*>).*?(</dcterms:modified>)', r'\g<1>%s\2' % now, core_xml)
    m = re.search(r'<(cp:)?revision>(\d+)</(cp:)?revision>', core_xml)
    if m:
        core_xml = core_xml.replace(m.group(0), m.group(0).replace(m.group(2), str(int(m.group(2)) + 1)))
    return core_xml


def base_author(base_path):
    with zipfile.ZipFile(base_path) as zf:
        if 'docProps/core.xml' not in zf.namelist():
            return ''
        core = zf.read('docProps/core.xml').decode('utf-8', 'replace')
    m = re.search(r'<dc:creator>([^<]*)</dc:creator>', core)
    return html.unescape(m.group(1)).strip() if m else ''


def write_docx(base_path, out_path, new_doc_xml, title):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or '.', exist_ok=True)
    tmp = out_path + '.tmp'
    with zipfile.ZipFile(base_path) as src, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == 'word/document.xml':
                data = new_doc_xml.encode('utf-8')
            elif info.filename == 'docProps/core.xml':
                data = update_core(data.decode('utf-8'), title).encode('utf-8')
            dst.writestr(info, data)
    os.replace(tmp, out_path)


# ---------- PDF ----------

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


def make_pdf(docx_path):
    exe = find_soffice()
    if not exe:
        print('NOTE  No PDF converter (LibreOffice) here. See Writing Rules, section 9.')
        return None
    outdir = os.path.dirname(os.path.abspath(docx_path))
    pdf = os.path.splitext(os.path.abspath(docx_path))[0] + '.pdf'
    if os.path.exists(pdf):
        os.remove(pdf)  # never leave an older PDF behind for the Applying agent to upload
    with tempfile.TemporaryDirectory() as profile:
        cmd = [exe, '-env:UserInstallation=%s' % pathlib.Path(profile).as_uri(), '--headless',
               '--convert-to', 'pdf', '--outdir', outdir, os.path.abspath(docx_path)]
        try:
            subprocess.run(cmd, capture_output=True, timeout=180, cwd=outdir)
        except (subprocess.TimeoutExpired, OSError) as exc:
            print('NOTE  PDF conversion failed (%s).' % exc)
            return None
    if not os.path.exists(pdf) or os.path.getmtime(pdf) < os.path.getmtime(docx_path):
        return None
    return pdf


def calibri_metrics_available():
    """True when Calibri or its metric twin Carlito is installed for LibreOffice, None when unknown."""
    exe = shutil.which('fc-list')
    if not exe:
        return None
    out = subprocess.run([exe], capture_output=True, text=True).stdout.lower()
    return 'carlito' in out or 'calibri' in out


def pdf_pages(pdf):
    exe = shutil.which('pdfinfo')
    if exe:
        res = subprocess.run([exe, pdf], capture_output=True, text=True)
        m = re.search(r'^Pages:\s+(\d+)', res.stdout, re.M)
        if m:
            return int(m.group(1))
    data = open(pdf, 'rb').read()
    return len(re.findall(rb'/Type\s*/Page(?![a-zA-Z])', data)) or None


def last_page_lines(pdf, pages):
    exe = shutil.which('pdftotext')
    if not exe or not pages:
        return None
    res = subprocess.run([exe, '-f', str(pages), '-l', str(pages), '-layout', pdf, '-'],
                         capture_output=True, text=True)
    return len([ln for ln in res.stdout.splitlines() if ln.strip()])


def report_pdf(docx_path, expected):
    if calibri_metrics_available() is False:
        print('FIX   Calibri and its look-alike Carlito are not installed here, so a PDF made here would use the '
              'wrong font and page count. Install fonts-crosextra-carlito, or make the PDF in Word '
              '(Writing Rules, section 9).')
        return 1
    pdf = make_pdf(docx_path)
    if not pdf:
        if expected:
            print('FIX   No PDF could be made, so the page count is not verified. Check it another way '
                  '(Writing Rules, section 9).')
            return 1
        return 0
    pages = pdf_pages(pdf)
    print('PDF   %s (%s page%s)' % (os.path.basename(pdf), pages, '' if pages == 1 else 's'))
    problems = 0
    if expected and pages and pages != expected:
        print('FIX   It runs to %s page(s) but should be %s.' % (pages, expected))
        problems += 1
    if pages and pages > 1:
        lines = last_page_lines(pdf, pages)
        if lines is not None and lines < 15:
            print('FIX   The last page has only %s lines. Fill it properly or cut to %s page(s).' % (lines, pages - 1))
            problems += 1
    return problems


# ---------- commands ----------

def load(path):
    with zipfile.ZipFile(path) as zf:
        doc = read_part(zf, 'word/document.xml')
    return doc


def detect_type(paras):
    kinds = classify_resume(paras)
    return 'resume' if 'section' in kinds else 'letter'


def cmd_extract(args):
    global BLUE
    if getattr(args, 'accent', None):
        BLUE = args.accent.strip().lstrip('#').upper()
    doc = load(args.base)
    _, paras, _, _ = split_body(doc)
    if detect_type(paras) == 'resume':
        spec = extract_resume(paras, classify_resume(paras))
    else:
        spec, _ = extract_letter(paras)
    spec['base'] = os.path.basename(args.base)
    text = json.dumps(spec, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            f.write(text + '\n')
        print('Saved %s' % args.out)
    else:
        print(text)


def validate(spec):
    """Clear messages instead of tracebacks for the usual spec mistakes."""
    need = {'entry': ['title'], 'bullet': ['text'], 'text': ['text'], 'label': ['label', 'text'],
            'pagebreak': [], 'blank': []}
    if spec.get('type', 'resume') == 'letter':
        for key in ('date', 'greeting', 'paragraphs'):
            if key not in spec:
                sys.exit('The letter spec is missing "%s".' % key)
        return
    for si, sec in enumerate(spec.get('sections', [])):
        if 'title' not in sec:
            sys.exit('Section %d has no "title".' % (si + 1))
        for ii, item in enumerate(sec.get('items', [])):
            kind = item.get('kind')
            if kind not in need:
                sys.exit('Section "%s", item %d: unknown kind %r (use entry, bullet, label, text or pagebreak).'
                         % (sec['title'], ii + 1, kind))
            missing = [k for k in need[kind] if not str(item.get(k, '')).strip()]
            if missing:
                sys.exit('Section "%s", item %d (%s) is missing: %s.' % (sec['title'], ii + 1, kind,
                                                                       ', '.join(missing)))


def cmd_build(args):
    try:
        with open(args.spec, encoding='utf-8') as f:
            spec = json.load(f)
    except json.JSONDecodeError as exc:
        sys.exit('%s is not valid JSON: %s' % (args.spec, exc))
    except OSError as exc:
        sys.exit('Could not read %s: %s' % (args.spec, exc))
    validate(spec)
    global AUTHOR, BLUE
    if args.accent:
        BLUE = args.accent.strip().lstrip('#').upper()
    AUTHOR = (args.author or spec.get('author') or base_author(args.base) or '').strip()
    if not AUTHOR:
        print('NOTE  No author found. Pass --author "Your Name" so the file details show your name.')
    doc = load(args.base)
    prefix, paras, sect, suffix = split_body(doc)
    base_type = detect_type(paras)
    if spec.get('type', base_type) != base_type:
        sys.exit('The spec is a %s but the base file is a %s.' % (spec.get('type'), base_type))
    if base_type == 'resume':
        kinds = classify_resume(paras)
        ex = resume_exemplars(paras, kinds)
        header = [p for p, k in zip(paras, kinds) if k == 'header']
        body = build_resume_body(header, spec, ex)
        default_title = ('%s - Resume' % AUTHOR) if AUTHOR else 'Resume'
    else:
        _, roles = extract_letter(paras)
        body = build_letter_body(paras, roles, spec)
        default_title = ('%s - Cover Letter' % AUTHOR) if AUTHOR else 'Cover Letter'
    new_doc = prefix + ''.join(body) + sect + suffix
    title = args.title or os.path.splitext(os.path.basename(args.out))[0] or default_title
    write_docx(args.base, args.out, new_doc, title)
    print('Saved %s' % args.out)
    problems = report_pdf(args.out, args.pages) if (args.pdf or args.pages) else 0
    sys.exit(1 if problems else 0)


def docx_text(path):
    doc = load(path)
    _, elems, _, _ = split_body(doc)
    lines = []
    for e in elems:
        if e.startswith('<w:tbl'):
            for cell in re.findall(r'<w:tc>.*?</w:tc>', e, re.S):
                for p in re.findall(r'<w:p[ >].*?</w:p>', cell, re.S):
                    t = para_text(p).strip()
                    if t:
                        lines.append(t)
        else:
            runs = runs_of(e)
            text = ''.join(('\n' if r['br'] and not r['text'] else '') + r['text'] for r in runs)
            numbered = '<w:numPr>' in ppr_of(e)
            if text.strip():
                lines.append(('- ' if numbered else '') + text.strip())
            else:
                lines.append('')
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(lines)).strip() + '\n'


def cmd_text(args):
    sys.stdout.write(docx_text(args.file))


def cmd_pdf(args):
    sys.exit(1 if report_pdf(args.file, args.pages) else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('extract')
    p.add_argument('base')
    p.add_argument('--accent', help='hex colour of entry headings in the base (default 17365D)')
    p.add_argument('-o', '--out')
    p.set_defaults(func=cmd_extract)
    p = sub.add_parser('build')
    p.add_argument('base')
    p.add_argument('spec')
    p.add_argument('out')
    p.add_argument('--pdf', action='store_true')
    p.add_argument('--pages', type=int)
    p.add_argument('--title')
    p.add_argument('--author', help='name for the file details (default: the spec, then the base file)')
    p.add_argument('--accent', help='hex colour of entry headings in the base (default 17365D)')
    p.set_defaults(func=cmd_build)
    p = sub.add_parser('text')
    p.add_argument('file')
    p.set_defaults(func=cmd_text)
    p = sub.add_parser('pdf')
    p.add_argument('file')
    p.add_argument('--pages', type=int)
    p.set_defaults(func=cmd_pdf)
    args = ap.parse_args()
    if getattr(args, 'out', None) and args.cmd == 'build' and not args.out.lower().endswith('.docx'):
        sys.exit('The output file must end in .docx')
    args.func(args)


if __name__ == '__main__':
    main()
