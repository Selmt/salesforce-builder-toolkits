#!/usr/bin/env python3
"""Cursor usage report: cost per project, per client and per month, plus the cost drivers.

Usage:
  python3 usage_report.py --csv ~/Downloads/team-usage-events-*.csv --config usage_config.json --out /tmp/usage
  python3 usage_report.py --csv export.csv --config usage_config.json --from 2026-10-01 --to 2026-11-30

The Cursor usage export (dashboard > Usage > Export CSV) has one row per charged request with
model, token counts and cost, but no project. Each row is assigned to the Cursor project whose
agent session was active at that moment, read from the local agent transcripts: a session counts
as active from each user turn until the next one, capped at --cap minutes. Rows that fall into
several projects' windows are split equally; rows that fall into none are "unattributed".

Outputs (in --out): by_project.csv, by_client.csv, by_month.csv, by_client_month.csv, drivers.md. drivers.md is also
printed.
"""
import argparse
import collections
import csv
import glob
import json
import os
import re
import sys
from bisect import bisect_left, bisect_right
from datetime import datetime, timedelta, timezone

TS = re.compile(r'<timestamp>([^<]+)</timestamp>')
TOKEN_COLS = ('Input (w/ Cache Write)', 'Input (w/o Cache Write)', 'Cache Read', 'Output Tokens')


def num(row, col):
    try:
        return float(row[col])
    except (KeyError, TypeError, ValueError):
        return 0.0  # "Free", blank


def parse_turn(s):
    m = re.search(r'UTC([+-]\d+)', s)
    off = int(m.group(1)) if m else 0
    bare = re.sub(r'\s*\(UTC[^)]*\)', '', s).strip()
    for fmt in ('%A, %B %d, %Y, %I:%M %p', '%A, %b %d, %Y, %I:%M %p'):
        try:
            return (datetime.strptime(bare, fmt) - timedelta(hours=off)).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return None


def load_sessions(cfg, cap):
    root = os.path.expanduser(cfg.get('transcripts_root', '~/.cursor/projects'))
    prefix = cfg.get('project_prefix', '')
    exclude = set(cfg.get('exclude_projects', ['empty-window']))
    spans = []
    for d in glob.glob(os.path.join(root, '*')):
        key = os.path.basename(d)
        key = key[len(prefix):] if prefix and key.startswith(prefix) else key
        if key in exclude:
            continue
        for jf in glob.glob(os.path.join(d, 'agent-transcripts', '**', '*.jsonl'), recursive=True):
            turns = set()
            with open(jf, errors='ignore') as fh:
                for line in fh:
                    for m in TS.findall(line):
                        t = parse_turn(m)
                        if t:
                            turns.add(t)
            turns = sorted(turns)
            for i, a in enumerate(turns):
                end = turns[i + 1] if i + 1 < len(turns) else a + cap
                spans.append((a, min(end, a + cap), key))
    spans.sort()
    return spans


def projects_at(spans, starts, t, max_len):
    hi = bisect_right(starts, t)
    lo = bisect_left(starts, t - max_len)
    return {p for a, b, p in spans[lo:hi] if a <= t <= b}


def client_of(project, rules):
    for pattern, client in rules:
        if re.search(pattern, project, re.I):
            return client
    return 'Other'


def fit_prices(rows):
    """Least-squares $/token per token type for one model. Returns None if numpy is missing."""
    try:
        import numpy as np
    except ImportError:
        return None
    X = np.array([[num(r, c) for c in TOKEN_COLS] for r in rows])
    y = np.array([num(r, 'Cost') for r in rows])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    return [max(c, 0.0) for c in coef]


