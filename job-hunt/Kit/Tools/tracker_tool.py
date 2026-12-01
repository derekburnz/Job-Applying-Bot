#!/usr/bin/env python3
"""Safe reads and writes for Job Tracker.xlsx.

Every helper writes the tracker through this tool, so scheduled runs, parallel tailoring tasks and chat
sessions can't overwrite each other. Each write takes a lock, reloads the file, changes only the cells it
names and saves. If the file can't be saved (for example it's open in Excel), the change is queued in
Reports/Pending Tracker Updates.jsonl and applied on the next write. Rows are never deleted.

Run from the Job Hunt Kit folder (the one that holds Kit and My Files). Needs openpyxl (pip install openpyxl).

  create                                                            makes a new, empty Job Tracker.xlsx
  upgrade                                                           adds the sheets and columns a newer kit
                                                                    needs to an older tracker, keeping every row
  add-job      --set "Company=..." --set "Job Title=..." ...        prints the new job #
  update-job N --set "Status=Applied" --set "Applied Date=2026-10-09"
  add-item     --set "What's Needed=..." --set "Type=Question" --set "Job #=12" ...
               prints the item #. An identical open item reuses its # and adds the job to it
  update-item N --set "Done=Yes"
  add-row SHEET --set ...                                           Interviews, Portal Accounts or Contacts
  update-row SHEET --match "Company or Site=..." --set ...
  find SHEET [--where "Status=Tailored"] [--not "Done=Yes"]         prints matching rows as JSON
  get-job N
  set-cell SHEET CELL VALUE                                         for example "How To Use" B14 "2026-10-09 18:10"
  count                                                             how many applied, interviews and offers
"""
import argparse
import datetime
import json
import os
import shutil
import sys
import tempfile
import time

TRACKER = 'Job Tracker.xlsx'
PENDING = os.path.join('Reports', 'Pending Tracker Updates.jsonl')
BACKUP = os.path.join('Reports', 'Job Tracker (backup).xlsx')
LOCK_STALE_SECONDS = 600
LOCK_WAIT_SECONDS = 120
NUMBER_COLS = {'#', 'Match %', 'Job #'}
APPLIED_STATUSES = {'applied', 'interview', 'offer', 'not selected'}
STATUSES = ['Found', 'Picked', 'Tailored', 'Applying', 'Applied', 'Waiting on you', 'Interview', 'Offer',
            'Not selected', 'Skipped', 'Closed']
ITEM_TYPES = ['Question', 'Skill check', 'Log in', 'Create account', 'Verify email', 'Captcha', 'Assessment',
              'Upload', 'Approval', 'Review and Submit', 'Send email', 'Pick an interview time', 'Low match',
              'Finish setup', 'Other']

# name: (columns as (header, width, dropdown or None), rows of help text when the sheet is created)
SCHEMA = {
    'Jobs': [
        ('#', 5, None), ('Date Found', 11, None), ('Company', 22, None), ('Job Title', 28, None),
        ('Job ID', 11, None), ('Location', 18, None), ('Commute', 14, None),
        ('Work Mode', 10, ['On-site', 'Hybrid', 'Remote', 'Unknown']), ('Job Type', 16, None), ('Pay', 14, None),
        ('Match %', 8, None), ('Eligible', 9, ['Yes', 'Check', 'No']),
        ('Cover Letter', 12, ['Required', 'Optional', 'Not possible']), ('Link', 30, None),
        ('Closing Date', 11, None), ('Source', 14, None), ('Apply Method', 18, None),
        ('Account Needed', 10, ['Yes', 'No', 'Unknown']), ('Status', 14, STATUSES), ('Picked On', 11, None),
        ('Picked By', 10, ['Me', 'Auto-pick']), ('Resume File', 26, None), ('Cover Letter File', 26, None),
        ('Applied Date', 11, None), ('Confirmation', 16, None), ('Follow-up Date', 11, None),
        ('Referred By', 14, None), ('Notes', 36, None)],
    'Waiting On You': [
        ('#', 5, None), ('Date Added', 11, None), ('Company', 20, None), ('Job Title', 24, None),
        ('Job #', 7, None), ("What's Needed", 44, None), ('Type', 14, ITEM_TYPES), ('Checked', 20, None),
        ('Link', 28, None), ('Deadline', 11, None), ('Your Answer', 28, None),
        ('Saved to Standard Answers', 12, ['Yes', 'No']), ('Done', 7, ['Yes', 'No'])],
    'Interviews': [
        ('#', 5, None), ('Job #', 7, None), ('Company', 20, None), ('Job Title', 24, None),
        ('Stage', 13, ['Phone screen', 'First interview', 'Second interview', 'Panel', 'Final', 'Other']),
        ('Date and Time', 17, None), ('Format', 10, ['Phone', 'Video', 'In person']), ('Interviewers', 24, None),
        ('Prep File', 26, None), ('Thank-you', 12, None),
        ('Outcome', 13, ['Pending', 'Next round', 'Offer', 'Not selected', 'Withdrew']), ('Notes', 34, None)],
    'Portal Accounts': [
        ('Company or Site', 24, None), ('Website', 34, None), ('Login Email', 28, None),
        ('Account Created', 10, ['Yes', 'No', 'Unknown']), ('Created On', 11, None), ('Site Type', 14, None),
        ('Notes', 36, None)],
    'Contacts': [
        ('Name', 22, None), ('Company', 20, None), ('How I Know Them', 24, None),
        ('Channel', 11, ['Email', 'LinkedIn', 'Phone', 'In person']), ('Last Contact', 11, None),
        ('Next Step', 26, None), ('Notes', 36, None)],
}
JOB_COLORS = {'Waiting on you': 'FCE4D6', 'Picked': 'FFF2CC', 'Tailored': 'FFF2CC', 'Applied': 'E2EFDA',
              'Interview': 'DDEBF7', 'Offer': 'C6EFCE'}
