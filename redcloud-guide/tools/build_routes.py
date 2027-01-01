# -*- coding: utf-8 -*-
"""Turn tools/circuits_raw.npz into data/routes.js: teleporters + wire-linked pairs.

A teleporter is tile 235, 3 tiles wide x 1 tall. Two teleporters form a pair when they touch
the same connected wire network (8-neighbour wire connectivity, teleporter box + 1-tile ring).
"""
import os, json, collections
import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(TOOLS), 'data')
CIRCUITS_NPZ = os.environ.get('GUIDE_CIRCUITS_NPZ', os.path.join(TOOLS, 'circuits_raw.npz'))
ROUTES_OUT = os.environ.get('GUIDE_ROUTES_OUT', os.path.join(DATA, 'routes.js'))
z = np.load(CIRCUITS_NPZ)
wire = z['wire']; tele = z['tele']
W, H = wire.shape
on = tele.astype(bool)

# ---- teleporter machines (contiguous runs of 3 cells along x)
teles = []
for y in range(H):
    row = on[:, y]
    if not row.any():
        continue
    idx = np.nonzero(row)[0]
    runs = []
    s = p = idx[0]
    for v in idx[1:]:
        if v == p + 1:
            p = v
        else:
            runs.append((s, p)); s = p = v
    runs.append((s, p))
    for a, b in runs:
        length = b - a + 1
        assert length % 3 == 0, (a, b, y, length)
        for k in range(0, length, 3):
            x0 = int(a + k)
            teles.append({'i': len(teles), 'x0': x0, 'x1': x0 + 2, 'y': int(y),
                          'cx': x0 + 1.5, 'cy': y + 0.5})

# ---- wire components per colour
BITS = [(1, 'red'), (2, 'blue'), (4, 'green'), (8, 'yellow')]
comp_maps = {}
for bit, nm in BITS:
    mask = (wire & bit) != 0
    coords = np.argwhere(mask)
    cells = set((int(a) * H + int(b)) for a, b in coords)
    comp = {}
    cid = 0
    for start in list(cells):
        if start in comp:
            continue
        cid += 1
        q = collections.deque([start])
        comp[start] = cid
        while q:
            cur = q.popleft()
            cx, cy = divmod(cur, H)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = cx + dx, cy + dy
                    if nx < 0 or nx >= W or ny < 0 or ny >= H:
                        continue
                    ni = nx * H + ny
                    if ni in cells and ni not in comp:
                        comp[ni] = cid
                        q.append(ni)
    comp_maps[bit] = (comp, cid)

# ---- which components touch each teleporter (teleporter cells + 1-tile ring)
tele_nets = [[] for _ in teles]
for t in teles:
    for bit, nm in BITS:
        comp, _ = comp_maps[bit]
        hit = set()
        for x in range(t['x0'] - 1, t['x1'] + 2):
            for y in range(t['y'] - 1, t['y'] + 2):
                if 0 <= x < W and 0 <= y < H:
                    c = comp.get(x * H + y)
                    if c:
                        hit.add(c)
        for c in sorted(hit):
            tele_nets[t['i']].append((nm, c))

by_net = collections.defaultdict(list)
for t in teles:
    for nm, c in tele_nets[t['i']]:
        by_net[(nm, c)].append(t['i'])
pairs = []
singles = []
for (nm, c), ids in sorted(by_net.items()):
    ids = sorted(set(ids))
    if len(ids) == 2:
        pairs.append({'a': ids[0], 'b': ids[1], 'w': nm})
    elif len(ids) == 1:
        singles.append({'t': ids[0], 'w': nm})
    else:
        raise SystemExit('unexpected wire network with %d teleporters: %s %s' % (len(ids), nm, ids))
pairs.sort(key=lambda p: (min(p['a'], p['b']), max(p['a'], p['b']), p['w']))

# shared teleporters (one teleporter wired into two pairs, e.g. via two colours)
share = collections.Counter()
for p in pairs:
    share[p['a']] += 1; share[p['b']] += 1
shared = [{'t': k, 'pairs': v} for k, v in sorted(share.items()) if v > 1]

out = {
    'tele': [[round(t['cx'], 1), round(t['cy'], 1)] for t in teles],
    'pairs': pairs,
    'singles': singles,
    'stats': {'teleporters': len(teles), 'pairs': len(pairs), 'singles': len(singles),
              'shared': shared},
    'wireMeta': {
        'red': {'zh': '红电线', 'color': [255, 86, 86]},
        'blue': {'zh': '蓝电线', 'color': [86, 156, 255]},
        'green': {'zh': '绿电线', 'color': [86, 230, 120]},
        'yellow': {'zh': '黄电线', 'color': [255, 216, 80]},
    },
}
os.makedirs(os.path.dirname(ROUTES_OUT), exist_ok=True)
if ROUTES_OUT.lower().endswith('.json'):
    with open(ROUTES_OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print('teleporters=%d pairs=%d singles=%d shared=%s' % (len(teles), len(pairs), len(singles), shared))
    print('routes.json bytes', os.path.getsize(ROUTES_OUT))
else:
    s = 'window.GUIDE_ROUTES=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';'
    with open(ROUTES_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    print('teleporters=%d pairs=%d singles=%d shared=%s' % (len(teles), len(pairs), len(singles), shared))
    print('routes.js bytes', len(s.encode('utf-8')))