def pct(values, p):
    if not values:
        return 0.0
    v = sorted(values)
    return v[min(len(v) - 1, int(p / 100 * len(v)))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', nargs='+', required=True)
    ap.add_argument('--config', required=True)
    ap.add_argument('--out', default='/tmp/ai-usage')
    ap.add_argument('--from', dest='date_from')
    ap.add_argument('--to', dest='date_to')
    ap.add_argument('--cap', type=int, default=30, help='minutes a session stays active after a user turn')
    args = ap.parse_args()

    cfg = json.load(open(os.path.expanduser(args.config)))
    rules = cfg.get('clients', [])
    returns = cfg.get('returns', {})

    rows, seen = [], set()
    for path in args.csv:
        for r in csv.DictReader(open(os.path.expanduser(path))):
            key = (r['Date'], r['Model'], r['Total Tokens'], r['Cost'])
            if key in seen:
                continue
            seen.add(key)
            day = r['Date'][:10]
            if args.date_from and day < args.date_from or args.date_to and day > args.date_to:
                continue
            rows.append(r)
    if not rows:
        sys.exit('no usage rows in range')

    cap = timedelta(minutes=args.cap)
    spans = load_sessions(cfg, cap)
    starts = [s[0] for s in spans]

    proj = collections.defaultdict(lambda: {'events': 0.0, 'tokens': 0.0, 'cost': 0.0, 'months': set()})
    month = collections.defaultdict(lambda: collections.defaultdict(float))
    cm = collections.defaultdict(lambda: {'events': 0.0, 'tokens': 0.0, 'cost': 0.0})
    for r in rows:
        t = datetime.strptime(r['Date'], '%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=timezone.utc)
        hit = projects_at(spans, starts, t, cap) or {'(unattributed)'}
        cost, tok, mon = num(r, 'Cost'), num(r, 'Total Tokens'), r['Date'][:7]
        for p in hit:
            x = proj[p]
            x['events'] += 1 / len(hit)
            x['tokens'] += tok / len(hit)
            x['cost'] += cost / len(hit)
            x['months'].add(mon)
            cl = client_of(p, rules) if p != '(unattributed)' else '(unattributed)'
            month[cl][mon] += cost / len(hit)
            y = cm[(cl, mon)]
            y['events'] += 1 / len(hit)
            y['tokens'] += tok / len(hit)
            y['cost'] += cost / len(hit)

    total = sum(num(r, 'Cost') for r in rows)
    os.makedirs(args.out, exist_ok=True)

    with open(os.path.join(args.out, 'by_project.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['project', 'client', 'events', 'tokens_millions', 'cost_usd', 'share_pct', 'first_month', 'last_month'])
        for p, x in sorted(proj.items(), key=lambda kv: -kv[1]['cost']):
            m = sorted(x['months'])
            w.writerow([p, '' if p == '(unattributed)' else client_of(p, rules), round(x['events']),
                        round(x['tokens'] / 1e6), round(x['cost']), round(100 * x['cost'] / total, 1), m[0], m[-1]])

    clients = collections.defaultdict(lambda: {'events': 0.0, 'tokens': 0.0, 'cost': 0.0})
    for p, x in proj.items():
        c = clients['(unattributed)' if p == '(unattributed)' else client_of(p, rules)]
        for k in ('events', 'tokens', 'cost'):
            c[k] += x[k]
    with open(os.path.join(args.out, 'by_client.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['client', 'events', 'tokens_billions', 'cost_usd', 'share_pct', 'closed_won_usd', 'open_pipeline_usd'])
        for c, x in sorted(clients.items(), key=lambda kv: -kv[1]['cost']):
            ret = returns.get(c, {})
            w.writerow([c, round(x['events']), round(x['tokens'] / 1e9, 2), round(x['cost']),
                        round(100 * x['cost'] / total, 1), ret.get('closed_won_usd', ''), ret.get('open_pipeline_usd', '')])

    months = sorted({r['Date'][:7] for r in rows})
    with open(os.path.join(args.out, 'by_month.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['client', *months, 'total'])
        for c in sorted(month, key=lambda c: -sum(month[c].values())):
            w.writerow([c, *[round(month[c].get(m, 0)) for m in months], round(sum(month[c].values()))])

    with open(os.path.join(args.out, 'by_client_month.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['client', 'month', 'events', 'tokens_millions', 'cost_usd'])
        for (c, m), y in sorted(cm.items()):
            w.writerow([c, m, round(y['events']), round(y['tokens'] / 1e6), round(y['cost'])])

    # --- drivers ---
    days = sorted(r['Date'][:10] for r in rows)
    lines = [f"# Cursor usage drivers ({days[0]} to {days[-1]})", '',
             f"Total cost ${total:,.0f}, {len(rows):,} requests, "
             f"{100 * proj['(unattributed)']['cost'] / total if '(unattributed)' in proj else 0:.1f}% unattributed.", '']

    by_model = collections.defaultdict(list)
    for r in rows:
        by_model[r['Model']].append(r)
    split = [0.0] * 4
    lines += ['## Cost by model', '', '| Model | Requests | Cost | Share |', '|---|---|---|---|']
    for m, rs in sorted(by_model.items(), key=lambda kv: -sum(num(r, 'Cost') for r in kv[1])):
        c = sum(num(r, 'Cost') for r in rs)
        if c < total * 0.005:
            continue
        lines.append(f'| {m} | {len(rs):,} | ${c:,.0f} | {100 * c / total:.1f}% |')
        paid = [r for r in rs if num(r, 'Cost') > 0]
        if len(paid) >= 200:
            coef = fit_prices(paid)
            if coef:
                for i, col in enumerate(TOKEN_COLS):
                    split[i] += coef[i] * sum(num(r, col) for r in paid)
    if sum(split):
        lines += ['', '## What the money pays for (fitted per model)', '',
                  '| Token type | Share of cost |', '|---|---|']
        for col, v in zip(('Cache write', 'Fresh input', 'Cache read', 'Output'), split):
            lines.append(f'| {col} | {100 * v / sum(split):.0f}% |')

    lines += ['', '## Context per request by month', '',
              '| Month | Requests | Floor (p5) | Median | p90 | Cost / request | Cold-cache share of cost |',
              '|---|---|---|---|---|---|---|']
    for m in months:
        rs = [r for r in rows if r['Date'].startswith(m)]
        ctx = [num(r, TOKEN_COLS[0]) + num(r, TOKEN_COLS[1]) + num(r, TOKEN_COLS[2]) for r in rs]
        cost = sum(num(r, 'Cost') for r in rs)
        cold = sum(num(r, 'Cost') for r in rs
                   if num(r, TOKEN_COLS[0]) > num(r, TOKEN_COLS[2]) and num(r, TOKEN_COLS[0]) > 50_000)
        lines.append(f'| {m} | {len(rs):,} | {pct(ctx, 5) / 1e3:,.0f}k | {pct(ctx, 50) / 1e3:,.0f}k | '
                     f'{pct(ctx, 90) / 1e3:,.0f}k | ${cost / len(rs):.2f} | {100 * cold / cost if cost else 0:.0f}% |')

    costs = sorted((num(r, 'Cost') for r in rows), reverse=True)
    top = sum(costs[:max(1, len(costs) // 20)])
    lines += ['', f'Top 5% of requests = {100 * top / total:.0f}% of cost; most expensive request ${costs[0]:.2f}.']
    big = sum(num(r, 'Cost') for r in rows if num(r, 'Cache Read') > 2_000_000)
    lines.append(f'Requests that re-read more than 2M cached tokens = {100 * big / total:.0f}% of cost.')

    lines += ['', '## Top clients', '', '| Client | Cost | Share | Closed-won | Open pipeline |', '|---|---|---|---|---|']
    for c, x in sorted(clients.items(), key=lambda kv: -kv[1]['cost'])[:15]:
        ret = returns.get(c, {})
        fmt = lambda v: f'${v / 1e6:.2f}M' if isinstance(v, (int, float)) else '-'
        lines.append(f"| {c} | ${x['cost']:,.0f} | {100 * x['cost'] / total:.1f}% | "
                     f"{fmt(ret.get('closed_won_usd'))} | {fmt(ret.get('open_pipeline_usd'))} |")

    report = '\n'.join(lines) + '\n'
    open(os.path.join(args.out, 'drivers.md'), 'w').write(report)
    print(report)
    print(f'CSV files written to {args.out}')


if __name__ == '__main__':
    main()