NAVY = '17365D'
ROWS = 1000


def need_openpyxl():
    try:
        import openpyxl  # noqa: F401
        return openpyxl
    except ImportError:
        sys.exit('openpyxl is missing. Run: pip install openpyxl (add --break-system-packages if pip asks). If it '
                 'cannot be installed, see "If the tools can\'t run" in Kit/Tools/README.md.')


class Lock:
    """A lock file that works even in folders where files can't be deleted: a lock file that says "free" (or is
    older than 10 minutes) counts as unlocked."""

    def __init__(self, path):
        self.path = path + '.lock'

    def _is_free(self):
        try:
            with open(self.path, encoding='utf-8') as f:
                content = f.read().strip()
            age = time.time() - os.path.getmtime(self.path)
        except FileNotFoundError:
            return True
        return content in ('', 'free') or age > LOCK_STALE_SECONDS

    def __enter__(self):
        start = time.time()
        me = json.dumps({'pid': os.getpid(), 'time': time.time(), 'cmd': sys.argv[1:]})
        while True:
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, me.encode())
                os.close(fd)
                return self
            except FileExistsError:
                if self._is_free():
                    with open(self.path, 'w', encoding='utf-8') as f:
                        f.write(me)
                    time.sleep(0.2)
                    with open(self.path, encoding='utf-8') as f:
                        if f.read().strip() == me:
                            return self
                if time.time() - start > LOCK_WAIT_SECONDS:
                    sys.exit('The tracker is busy (another task holds the lock). Try again in a minute.')
                time.sleep(1.5)

    def __exit__(self, *exc):
        try:
            os.remove(self.path)
        except OSError:
            with open(self.path, 'w', encoding='utf-8') as f:
                f.write('free')


def headers(ws):
    return {str(c.value).strip(): c.column for c in ws[1] if c.value is not None}


def last_row(ws):
    """Last row with anything in column 1 to 4 (the sheets pre-format empty rows)."""
    for r in range(ws.max_row, 1, -1):
        if any(ws.cell(row=r, column=c).value not in (None, '') for c in range(1, 5)):
            return r
    return 1


def coerce(col, value):
    if value is None:
        return None
    if col in NUMBER_COLS and str(value).strip().isdigit():
        return int(value)
    return value


def parse_sets(pairs):
    out = {}
    for p in pairs or []:
        if '=' not in p:
            sys.exit('Use --set "Column=value", got: %s' % p)
        k, v = p.split('=', 1)
        out[k.strip()] = v.strip()
    return out


def check_cols(ws, values):
    h = headers(ws)
    bad = [k for k in values if k not in h]
    if bad:
        sys.exit('Unknown column(s) on %s: %s\nValid: %s\nIf the tracker came from an older kit, run: '
                 'python3 "Kit/Tools/tracker_tool.py" upgrade' % (ws.title, ', '.join(bad), ', '.join(h)))
    return h


def row_dict(ws, r):
    h = headers(ws)
    return {k: ws.cell(row=r, column=c).value for k, c in h.items()}


