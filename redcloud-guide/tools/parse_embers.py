# -*- coding: utf-8 -*-
"""Locate Ember pickups in the world save.

tsorcRevamp's EmberVessel (Content/Items/Materials/Ember/EmberVessel.cs) converts
2x2 Team Block markers on world load:
  2x2 Yellow Team Block (tile 432) -> Pale Ember   (苍白余火)
  2x2 Pink   Team Block (tile 433) -> Radiant Ember(光辉余火)
  2x2 Blue   Team Block (tile 431) -> Astral Ember (星辉余火)
The save has not been opened since the mod update, so the raw markers are still present.
Writes tools/embers_raw.json.
"""
import json
import numpy as np

TYPES = [(432, 'pale'), (433, 'radiant'), (431, 'astral')]
# bottom-right palette / legend corner (contains colour swatches made of team blocks)
DECOR_X0, DECOR_X1, DECOR_Y0, DECOR_Y1 = 7740, 8060, 2285, 2400

z = np.load(r"tools/tiles_arrays.npz")
types = z["types"]; active = z["active"]

def comps_for(tid):
    xs, ys = np.nonzero((types == tid) & (active == 1))
    cells = set(zip(xs.tolist(), ys.tolist()))
    seen = set(); out = []
    for p in cells:
        if p in seen:
            continue
        stack = [p]; seen.add(p); comp = []
        while stack:
            cx, cy = stack.pop(); comp.append((cx, cy))
            for nx, ny in ((cx+1,cy), (cx-1,cy), (cx,cy+1), (cx,cy-1)):
                if (nx, ny) in cells and (nx, ny) not in seen:
                    seen.add((nx, ny)); stack.append((nx, ny))
        out.append(comp)
    return out

def in_decor(x0, y0):
    return DECOR_X0 <= x0 <= DECOR_X1 and DECOR_Y0 <= y0 <= DECOR_Y1

res = {'pale': [], 'radiant': [], 'astral': [], 'decor': []}
for tid, key in TYPES:
    for c in comps_for(tid):
        xs = [p[0] for p in c]; ys = [p[1] for p in c]
        x0, y0 = min(xs), min(ys)
        w, h = max(xs) - x0 + 1, max(ys) - y0 + 1
        if len(c) == 4 and w == 2 and h == 2:
            if in_decor(x0, y0):
                res['decor'].append({'type': key, 'x': x0 + 1, 'y': y0 + 1, 'w': 2, 'h': 2, 'n': 4})
            else:
                res[key].append({'x': x0 + 1, 'y': y0 + 1, 'tx': x0, 'ty': y0})
        else:
            # e.g. the 10x10 blue swatch in the palette corner
            res['decor'].append({'type': key, 'x': x0 + w // 2, 'y': y0 + h // 2, 'w': w, 'h': h, 'n': len(c)})

for k in ('pale', 'radiant', 'astral'):
    res[k].sort(key=lambda e: (e['y'], e['x']))
print('embers pale=%d radiant=%d astral=%d decor_excluded=%d' % (
    len(res['pale']), len(res['radiant']), len(res['astral']), len(res['decor'])))
for d in res['decor']:
    print('  decor:', d)
json.dump(res, open(r"tools/embers_raw.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print('saved embers_raw.json')
