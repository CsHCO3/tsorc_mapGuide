# -*- coding: utf-8 -*-
import numpy as np, json, os, re
from collections import deque

OUT = os.path.dirname(os.path.abspath(__file__))
GUIDE = os.path.dirname(OUT)
WS = os.environ.get('REDCLOUD_WS') or os.path.dirname(GUIDE)
REPO = os.environ.get('REDCLOUD_REPO') or os.path.join(WS, 'external', 'tsorcRevamp-1.4.4-tracked')
REF = os.path.join(OUT, 'ref')

TILES_NPZ = os.environ.get('GUIDE_TILES_NPZ', os.path.join(OUT, 'tiles_arrays.npz'))
SECRETS_OUT = os.environ.get('GUIDE_SECRETS_OUT', os.path.join(OUT, 'secrets_raw.json'))
zz = np.load(TILES_NPZ)
types = zz['types'].copy(); walls = zz['walls'].copy(); active = zz['active'].astype(bool).copy()
W, H = types.shape

SLIME, PINK, CONF, CONFB, AMBER, STUCCO = 193, 371, 328, 329, 566, 119  # 119 unused placeholder
SLIME, PINK, CONF, CONFB, AMBER = 193, 371, 328, 329, 566
SOUL_L, SOUL_R, WALL1, WALL2 = 700, 701, 702, 703

def kill(x, y):
    active[x, y] = False; types[x, y] = 0