def next_number(ws):
    nums = [ws.cell(row=r, column=1).value for r in range(2, last_row(ws) + 1)]
    nums = [n for n in nums if isinstance(n, int)]
    return (max(nums) + 1) if nums else 1


def find_row(ws, col, value):
    h = headers(ws)
    c = h[col]
    for r in range(2, last_row(ws) + 1):
        v = ws.cell(row=r, column=c).value
        if v is not None and str(v).strip().lower() == str(value).strip().lower():
            return r
    return None


# ---------- building and upgrading the workbook ----------

def style_header(cell):
    from openpyxl.styles import Alignment, Font, PatternFill
    cell.font = Font(name='Arial', size=10, bold=True, color='FFFFFF')
    cell.fill = PatternFill('solid', fgColor=NAVY)
    cell.alignment = Alignment(wrap_text=True, vertical='center')


def letter_of(ws, header):
    from openpyxl.utils import get_column_letter
    return get_column_letter(headers(ws)[header])


def format_sheet(ws, name):
    """Dropdowns, widths, frozen header and row colours for every column in SCHEMA that the sheet has."""
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    h = headers(ws)
    ws.freeze_panes = 'B2'
    ws.row_dimensions[1].height = 30
    ws.data_validations.dataValidation = []
    for col, width, choices in SCHEMA[name]:
        if col not in h:
            continue
        letter = get_column_letter(h[col])
        ws.column_dimensions[letter].width = width
        style_header(ws.cell(row=1, column=h[col]))
        if choices:
            dv = DataValidation(type='list', formula1='"%s"' % ','.join(choices), allow_blank=True,
                                showErrorMessage=False)
            dv.add(f'{letter}2:{letter}{ROWS + 1}')
            ws.add_data_validation(dv)
    last = get_column_letter(ws.max_column)
    for r in range(2, ROWS + 2):
        for c in range(1, ws.max_column + 1):
            cell = ws.cell(row=r, column=c)
            if cell.value is None:
                cell.font = Font(name='Arial', size=10)
                cell.alignment = Alignment(wrap_text=True, vertical='top')
    ws.conditional_formatting._cf_rules.clear()
    area = f'A2:{last}{ROWS + 1}'
    if name == 'Jobs' and 'Status' in h:
        s = get_column_letter(h['Status'])
        for status, color in JOB_COLORS.items():
            ws.conditional_formatting.add(area, FormulaRule(formula=[f'${s}2="{status}"'],
                                                            fill=PatternFill('solid', fgColor=color)))
    if name == 'Waiting On You' and "What's Needed" in h and 'Done' in h:
        n, d = get_column_letter(h["What's Needed"]), get_column_letter(h['Done'])
        ws.conditional_formatting.add(area, FormulaRule(formula=[f'AND(${n}2<>"",${d}2<>"Yes")'],
                                                        fill=PatternFill('solid', fgColor='FCE4D6')))


