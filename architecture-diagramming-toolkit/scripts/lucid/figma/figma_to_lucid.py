"""Figma frame dump -> Lucid page script(s).

Usage: python3 -I figma_to_lucid.py FRAME.json "PAGE TITLE" OUT_PREFIX [CHUNK]

FRAME.json is the compact dump written by extract.js (run through the Figma MCP `use_figma`,
read-only): {name, w, h, n: [[type, x, y, w, h, props], ...]} with type TE/FR/RE/IN/VE.
Writes OUT_PREFIX_0.js (creates the page) and, for frames above CHUNK blocks,
OUT_PREFIX_1.js ... whose `__PID__` must be replaced with the page id returned by part 0.
Run each with `lucid_run_script`, one call at a time. Geometry is 1:1, fonts are px x 0.45.
"""
import json, os, sys

FS = 0.45
HERE = os.path.dirname(os.path.abspath(__file__))
KC = {'rectangle': 'r', 'text': 't', 'circle': 'c'}


def hx(c): return '#' + c.upper()
def clean(t): return t.replace('​', '')
def rnd(v): return int(round(v)) if abs(v - round(v)) < 0.05 else round(v, 1)


def blocks_and_lines(d):
    W, H = d['w'], d['h']
    B, lines = [], []
    for t, x, y, w, h, p in d['n']:
        if t in ('FR', 'RE'):
            if x <= 0 and y <= 0 and w >= W and h >= H: continue      # frame background
            if not p.get('f') and not p.get('s'): continue
            r = p.get('r', 0)
            k = 'circle' if r >= min(w, h) / 2 - 1 and abs(w - h) <= 2 else 'rectangle'
            b = {'k': k, 'g': [x, y, w, h], 'f': hx(p['f']) if p.get('f') else '#FFFFFF00'}
            b['s'] = ([hx(p['s']), p.get('sw', 1), 'dashed' if p.get('d') else 'solid']
                      if p.get('s') else ['#FFFFFF00', 0, 'solid'])
            B.append(b)
        elif t == 'IN':      # SLDS icon instance -> coloured square with the icon's initial
            ch = (p.get('nm', '?').split('/')[-1].strip()[:1] or '?').upper()
            B.append({'k': 'rectangle', 'g': [x, y, w, h], 'f': hx(p.get('f', '939393')),
                      's': ['#FFFFFF00', 0, 'solid'],
                      'x': {'t': ch, 'b': {'c': '#FFFFFF', 'fs': round(w * 0.5 * FS, 2), 'b': 1}, 'sp': []}})
        elif t == 'TE':
            txt = clean(p['c'])
            if not txt.strip(): continue
            al = 'center' if p.get('al') == 'C' else ('right' if p.get('al') == 'R' else 'left')
            # Lucid renders text a little wider than Figma: give single lines room so they don't wrap.
            oneline = '\n' not in txt and h < p['fs'] * 1.9
            pad = (10 + w * 0.14) if oneline else (4 + w * 0.04)
            gx = x - pad / 2 if al == 'center' else (x - pad if al == 'right' else x)
            bs = {'c': hx(p['col']), 'fs': round(p['fs'] * FS, 2), 'al': al}
            if p.get('b'): bs['b'] = 1
            if p.get('i'): bs['i'] = 1
            sp, seg = [], p.get('seg') or []
            if len(seg) == 1 and seg[0][3]: bs['u'] = 1
            elif len(seg) > 1:
                seen = {}
                for s in seg:      # [text, size, bold, underline, colour]
                    st = clean(s[0]).strip()
                    if not st: continue
                    seen[st] = seen.get(st, 0) + 1
                    if s[3] or s[4] != p['col'] or s[2] != p.get('b', 0):
                        sty = {'c': hx(s[4])}
                        if s[3]: sty['u'] = 1
                        if s[2]: sty['b'] = 1
                        sp.append([st, seen[st], sty])
            B.append({'k': 'text', 'g': [round(gx, 1), y, round(w + pad, 1), h], 'x': {'t': txt, 'b': bs, 'sp': sp}})
        elif t == 'VE':
            v = p.get('v') or []
            if p.get('s') and len(v) >= 2:
                lines.append([hx(p['s']), p.get('sw', 1), 'dashed' if p.get('d') else 'solid', v])
            elif p.get('f') and len(v) == 3 and lines:     # filled triangle = arrowhead of the previous line
                tip, last = v[0], lines[-1]
                if abs(last[3][-1][0] - tip[0]) < 2 and abs(last[3][-1][1] - tip[1]) < 2: last.append('end')
                elif abs(last[3][0][0] - tip[0]) < 2 and abs(last[3][0][1] - tip[1]) < 2: last.append('start')
    # caption pills: a small rectangle followed by its text; widen both, keep them centred
    for i in range(len(B) - 1):
        a, t = B[i], B[i + 1]
        if a['k'] == 'rectangle' and t['k'] == 'text' and a['g'][3] <= 34 and 'x' not in a:
            rx, ry, rw, rh = a['g']; tx, ty, tw, th = t['g']
            if rx <= tx < rx + rw and ry <= ty < ry + rh:
                nw = round((tw - 10) / 1.14 * 1.12 + 2 * (tx - rx)); dd = max(0, nw - rw) / 2
                a['g'] = [round(rx - dd, 1), ry, rw + 2 * dd, rh]; t['g'] = [round(tx - dd, 1), ty, tw, th]
    L = []
    for ln in lines:      # polylines become one straight segment per leg
        col, sw, ds, v = ln[:4]; arr = ln[4] if len(ln) > 4 else ''
        n = len(v) - 1
        for i in range(n):
            e1 = 'Arrow' if (arr == 'start' and i == 0) else 'None'
            e2 = 'Arrow' if (arr == 'end' and i == n - 1) else 'None'
            L.append({'st': [col, sw, ds, e1, e2], 'a': v[i], 'z': v[i + 1]})
    return B, L


def compact(title, B, L, part):
    S, K, K2, rows, lrows = [], [], [], [], []
    def ix(tab, v):
        if v not in tab: tab.append(v)
        return tab.index(v)
    for b in B:
        row = [KC[b['k']]] + [rnd(v) for v in b['g']] + [b.get('f', 0), ix(K, b['s']) if 's' in b else -1]
        if 'x' in b:
            row += [b['x']['t'], ix(S, b['x']['b'])] + ([b['x']['sp']] if b['x']['sp'] else [])
        rows.append(row)
    for l in L: lrows.append([ix(K2, l['st'])] + [rnd(v) for v in l['a'] + l['z']])
    Z = {'t': title, 'p': '__PID__' if part else None, 'S': S, 'K': K, 'K2': K2, 'B': rows, 'L': lrows}
    return 'const Z=' + json.dumps(Z, ensure_ascii=False, separators=(',', ':')) + ';\n' + \
        open(os.path.join(HERE, 'builder.js')).read()


def main(src, title, prefix, chunk=200):
    B, L = blocks_and_lines(json.load(open(src)))
    parts = [B[i:i + chunk] for i in range(0, len(B), chunk)] or [[]]
    for j, part in enumerate(parts):
        fn = '%s_%d.js' % (prefix, j)
        open(fn, 'w').write(compact(title, part, L if j == len(parts) - 1 else [], j))
        print(fn, len(part), 'blocks', len(L) if j == len(parts) - 1 else 0, 'lines')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 200)
