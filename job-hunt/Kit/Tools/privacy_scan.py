#!/usr/bin/env python3
"""Find personal details before you share or publish a folder (a fork of this kit, a zip for a friend).

Scans every file under ROOT, including the text inside .docx, .xlsx and .pptx files, their author
fields and PDF text and metadata, for:
  - terms you list in a deny file (your name, employers, school, city, accounts, project names)
  - email addresses outside the reserved example domains
  - phone numbers outside the fictional 555-0100 to 555-0199 range
  - home folder paths that carry a user name (C:\\Users\\name, /Users/name, /home/name)
  - links to private chats, projects and artifacts
With --git it also checks commit authors, committers and messages in the repository.

Usage:
  python3 "Kit/Tools/privacy_scan.py" ROOT --deny my-terms.txt [--deny-term "Jane Doe"] [--git] [--json]

The deny file holds one term per line ("#" starts a comment). Keep it OUTSIDE the folder you scan,
or it will match itself, and never commit it. Matching ignores case. Exit code 1 when anything is found.
Needs only Python 3 (pdftotext and pdfinfo from poppler-utils for PDFs, git for --git).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

TEXT_EXT = {'.md', '.txt', '.json', '.jsonl', '.py', '.js', '.mjs', '.ts', '.yml', '.yaml', '.toml', '.cfg', '.ini',
            '.html', '.htm', '.css', '.csv', '.tsv', '.xml', '.sh', '.ps1', '.bat', '.rst', ''}
OFFICE_EXT = {'.docx', '.xlsx', '.pptx', '.docm', '.xlsm'}
SKIP_DIRS = {'.git', '__pycache__', 'node_modules', '.venv', 'venv', '.mypy_cache', '.pytest_cache', '.ruff_cache'}
SAFE_DOMAINS = {'example.com', 'example.org', 'example.net', 'anthropic.com', 'users.noreply.github.com'}

EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})')
PHONE = re.compile(r'(?<![\d.])(?:\+?1[ .-]?)?\(?(\d{3})\)?[ .-]?(\d{3})[ .-]?(\d{4})(?!\d)')
HOME_PATH = re.compile(r'([A-Za-z]:\\\\?Users\\\\?|/Users/|/home/)([A-Za-z0-9._-]+)')
PRIVATE_LINK = re.compile(r'https?://(?:www\.)?(claude\.ai/(?:chat|project|code/project|code/session|artifact|share)'
                          r'|chatgpt\.com/(?:c|share)|docs\.google\.com/(?:document|spreadsheets)/d)[^\s)"\'>]*', re.I)
GENERIC_HOMES = {'user', 'runner', 'root', 'you', 'name', 'username', 'yourname', 'me', 'example', 'ubuntu', 'node',
                 'shared', 'public', 'default', 'admin', 'claude', 'vscode', 'linuxbrew', '<you>', 'jane', 'runneradmin'}


def load_terms(paths, extra):
    terms = []
    for path in paths or []:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.split('#', 1)[0].strip()
                if line:
                    terms.append(line)
    terms += [t for t in (extra or []) if t.strip()]
    seen, out = set(), []
    for t in terms:
        if t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    return out


def term_patterns(terms):
    pats = []
    for t in terms:
        body = re.escape(t)
        # whole word when the term starts and ends with a letter or digit, so "Ann" doesn't hit "Annual"
        left = r'(?<![A-Za-z0-9])' if re.match(r'\w', t) else ''
        right = r'(?![A-Za-z0-9])' if re.search(r'\w$', t) else ''
        pats.append((t, re.compile(left + body + right, re.I)))
    return pats


def office_text(path):
    parts = []
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.endswith('.xml') and not name.endswith('.rels'):
                continue
            xml = z.read(name).decode('utf-8', 'replace')
            if name == 'docProps/core.xml' or name == 'docProps/app.xml':
                parts.append(('metadata', re.sub(r'<[^>]+>', ' ', xml)))
            else:
                text = re.sub(r'<[^>]+>', ' ', xml)
                parts.append((name, text))
    return parts


def pdf_parts(path):
    parts = []
    exe = shutil.which('pdftotext')
    if exe:
        res = subprocess.run([exe, '-enc', 'UTF-8', path, '-'], capture_output=True)
        parts.append(('text', res.stdout.decode('utf-8', 'replace')))
    info = shutil.which('pdfinfo')
    if info:
        res = subprocess.run([info, path], capture_output=True)
        parts.append(('metadata', res.stdout.decode('utf-8', 'replace')))
    if not parts:
        data = open(path, 'rb').read()
        parts.append(('raw', data.decode('latin-1')))
    return parts


def file_parts(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in OFFICE_EXT:
            return office_text(path)
        if ext == '.pdf':
            return pdf_parts(path)
        if ext in TEXT_EXT or os.path.getsize(path) < 200_000:
            with open(path, 'rb') as f:
                data = f.read()
            if b'\x00' in data[:4096]:
                return []  # binary
            return [('text', data.decode('utf-8', 'replace'))]
    except (OSError, zipfile.BadZipFile) as exc:
        return [('error', f'could not read ({exc})')]
    return []


def scan_text(label, where, text, pats, hits):
    lines = text.splitlines() or [text]
    for n, line in enumerate(lines, 1):
        loc = f'{label}:{n}' if where == 'text' else f'{label} [{where}]'
        for term, rx in pats:
            for m in rx.finditer(line):
                hits.append({'file': loc, 'kind': 'term', 'match': term, 'context': line.strip()[:160]})
        for m in EMAIL.finditer(line):
            domain = m.group(1).lower()
            if not any(domain == d or domain.endswith('.' + d) for d in SAFE_DOMAINS):
                hits.append({'file': loc, 'kind': 'email', 'match': m.group(0), 'context': line.strip()[:160]})
        for m in PHONE.finditer(line):
            area, exch, last = m.groups()
            if exch == '555' and 100 <= int(last) <= 199:
                continue  # the reserved fictional range, for examples
            if not re.search(r'[()\-. +]', m.group(0)):
                continue  # a bare 10-digit number is more likely an ID or a timestamp than a phone
            hits.append({'file': loc, 'kind': 'phone', 'match': m.group(0), 'context': line.strip()[:160]})
        for m in HOME_PATH.finditer(line):
            if m.group(2).lower() not in GENERIC_HOMES:
                hits.append({'file': loc, 'kind': 'home path', 'match': m.group(0), 'context': line.strip()[:160]})
        for m in PRIVATE_LINK.finditer(line):
            hits.append({'file': loc, 'kind': 'private link', 'match': m.group(0)[:80], 'context': line.strip()[:160]})


def scan_tree(root, pats, skip_paths):
    hits = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root)
            if os.path.abspath(path) in skip_paths:
                continue
            for term, rx in pats:
                if rx.search(rel):
                    hits.append({'file': rel, 'kind': 'file name', 'match': term, 'context': rel})
            for where, text in file_parts(path):
                if where == 'error':
                    hits.append({'file': rel, 'kind': 'unreadable', 'match': '', 'context': text})
                    continue
                scan_text(rel, where, text, pats, hits)
    return hits


def scan_git(root, pats):
    hits = []
    git = shutil.which('git')
    if not git:
        return [{'file': 'git', 'kind': 'unreadable', 'match': '', 'context': 'git is not installed'}]
    res = subprocess.run([git, '-C', root, 'log', '--all', '--format=%H%x00%an <%ae>%x00%cn <%ce>%x00%B%x1e'],
                         capture_output=True, text=True)
    if res.returncode:
        return [{'file': 'git', 'kind': 'unreadable', 'match': '', 'context': res.stderr.strip()[:160]}]
    for record in res.stdout.split('\x1e'):
        fields = record.strip('\n').split('\x00')
        if len(fields) < 4:
            continue
        sha, author, committer, message = fields[0][:10], fields[1], fields[2], fields[3]
        scan_text(f'commit {sha} author', 'metadata', author, pats, hits)
        scan_text(f'commit {sha} committer', 'metadata', committer, pats, hits)
        scan_text(f'commit {sha} message', 'metadata', message, pats, hits)
    return hits


def main():
    ap = argparse.ArgumentParser(description='Find personal details before you share or publish a folder.')
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--deny', action='append', help='file with one term per line (repeatable)')
    ap.add_argument('--deny-term', action='append', help='one more term (repeatable)')
    ap.add_argument('--safe-domain', action='append', default=[], help='email domain that is fine to publish')
    ap.add_argument('--git', action='store_true', help='also check commit authors and messages')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    SAFE_DOMAINS.update(d.lower() for d in a.safe_domain)
    terms = load_terms(a.deny, a.deny_term)
    pats = term_patterns(terms)
    skip = {os.path.abspath(p) for p in (a.deny or [])}
    hits = scan_tree(a.root, pats, skip)
    if a.git:
        hits += scan_git(a.root, pats)
    if a.json:
        print(json.dumps({'terms': len(terms), 'hits': hits}, indent=1))
    else:
        if not terms:
            print('NOTE  No deny terms given, so only emails, phones, home paths and private links were checked.')
        for h in hits:
            print(f"FOUND {h['kind']:<12} {h['match']!s:<28} {h['file']}  |  {h['context']}")
        print(f'Result: {len(hits)} finding(s) across {a.root} ({len(terms)} deny term(s)' +
              (', git history included)' if a.git else ')'))
    sys.exit(1 if hits else 0)


if __name__ == '__main__':
    main()