def write_how_to_use(wb):
    """The front sheet: counts that follow the real column letters, then a short guide."""
    from openpyxl.styles import Alignment, Font
    keep = {}
    if 'How To Use' in wb.sheetnames:
        old = wb['How To Use']
        for row in old.iter_rows():
            for c in row:
                if c.value == 'Last inbox check':
                    keep['inbox'] = old.cell(row=c.row, column=c.column + 1).value
                if c.value == 'Applied before this tracker':
                    keep['before'] = old.cell(row=c.row, column=c.column + 1).value
        wb.remove(old)
    ws = wb.create_sheet('How To Use', 0)
    jobs, items = wb['Jobs'], wb['Waiting On You']
    st = letter_of(jobs, 'Status')
    co = letter_of(jobs, 'Company')
    need, done = letter_of(items, "What's Needed"), letter_of(items, 'Done')
    st_range = f'Jobs!{st}2:{st}{ROWS + 1}'
    title, head, body = (Font(name='Arial', size=16, bold=True, color=NAVY),
                         Font(name='Arial', size=12, bold=True, color=NAVY), Font(name='Arial', size=10))
    rows = [
        ('Job Tracker', None, title),
        ('Claude keeps this file up to date. Open it anytime to see where every job stands. Rows are never '
         'deleted; the Status changes instead.', None, body),
        None,
        ('At a glance', None, head),
        ('Jobs found', f'=COUNTA(Jobs!{co}2:{co}{ROWS + 1})', body),
        ('Picked or tailored', f'=COUNTIF({st_range},"Picked")+COUNTIF({st_range},"Tailored")', body),
        ('Applied (all time)', f'=COUNTIF({st_range},"Applied")+COUNTIF({st_range},"Interview")+'
                               f'COUNTIF({st_range},"Offer")+COUNTIF({st_range},"Not selected")+B13', body),
        ('Waiting on you (jobs)', f'=COUNTIF({st_range},"Waiting on you")', body),
        ('Open items on your list', f"=COUNTIFS('Waiting On You'!{need}2:{need}{ROWS + 1},\"<>\","
                                    f"'Waiting On You'!{done}2:{done}{ROWS + 1},\"<>Yes\")", body),
        ('Interviews', f'=COUNTIF({st_range},"Interview")', body),
        ('Offers', f'=COUNTIF({st_range},"Offer")', body),
        None,
        ('Applied before this tracker', keep.get('before', 0), body),
        ('Last inbox check', keep.get('inbox', 'Not run yet'), body),
        None,
        ('The sheets', None, head),
        ('Jobs', 'Every job Claude has shown you, one row each, numbered in the # column. Reply to Claude with '
                 'those numbers.', body),
        ('Waiting On You', 'Questions only you can answer and things only you can do, like signing in. Rows stay '
                           'orange until they are done. Reply with the item numbers, like "1 yes, 2 no".', body),
        ('Interviews', 'Every interview: when, how, who and what happened.', body),
        ('Portal Accounts', 'Job sites where you have an account and the email you used. Never passwords.', body),
        ('Contacts', 'People who might help: referrals, references and networking.', body),
        None,
        ('What each status means', None, head),
        ('Found', 'Shown to you in a job list.', body),
        ('Picked', 'You chose it (or your auto-pick setting did). Claude makes the resume and cover letter.', body),
        ('Tailored', 'Resume and cover letter are ready.', body),
        ('Applying', 'Claude is filling in the application right now.', body),
        ('Applied', 'Submitted. The confirmation is saved in the job\'s folder.', body),
        ('Waiting on you', 'Parked until you answer something or do something only you can do.', body),
        ('Interview, Offer, Not selected', 'What happened after applying.', body),
        ('Skipped', 'You passed on it.', body),
        ('Closed', 'The posting closed before you applied.', body),
    ]
    r = 1
    for item in rows:
        if item:
            label, value, font = item
            ws.cell(row=r, column=1, value=label).font = font
            if value is not None:
                cell = ws.cell(row=r, column=2, value=value)
                cell.font = Font(name='Arial', size=10, bold=str(value).startswith('='))
                cell.alignment = Alignment(wrap_text=True, vertical='top', horizontal='left')
        r += 1
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 90
    assert ws['A13'].value == 'Applied before this tracker' and ws['A14'].value == 'Last inbox check'


def create(path):
    openpyxl = need_openpyxl()
    if os.path.exists(path):
        sys.exit(f'{path} already exists. Use "upgrade" to bring an older tracker up to date.')
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, cols in SCHEMA.items():
        ws = wb.create_sheet(name)
        for i, (col, _, _) in enumerate(cols, start=1):
            ws.cell(row=1, column=i, value=col)
        format_sheet(ws, name)
    write_how_to_use(wb)
    save(wb, path)
    print(f'Created {path}')


def upgrade(path):
    """Add missing sheets and columns. Existing rows and columns stay where they are; new columns go at the end."""
    openpyxl = need_openpyxl()
    with Lock(path):
        wb = openpyxl.load_workbook(path)
        changes = []
        for name, cols in SCHEMA.items():
            if name not in wb.sheetnames:
                ws = wb.create_sheet(name)
                for i, (col, _, _) in enumerate(cols, start=1):
                    ws.cell(row=1, column=i, value=col)
                changes.append(f'added sheet {name}')
            else:
                ws = wb[name]
                if name == 'Portal Accounts' and 'Account' in headers(ws) and 'Account Created' not in headers(ws):
                    ws.cell(row=1, column=headers(ws)['Account'], value='Account Created')
                if name == 'Interviews' and 'Role' in headers(ws) and 'Job Title' not in headers(ws):
                    ws.cell(row=1, column=headers(ws)['Role'], value='Job Title')
                have = headers(ws)
                for col, _, _ in cols:
                    if col not in have:
                        c = ws.max_column + 1
                        while ws.cell(row=1, column=c - 1).value in (None, '') and c > 2:
                            c -= 1
                        ws.cell(row=1, column=c, value=col)
                        have = headers(ws)
                        changes.append(f'{name}: added column {col}')
            format_sheet(ws, name)
        write_how_to_use(wb)
        save(wb, path)
    print('Upgraded the tracker. ' + ('; '.join(changes) if changes else 'It already had every sheet and column.'))