soul_skulls = []; hanging = []; decor = []
cand = np.flatnonzero((active & np.isin(types, [SLIME, PINK, CONF, CONFB])).ravel(order='C'))
aborted = None
for fi in cand:
    x = int(fi // H); y = int(fi % H)
    if x >= W - 2 or y >= H - 2 or x < 1 or y < 1: continue
    if not active[x, y]: continue
    tt = int(types[x, y])
    if tt == PINK and active[x-1, y] and types[x-1, y] == SLIME:
        for q in (-1, 0):
            for w in (-1, 0): kill(x+q, y+w)
        for dx in (0, 1):
            for dy in (0, 1):
                active[x-1+dx, y-1+dy] = True; types[x-1+dx, y-1+dy] = SOUL_L
        soul_skulls.append({'x': x-1, 'y': y-1, 'kind': 'L'})
    elif tt == SLIME and active[x-1, y] and types[x-1, y] == PINK:
        for q in (-1, 0):
            for w in (-1, 0): kill(x+q, y+w)
        for dx in (0, 1):
            for dy in (0, 1):
                active[x-1+dx, y-1+dy] = True; types[x-1+dx, y-1+dy] = SOUL_R
        soul_skulls.append({'x': x-1, 'y': y-1, 'kind': 'R'})
    elif tt == CONF or tt == CONFB:
        for q in (-1, 0, 1):
            for w in (-1, 0, 1): kill(x+q, y+w)
        ok = all(not active[i, j] and walls[i, j] != 0 for i in range(x-1, x+2) for j in range(y-1, y+2))
        if not ok:
            aborted = ('Wall1' if tt == CONF else 'Wall2', x-1, y-1); break
        kind = WALL1 if tt == CONF else WALL2
        for i in range(x-1, x+2):
            for j in range(y-1, y+2):
                active[i, j] = True; types[i, j] = kind
        rec = {'x': x-1, 'y': y-1, 'kind': 'Wall1' if tt == CONF else 'Wall2'}
        (decor if (x-1 >= 7700 and y-1 >= 2300) else hanging).append(rec)

# reward skull markers (2x2 slime combos)
reward_skulls = []
for x in range(1, W-1):
    for y in range(1, H-1):
        tl = int(types[x, y]) if active[x, y] else 0
        if tl not in (SLIME, PINK): continue
        if not (active[x+1, y] and active[x, y+1] and active[x+1, y+1]): continue
        tr = int(types[x+1, y]); bl = int(types[x, y+1]); br = int(types[x+1, y+1])
        other = PINK if tl == SLIME else SLIME
        if tr == tl and bl == other and br == other:
            kind = 'ProudKnight' if tl == SLIME else 'BraveWarrior'
            reward_skulls.append({'x': x, 'y': y, 'kind': kind})
            for dx in (0, 1):
                for dy in (0, 1): types[x+dx, y+dy] = 704 if tl == SLIME else 705

# amber clusters (8-neighbour), NBA: nonzero returns (x_idx, y_idx)
mask = active & (types == AMBER)
ix, iy = np.nonzero(mask)
pts = set(zip(ix.tolist(), iy.tolist()))
seen = set(); amber = []
for p in pts:
    if p in seen: continue
    q = deque([p]); seen.add(p); comp = []
    while q:
        cx, cy = q.popleft(); comp.append((cx, cy))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                n = (cx+dx, cy+dy)
                if n in pts and n not in seen:
                    seen.add(n); q.append(n)
    xs = [c[0] for c in comp]; ys = [c[1] for c in comp]
    amber.append({'x': min(xs), 'y': min(ys), 'w': max(xs)-min(xs)+1, 'h': max(ys)-min(ys)+1, 'n': len(comp),
                  'cx': round(sum(xs)/len(xs), 1), 'cy': round(sum(ys)/len(ys), 1),
                  'decor': bool(min(xs) >= 7700 and min(ys) >= 2300)})
amber.sort(key=lambda a: -a['n'])

# ---- rewards from SoulSkellyGeocache.cs ----
en = json.load(open(os.path.join(REF, 'items_en.json'), encoding='utf-8'))
zh_items = json.load(open(os.path.join(REF, 'items_zh.json'), encoding='utf-8'))
pfx_en = json.load(open(os.path.join(REF, 'prefixes_en.json'), encoding='utf-8'))
pfx_zh = json.load(open(os.path.join(REF, 'prefixes_zh.json'), encoding='utf-8'))
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
by_norm = {}
for iid, name in en.items():
    by_norm[norm(name)] = (iid, name)

zh_mod = {}
for line in open(os.path.join(REPO, 'Localization', 'zh-Hans.hjson'), encoding='utf-8'):
    s = line.strip()
    if not s or s.startswith('//'): continue
    m = re.match(r'^([A-Za-z0-9_]+)\.DisplayName:\s*(.+?)\s*$', s)
    if m and '.' in s.split(':')[0]:
        zh_mod.setdefault(m.group(1), m.group(2).strip('"'))
    m = re.match(r'^([A-Za-z0-9_]+):\s*\{\s*$', s)
    if m:
        cur_block = m.group(1)
        continue
    m = re.match(r'^DisplayName:\s*(.+?)\s*$', s)
    if m and 'cur_block' in dir():
        pass
# second pass: block style (key: { DisplayName: x })
lines = open(os.path.join(REPO, 'Localization', 'zh-Hans.hjson'), encoding='utf-8').read().splitlines()
cur = None; cur_ind = 0
for ln in lines:
    st = ln.strip()
    if not st or st.startswith('//'): continue
    ind = len(ln) - len(ln.lstrip())
    m = re.match(r'^([A-Za-z0-9_]+):\s*\{\s*$', st)
    if m:
        cur = m.group(1); cur_ind = ind; continue
    if cur is not None:
        if st.startswith('}') and ind <= cur_ind:
            cur = None; continue
        m = re.match(r'^DisplayName:\s*(.+?)\s*$', st)
        if m:
            zh_mod.setdefault(cur, m.group(1).strip('"'))
            cur = None

def prefix_info(pref_expr):
    if not pref_expr: return {'pid': 0, 'en': '', 'zh': ''}
    pref_expr = pref_expr.strip()
    m = re.search(r'PrefixID\.([A-Za-z0-9_]+)', pref_expr)
    if not m: return {'pid': 0, 'en': pref_expr, 'zh': ''}
    name = m.group(1)
    for idx, pn in enumerate(pfx_en):
        if pn == name or pn == name + ' (R)' or pn == name + ' (C)':
            return {'pid': idx, 'en': pn, 'zh': pfx_zh.get(str(idx), '')}
    return {'pid': 0, 'en': name, 'zh': ''}

geo = {}
txt = open(os.path.join(REPO, 'Tiles', 'SoulSkellyGeocache.cs'), encoding='utf-8').read()
pat = re.compile(r'new SoulSkellyGeocache\(new Rectangle\((\d+),\s*(\d+),\s*(\d+),\s*(\d+)\),\s*(?:ModContent\.ItemType<([A-Za-z0-9_.]+)>\(\)|ItemID\.([A-Za-z0-9_]+)),\s*(\d+)(?:,\s*([^)]+))?\)\s*\)\s*;')
for ln in txt.splitlines():
    if 'SoulSkellyList.Add' not in ln or ln.strip().startswith('//'): continue
    m = pat.search(ln)
    if not m:
        print('unparsed geocache line:', ln.strip()[:140]); continue
    rx, ry, rw, rh, modcls, van, qty, pref = m.groups()
    ry = int(ry); fy = ry + (200 if ry < 1791 else 400)
    qty = int(qty)
    if modcls:
        cls = modcls.split('.')[-1]
        rew = {'en': cls, 'zh': zh_mod.get(cls, ''), 'vanilla': False}
        iid = None
    else:
        hit = by_norm.get(norm(van))
        iid = hit[0] if hit else None
        rew = {'en': hit[1] if hit else van, 'zh': zh_items.get(str(iid), '') if iid else '', 'vanilla': True}
    pinfo = prefix_info(pref)
    # allow multiple entries at same rect (e.g. same spot gives 2 items)
    geo.setdefault((int(rx), fy), []).append({'item': rew, 'count': qty, 'prefix': pinfo, 'size': [int(rw), int(rh)], 'legacy': [int(rx), ry]})

def attach(rec):
    key = (rec['x'], rec['y'])
    rec['reward'] = geo.get(key, [])
    return rec
for r in soul_skulls + hanging + reward_skulls: attach(r)

matched = set((r['x'], r['y']) for r in soul_skulls + hanging + reward_skulls if r.get('reward'))
unmatched = {k: v for k, v in geo.items() if k not in matched and not (k[0] >= 7700 and k[1] >= 2300)}
print('aborted:', aborted, '| skulls', len(soul_skulls), '| reward skulls', reward_skulls, '| hanging', len(hanging), '| decor', len(decor), '| amber', len(amber))
print('geo entries:', sum(len(v) for v in geo.values()), 'unmatched:', unmatched)
out = {
    'soul_skulls': soul_skulls, 'reward_skulls': reward_skulls, 'hanging': hanging,
    'decor_hanging': [{'x': 7752, 'y': 2344, 'w': 10, 'h': 10, 'count': len(decor)}],
    'amber': amber,
}
json.dump(out, open(SECRETS_OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('saved secrets_raw.json')
for r in soul_skulls:
    print('  skull', r['kind'], r['x'], r['y'], '->', [(x['item']['zh'] or x['item']['en'], x['count'], x['prefix']['zh'] or x['prefix']['en']) for x in r['reward']])
for r in hanging:
    print('  hang ', r['kind'], r['x'], r['y'], '->', [(x['item']['zh'] or x['item']['en'], x['count'], x['prefix']['zh'] or x['prefix']['en']) for x in r['reward']])
