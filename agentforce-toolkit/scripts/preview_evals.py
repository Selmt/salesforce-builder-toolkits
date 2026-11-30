#!/usr/bin/env python3
"""Runs preview evals for Agent Script agents: each case in a YAML file against the local authoring bundle, with live
actions (agentforce-toolkit lesson 06, "Automated evals before every publish").

    cd <sfdx project root>
    python3 preview_evals.py --org <alias> --cases evals/cases.yaml [--only id1,id2] [--workers 3] [--repeat N]

For each case: a fresh `sf agent preview` session, one `send` per turn, then the checks. Facts (expected figures) are
computed live from SOQL and Data 360 SQL before the run. Which actions ran in a turn comes from the local trace files
(.sfdx/agents/<bundle>/sessions/<id>/traces). Exit code 1 when any case fails. Report: <cases dir>/out/<timestamp>.json
(keep it out of git: it contains org data).
"""
import argparse
import concurrent.futures
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import threading
import time

import yaml

START_LOCK = threading.Lock()
ROOT = os.getcwd()


def sh(args, timeout=300):
    r = subprocess.run(args, capture_output=True, text=True, cwd=ROOT, timeout=timeout)
    out = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', r.stdout)
    try:
        return json.loads(out)
    except ValueError:
        return {'raw': out[-800:], 'err': r.stderr[-400:]}


def fact_value(org, spec):
    year = datetime.date.today().year
    if 'soql' in spec:
        d = sh(['sf', 'data', 'query', '-o', org, '-q', spec['soql'], '--json'])
        return float(d['result']['totalSize'])
    body = '/tmp/evals_sql.json'
    with open(body, 'w') as f:
        json.dump({'sql': spec['sql'].format(year=year)}, f)
    d = sh(['sf', 'api', 'request', 'rest', '/services/data/v66.0/ssot/query-sql', '-o', org, '--method', 'POST', '--body', '@' + body])
    return float(d['data'][0][0] or 0)


NUM = re.compile(r"(\d[\d.,'’\u202f ]*\d|\d)\s?(million|milioni|millionen|mio|m|k|thousand|mila|tausend)?(?![a-z])", re.I)
MULT = {'million': 1e6, 'milioni': 1e6, 'millionen': 1e6, 'mio': 1e6, 'm': 1e6, 'k': 1e3, 'thousand': 1e3, 'mila': 1e3, 'tausend': 1e3}


def numbers_in(text):
    out = []
    for m in NUM.finditer(text):
        raw = re.sub(r"[’'\u202f ]", '', m.group(1))
        if ',' in raw and '.' in raw:
            dec = raw.rfind(',') if raw.rfind(',') > raw.rfind('.') else raw.rfind('.')
            raw = re.sub(r'[.,]', '', raw[:dec]) + '.' + raw[dec + 1:]
        elif ',' in raw or '.' in raw:
            sep = ',' if ',' in raw else '.'
            parts = raw.split(sep)
            if all(len(p) == 3 for p in parts[1:]) and len(parts) > 1 and not m.group(2):
                raw = ''.join(parts)
            else:
                raw = ''.join(parts[:-1]) + '.' + parts[-1]
        try:
            v = float(raw)
        except ValueError:
            continue
        if m.group(2):
            v *= MULT[m.group(2).lower()]
        out.append(v)
    return out


def has_number(text, target):
    for v in numbers_in(text):
        if target >= 1000 and abs(v - target) / target <= 0.006:
            return True
        if target < 1000 and abs(v - target) <= 0.5:
            return True
    return False


def turn_actions(trace_files):
    names = []
    for f in trace_files:
        try:
            d = json.load(open(f))
        except ValueError:
            continue
        for s in d.get('plan', []):
            if s.get('type') == 'FunctionStep':
                names.append(s['function'].get('name'))
    return names