def save(wb, path):
    """Save to a temporary file first, then copy over the tracker, so a failed save never leaves half a file."""
    fd, tmp = tempfile.mkstemp(suffix='.xlsx')
    os.close(fd)
    try:
        wb.save(tmp)
        if os.path.exists(path):
            os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
            try:
                shutil.copyfile(path, BACKUP)
            except OSError:
                pass
        shutil.copyfile(tmp, path)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


# ---------- edits ----------

def apply_op(wb, op):
    kind, sheet, values = op['op'], op.get('sheet'), op.get('values', {})
    if kind == 'add-job':
        ws = wb['Jobs']
        h = check_cols(ws, values)
        r = last_row(ws) + 1
        n = next_number(ws)
        values = dict(values)
        values['#'] = n
        values.setdefault('Date Found', datetime.date.today().isoformat())
        values.setdefault('Status', 'Found')
        for k, v in values.items():
            ws.cell(row=r, column=h[k], value=coerce(k, v))
        return n
    if kind in ('update-job', 'update-item'):
        ws = wb['Jobs' if kind == 'update-job' else 'Waiting On You']
        h = check_cols(ws, values)
        r = find_row(ws, '#', op['number'])
        if not r:
            sys.exit('No row #%s on %s.' % (op['number'], ws.title))
        for k, v in values.items():
            ws.cell(row=r, column=h[k], value=coerce(k, v))
        return op['number']
    if kind == 'add-item':
        ws = wb['Waiting On You']
        h = check_cols(ws, values)
        need = values.get("What's Needed", '').strip().lower()
        if need:
            for r in range(2, last_row(ws) + 1):
                d = row_dict(ws, r)
                if str(d.get("What's Needed") or '').strip().lower() == need and str(d.get('Done') or '') != 'Yes':
                    for col in ('Job #', 'Company', 'Job Title'):
                        if col not in h:
                            continue
                        new = str(values.get(col) or '').strip()
                        old = str(d.get(col) or '').strip()
                        if new and new not in [x.strip() for x in old.split(',')]:
                            ws.cell(row=r, column=h[col], value=(old + ', ' + new) if old else new)
                    return d['#']
        r = last_row(ws) + 1
        n = next_number(ws)
        values = dict(values)
        values['#'] = n
        values.setdefault('Date Added', datetime.date.today().isoformat())
        for k, v in values.items():
            ws.cell(row=r, column=h[k], value=coerce(k, v))
        return n
    if kind == 'add-row':
        ws = wb[sheet]
        h = check_cols(ws, values)
        r = last_row(ws) + 1
        values = dict(values)
        if '#' in h and '#' not in values:
            values['#'] = next_number(ws)
        for k, v in values.items():
            ws.cell(row=r, column=h[k], value=coerce(k, v))
        return values.get('#', r)
    if kind == 'update-row':
        ws = wb[sheet]
        h = check_cols(ws, values)
        col, val = op['match'].split('=', 1)
        r = find_row(ws, col.strip(), val.strip())
        if not r:
            sys.exit('No row on %s where %s.' % (sheet, op['match']))
        for k, v in values.items():
            ws.cell(row=r, column=h[k], value=coerce(k, v))
        return r
    if kind == 'set-cell':
        wb[sheet][op['cell']] = op['value']
        return op['cell']
    sys.exit('Unknown operation %s' % kind)


def write(op):
    openpyxl = need_openpyxl()
    if not os.path.exists(TRACKER):
        sys.exit('No %s here. Run this from the Job Hunt Kit folder, or make one with: '
                 'python3 "Kit/Tools/tracker_tool.py" create' % TRACKER)
    with Lock(TRACKER):
        wb = openpyxl.load_workbook(TRACKER)
        queued = []
        if os.path.exists(PENDING):
            with open(PENDING, encoding='utf-8') as f:
                queued = [json.loads(line) for line in f if line.strip()]
        for q in queued:
            apply_op(wb, q)
        result = apply_op(wb, op)
        try:
            save(wb, TRACKER)
        except (PermissionError, OSError) as exc:
            os.makedirs(os.path.dirname(PENDING), exist_ok=True)
            with open(PENDING, 'a', encoding='utf-8') as f:
                f.write(json.dumps(op) + '\n')
            print('NOTE  Could not save the tracker (%s). The change is queued and will be applied on the next '
                  'write. If it is open in Excel, close it.' % exc)
            return result
        if queued:
            try:
                os.remove(PENDING)
            except OSError:
                open(PENDING, 'w').close()
            print('Applied %d queued change(s).' % len(queued))
    return result


