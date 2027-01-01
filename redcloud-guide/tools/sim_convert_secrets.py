import numpy as np, os, json
from collections import deque

OUT = os.path.dirname(os.path.abspath(__file__))
z = np.load(os.path.join(OUT, 'tiles_arrays.npz'))
types = z['types'].copy(); walls = z['walls'].copy(); active = z['active'].astype(bool).copy()
H, W = types.shape  # shape is (width, height)
H = types.shape[1]; W = types.shape[0]

SLIME, PINK, CONF, CONFB, AMBER = 193, 371, 328, 329, 566
SOUL_L, SOUL_R, WALL1, WALL2, PROUD, BRAVE = 700, 701, 702, 703, 704, 705  # symbolic ids

def kill(x, y):
    active[x, y] = False; types[x, y] = 0

log = []
# ---- PlaceModdedTiles simulation ----
cand = np.flatnonzero((active & np.isin(types, [SLIME, PINK, CONF, CONFB])).ravel(order='C'))
# flat index = x*H + y (C order of shape (W,H))
aborted = None
for fi in cand:
    x = int(fi // H); y = int(fi % H)
    if x >= W - 2 or y >= H - 2 or x < 1 or y < 1: continue
    if not active[x, y]: continue
    tt = int(types[x, y])
    if tt == PINK and active[x-1, y] and types[x-1, y] == SLIME:
        for q in (-1, 0):
            for w in (-1, 0):
                kill(x+q, y+w)
        for dx in (0, 1):
            for dy in (0, 1):
                active[x-1+dx, y-1+dy] = True; types[x-1+dx, y-1+dy] = SOUL_L
        log.append(('SoulSkullL', x-1, y-1))
    elif tt == SLIME and active[x-1, y] and types[x-1, y] == PINK:
        for q in (-1, 0):
            for w in (-1, 0):
                kill(x+q, y+w)
        for dx in (0, 1):
            for dy in (0, 1):
                active[x-1+dx, y-1+dy] = True; types[x-1+dx, y-1+dy] = SOUL_R
        log.append(('SoulSkullR', x-1, y-1))
    elif tt == CONF:
        for q in (-1, 0, 1):
            for w in (-1, 0, 1):
                kill(x+q, y+w)
        ok = True
        for i in range(x-1, x+2):
            for j in range(y-1, y+2):
                if active[i, j] or walls[i, j] == 0:
                    ok = False
        if not ok:
            aborted = ('WALL1', x-1, y-1)
            break
        for i in range(x-1, x+2):
            for j in range(y-1, y+2):
                active[i, j] = True; types[i, j] = WALL1
        log.append(('Wall1', x-1, y-1))
    elif tt == CONFB:
        for q in (-1, 0, 1):
            for w in (-1, 0, 1):
                kill(x+q, y+w)
        ok = True
        for i in range(x-1, x+2):
            for j in range(y-1, y+2):
                if active[i, j] or walls[i, j] == 0:
                    ok = False
        if not ok:
            aborted = ('WALL2', x-1, y-1)
            break
        for i in range(x-1, x+2):
            for j in range(y-1, y+2):
                active[i, j] = True; types[i, j] = WALL2
        log.append(('Wall2', x-1, y-1))

print('PlaceModdedTiles aborted at:', aborted)
for kind in ('SoulSkullL', 'SoulSkullR', 'Wall1', 'Wall2'):
    pts = [(x, y) for k, x, y in log if k == kind]
    print(kind, len(pts), pts)

# ---- ConvertSoulRewardSkullMarkers ----
reward = []
for x in range(1, W-1):
    for y in range(1, H-1):
        tl = int(types[x, y]) if active[x, y] else 0
        if tl not in (SLIME, PINK): continue
        if not (active[x+1, y] and active[x, y+1] and active[x+1, y+1]): continue
        tr = int(types[x+1, y]); bl = int(types[x, y+1]); br = int(types[x+1, y+1])
        other = PINK if tl == SLIME else SLIME
        if tr == tl and bl == other and br == other:
            reward.append(('ProudKnight' if tl == SLIME else 'BraveWarrior', x, y))
            for dx in (0, 1):
                for dy in (0, 1):
                    types[x+dx, y+dy] = PROUD if tl == SLIME else BRAVE
print('reward skulls:', reward)
# waspgun removal target
legacy = (5832, 1531); ymap = legacy[1] + (200 if legacy[1] < 1791 else 400)
print('WaspGun target', (legacy[0], ymap), 'tile there now:', int(types[legacy[0], ymap]) if active[legacy[0], ymap] else 'inactive', 'active', bool(active[legacy[0], ymap]))

# ---- Amber clusters (8-neighbour) ----
mask = active & (types == AMBER)
ys, xs = np.nonzero(mask)
pts = set(zip(xs.tolist(), ys.tolist()))
seen = set(); clusters = []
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
    clusters.append(comp)
clusters.sort(key=len, reverse=True)
print('amber clusters:', len(clusters), 'total tiles', sum(len(c) for c in clusters))
for c in clusters:
    xs_ = [p[0] for p in c]; ys_ = [p[1] for p in c]
    print('  n=%3d bbox=%d,%d-%d,%d center=%d,%d' % (len(c), min(xs_), min(ys_), max(xs_), max(ys_), round(sum(xs_)/len(c)), round(sum(ys_)/len(c))))