def run_case(org, case, facts):
    bundle = case['agent']
    sid, start = None, {}
    for attempt in range(4):
        with START_LOCK:
            start = sh(['sf', 'agent', 'preview', 'start', '--authoring-bundle', bundle, '--use-live-actions', '-o', org, '--json'])
        sid = (start.get('result') or {}).get('sessionId')
        if sid:
            break
        time.sleep(3 + 3 * attempt)
    if not sid:
        return {'id': case['id'], 'pass': False, 'errors': ['preview start failed: ' + json.dumps(start)[:300]], 'turns': []}
    tdir = os.path.join(ROOT, '.sfdx', 'agents', bundle, 'sessions', sid, 'traces')
    seen, turns = set(), []
    for utt in case['turns']:
        r = sh(['sf', 'agent', 'preview', 'send', '--session-id', sid, '--authoring-bundle', bundle, '--utterance', utt, '-o', org, '--json'])
        msgs = (r.get('result') or {}).get('messages') or []
        reply = '\n'.join(m.get('message', '') for m in msgs)
        time.sleep(1)
        files = sorted(set(glob.glob(os.path.join(tdir, '*.json'))) - seen, key=os.path.getmtime)
        seen.update(files)
        turns.append({'user': utt, 'agent': reply, 'actions': turn_actions(files)})
    with START_LOCK:
        sh(['sf', 'agent', 'preview', 'end', '--session-id', sid, '--authoring-bundle', bundle, '-o', org, '--json'])
    errors = []
    for c in case['checks']:
        t = turns[c['turn']] if c['turn'] < len(turns) else None
        if t is None:
            errors.append(f"turn {c['turn']} missing")
            continue
        txt, acts, where = t['agent'], t['actions'], f"turn {c['turn']}"
        if not txt.strip():
            errors.append(f'{where}: empty reply')
        for p in c.get('contains', []):
            if not re.search(p, txt, re.I):
                errors.append(f'{where}: missing /{p}/')
        if c.get('contains_any') and not any(re.search(p, txt, re.I) for p in c['contains_any']):
            errors.append(f"{where}: none of {c['contains_any']}")
        for p in c.get('not_contains', []):
            if re.search(p, txt, re.I):
                errors.append(f'{where}: must not contain /{p}/')
        for k in c.get('number', []):
            if not has_number(txt, facts[k]):
                errors.append(f'{where}: figure {k}={facts[k]:,.2f} not found')
        for a in c.get('called', []):
            if a not in acts:
                errors.append(f'{where}: action {a} not called (ran: {acts})')
        for a in c.get('not_called', []):
            if a in acts:
                errors.append(f'{where}: action {a} must not run')
    return {'id': case['id'], 'session': sid, 'pass': not errors, 'errors': errors, 'turns': turns}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--org', required=True)
    ap.add_argument('--cases', required=True, help='YAML file with facts and cases')
    ap.add_argument('--only')
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--repeat', type=int, help='run every selected case this many times (overrides repeat in cases.yaml)')
    a = ap.parse_args()
    spec = yaml.safe_load(open(a.cases))
    facts = {k: fact_value(a.org, v) for k, v in spec['facts'].items()}
    print('facts:', ', '.join(f'{k}={v:,.2f}' for k, v in facts.items()))
    cases = [c for c in spec['cases'] if not a.only or c['id'] in a.only.split(',')]
    jobs = [(c, i) for c in cases for i in range(a.repeat or c.get('repeat', 1))]
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(run_case, a.org, c, facts): (c, i) for c, i in jobs}
        for f in concurrent.futures.as_completed(futs):
            c, i = futs[f]
            r = f.result()
            r['run'] = i + 1
            r['protects'] = c.get('protects', [])
            results.append(r)
            print(('PASS ' if r['pass'] else 'FAIL ') + f"{r['id']} (run {i + 1})" + ('' if r['pass'] else ': ' + '; '.join(r['errors'])))
    results.sort(key=lambda r: (r['id'], r['run']))
    outdir = os.path.join(os.path.dirname(os.path.abspath(a.cases)), 'out')
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, datetime.datetime.now().strftime('%Y%m%d_%H%M') + '.json')
    json.dump({'org': a.org, 'facts': facts, 'results': results}, open(path, 'w'), indent=1, ensure_ascii=False)
    passed = sum(r['pass'] for r in results)
    print(f'{passed}/{len(results)} passed; report {path}')
    sys.exit(0 if passed == len(results) else 1)


if __name__ == '__main__':
    main()