def read_rows(sheet, where, where_not=None):
    openpyxl = need_openpyxl()
    wb = openpyxl.load_workbook(TRACKER, read_only=True, data_only=True)
    ws = wb[sheet]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    head = [str(h).strip() if h is not None else '' for h in rows[0]]
    out = []
    norm = lambda v: str(v if v is not None else '').strip().lower()
    for vals in rows[1:]:
        d = {head[i]: vals[i] for i in range(min(len(head), len(vals))) if head[i]}
        if not any(v not in (None, '') for v in list(d.values())[:4]):
            continue
        if all(norm(d.get(k)) == v.strip().lower() for k, v in where.items()) and \
                not any(norm(d.get(k)) == v.strip().lower() for k, v in (where_not or {}).items()):
            out.append(d)
    return out


def count():
    openpyxl = need_openpyxl()
    wb = openpyxl.load_workbook(TRACKER, read_only=True)
    before = 0
    if 'How To Use' in wb.sheetnames:
        for row in wb['How To Use'].iter_rows(max_col=2, values_only=True):
            if row[0] == 'Applied before this tracker':
                try:
                    before = int(float(str(row[1] or 0)))
                except ValueError:
                    before = 0
    jobs = read_rows('Jobs', {})
    status = lambda d: str(d.get('Status') or '').strip().lower()
    applied = [d for d in jobs if d.get('Applied Date') not in (None, '') or status(d) in APPLIED_STATUSES]
    interviewed = set()
    if 'Interviews' in wb.sheetnames:
        interviewed = {str(d.get('Job #')).strip() for d in read_rows('Interviews', {}) if d.get('Job #')}
    interviews = [d for d in jobs if status(d) in ('interview', 'offer') or str(d.get('#')).strip() in interviewed]
    offers = [d for d in jobs if status(d) == 'offer']
    print('Applied     %d total%s' % (len(applied) + before, ' (%d before this tracker)' % before if before else ''))
    print('Interviews  %d' % len(interviews))
    print('Offers      %d' % len(offers))
    print('\nApplied jobs:' if applied else '\nNo applied jobs in the tracker yet.')
    for d in sorted(applied, key=lambda d: str(d.get('Applied Date') or '')):
        date = str(d.get('Applied Date') or '')[:10] or 'no date'
        print('#%s  %s  %s - %s  (%s)' % (d.get('#'), date, d.get('Company'), d.get('Job Title'), d.get('Status')))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', choices=['create', 'upgrade', 'add-job', 'update-job', 'add-item', 'update-item',
                                        'add-row', 'update-row', 'find', 'get-job', 'set-cell', 'count'])
    ap.add_argument('args', nargs='*')
    ap.add_argument('--set', action='append', default=[])
    ap.add_argument('--where', action='append', default=[])
    ap.add_argument('--not', dest='where_not', action='append', default=[])
    ap.add_argument('--match')
    a = ap.parse_args()
    values = parse_sets(a.set)
    if a.command == 'create':
        create(a.args[0] if a.args else TRACKER)
    elif a.command == 'upgrade':
        upgrade(a.args[0] if a.args else TRACKER)
    elif a.command in ('add-job', 'add-item'):
        print(write({'op': a.command, 'values': values}))
    elif a.command in ('update-job', 'update-item'):
        if not a.args:
            sys.exit('Give the # number.')
        print(write({'op': a.command, 'number': int(a.args[0]), 'values': values}))
    elif a.command == 'add-row':
        print(write({'op': 'add-row', 'sheet': a.args[0], 'values': values}))
    elif a.command == 'update-row':
        print(write({'op': 'update-row', 'sheet': a.args[0], 'match': a.match, 'values': values}))
    elif a.command == 'set-cell':
        sheet, cell, value = a.args[0], a.args[1], ' '.join(a.args[2:])
        print(write({'op': 'set-cell', 'sheet': sheet, 'cell': cell, 'value': value}))
    elif a.command == 'find':
        print(json.dumps(read_rows(a.args[0], parse_sets(a.where), parse_sets(a.where_not)), indent=1, default=str))
    elif a.command == 'get-job':
        rows = read_rows('Jobs', {'#': a.args[0]})
        print(json.dumps(rows[0] if rows else None, indent=1, default=str))
    elif a.command == 'count':
        count()


if __name__ == '__main__':
    main()
