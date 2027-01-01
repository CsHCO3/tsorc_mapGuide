# -*- coding: utf-8 -*-
"""Parse a world save (.wld) into a versioned raw-data folder.

Usage:
  python -X utf8 tools/build_world_variant.py --version 1.7.11 --wld "<path to .wld>" [--basemap]

Outputs (tools/versions/<version>/):
  chests_raw.json, entities_raw.json, tiles_arrays.npz, tiles_frames.npz,
  embers_raw.json, secrets_raw.json, circuits_raw.npz, routes.json, source.json
The base 1.6.87 version keeps its existing files directly in tools/ for compatibility.
"""
import os, sys, json, struct, time, subprocess, collections
import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import parse_tiles_secrets as pts
import parse_tiles_full as ptf
import parse_circuits as pc

def i32(data, o): return struct.unpack_from('<i', data, o)[0]
def u32(data, o): return struct.unpack_from('<I', data, o)[0]
def i16(data, o): return struct.unpack_from('<h', data, o)[0]

def world_header(path):
    data = open(path, 'rb').read()
    ver = i32(data, 0); rev = u32(data, 12)
    pn = i16(data, 24)
    pos = [i32(data, 26 + 4 * i) for i in range(pn)]
    o = 26 + 4 * pn
    impn = i16(data, o); o += 2
    o += (impn + 7) // 8
    def rs(o):
        n = 0; sh = 0
        while True:
            b = data[o]; o += 1
            n |= (b & 0x7f) << sh
            if not (b & 0x80): break
            sh += 7
        s = data[o:o+n].decode('utf-8', 'replace'); o += n
        return s, o
    name, o = rs(o); seed, o = rs(o)
    o += 8 + 16 + 4 + 16
    H = i32(data, o); W = i32(data, o + 4)
    return {'version': ver, 'rev': rev, 'name': name, 'seed': seed, 'width': W, 'height': H,
            'positions': pos, 'size': len(data)}, data

def parse_chests(path, ver):
    data = open(path, 'rb').read()
    pn = i16(data, 24)
    pos = [i32(data, 26 + 4 * i) for i in range(pn)]
    o = pos[2]
    count = i16(data, o); o += 2
    shared = i16(data, o); o += 2
    chests = []
    def rs(o):
        n = 0; sh = 0
        while True:
            b = data[o]; o += 1
            n |= (b & 0x7f) << sh
            if not (b & 0x80): break
            sh += 7
        s = data[o:o+n].decode('utf-8', 'replace'); o += n
        return s, o
    for _ in range(count):
        x = i32(data, o); y = i32(data, o + 4); o += 8
        name, o = rs(o)
        if ver >= 294:
            max_items = i32(data, o); o += 4
        else:
            max_items = 40
        slots = min(shared, max_items) if ver < 294 else max_items
        overflow = max(0, shared - max_items) if ver < 294 else 0
        items = []
        for _i in range(slots):
            stack = i16(data, o); o += 2
            if stack == 0: continue
            iid = i32(data, o); prefix = data[o + 4]; o += 5
            cnt = stack if stack > 0 else 1
            items.append((iid, prefix, cnt))
        for _i in range(overflow):
            if i16(data, o) > 0:
                o += 5
            else:
                o += 2
        chests.append({'x': x, 'y': y, 'name': name, 'maxItems': max_items, 'items': items})
    assert o == pos[3] or abs(o - pos[3]) < 64, (o, pos[3])
    return {'version': ver, 'chests': chests}

def parse_entities(path):
    data = open(path, 'rb').read()
    pn = i16(data, 24)
    pos = [i32(data, 26 + 4 * i) for i in range(pn)]
    o = pos[5]; n = i32(data, o); o += 4
    end = pos[6] if pn > 6 else len(data)
    def read_item(o):
        return [i16(data, o), data[o + 2], i16(data, o + 3)], o + 5
    ents = []
    for _ in range(n):
        tt = data[o]; o += 1
        eid = i32(data, o); o += 4
        px = i16(data, o); py = i16(data, o + 2); o += 4
        e = {'type': tt, 'id': eid, 'x': px, 'y': py}
        if tt == 0:
            e['ai'] = i16(data, o); o += 2
        elif tt in (1, 4, 6, 8):
            it, o = read_item(o); e['item'] = it
        elif tt in (9, 10):
            e['item'] = [i16(data, o), 0, 0]; o += 2
        elif tt == 2:
            e['logic'] = data[o]; e['on'] = data[o + 1]; o += 2
        elif tt == 3:
            m1 = data[o]; m2 = data[o + 1]; o += 2
            its = []
            for i in range(8):
                if m1 & (1 << i):
                    it, o = read_item(o); its.append(it)
                else:
                    its.append([0, 0, 0])
            dyes = []
            for j in range(8):
                if m2 & (1 << j):
                    it, o = read_item(o); dyes.append(it)
                else:
                    dyes.append([0, 0, 0])
            e['m1'] = m1; e['m2'] = m2
            e['items'] = its; e['dyes'] = dyes
        elif tt == 5:
            bm = data[o]; o += 1
            its = []
            for i in range(2):
                if (bm >> i) & 1:
                    it, o = read_item(o); its.append(it)
                else:
                    its.append([0, 0, 0])
            dyes = []
            for j in range(2):
                if (bm >> (j + 2)) & 1:
                    it, o = read_item(o); dyes.append(it)
                else:
                    dyes.append([0, 0, 0])
            e['items'] = its; e['dyes'] = dyes
        elif tt == 7:
            pass
        else:
            raise ValueError('unknown tile entity type %d' % tt)
        ents.append(e)
    assert o == end, (o, end)
    return {'entities': ents}

def build_embers(types, active, out_path):
    TYPES = [(432, 'pale'), (433, 'radiant'), (431, 'astral')]
    DECOR_X0, DECOR_X1, DECOR_Y0, DECOR_Y1 = 7740, 8060, 2285, 2400
    def comps_for(tid):
        xs, ys = np.nonzero((types == tid) & (active == 1))
        cells = set(zip(xs.tolist(), ys.tolist()))
        seen = set(); out = []
        for p in cells:
            if p in seen: continue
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
                    res['decor'].append({'type': key, 'x': x0+1, 'y': y0+1, 'w': 2, 'h': 2, 'n': 4})
                else:
                    res[key].append({'x': x0+1, 'y': y0+1, 'tx': x0, 'ty': y0})
            else:
                res['decor'].append({'type': key, 'x': x0 + w//2, 'y': y0 + h//2, 'w': w, 'h': h, 'n': len(c)})
    for k in ('pale', 'radiant', 'astral'):
        res[k].sort(key=lambda e: (e['y'], e['x']))
    json.dump(res, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return res

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--version', required=True)
    ap.add_argument('--wld', required=True)
    ap.add_argument('--basemap', action='store_true', help='also render basemap.png via render_terramap_map.ts')
    args = ap.parse_args()
    wld = os.path.abspath(args.wld)
    out = os.path.join(TOOLS, 'versions', args.version)
    os.makedirs(out, exist_ok=True)
    hdr, _d = world_header(wld)
    print('[variant]', args.version, hdr['name'], hdr['width'], 'x', hdr['height'], 'ver', hdr['version'], 'rev', hdr['rev'])
    chest_raw = parse_chests(wld, hdr['version'])
    json.dump(chest_raw, open(os.path.join(out, 'chests_raw.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('  chests', len(chest_raw['chests']), 'nonempty', sum(1 for c in chest_raw['chests'] if c['items']))
    ent_raw = parse_entities(wld)
    json.dump(ent_raw, open(os.path.join(out, 'entities_raw.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('  entities', len(ent_raw['entities']), dict(collections.Counter(e['type'] for e in ent_raw['entities'])))
    print('  tiles arrays...')
    W, H, types, walls, active = pts.parse_tiles(wld)
    np.savez_compressed(os.path.join(out, 'tiles_arrays.npz'), types=types, walls=walls, active=active)
    print('  tiles frames...')
    Wf, Hf, tf, af, fx, fy = ptf.parse(wld)
    np.savez_compressed(os.path.join(out, 'tiles_frames.npz'), types=tf, active=af, fx=fx, fy=fy)
    embers = build_embers(types, active, os.path.join(out, 'embers_raw.json'))
    print('  embers', {k: len(embers[k]) for k in ('pale', 'radiant', 'astral')}, 'decor', len(embers['decor']))
    print('  circuits...')
    Cw, Ch, wire, tele = pc.parse(wld)
    np.savez_compressed(os.path.join(out, 'circuits_raw.npz'), wire=wire, tele=tele)
    env = dict(os.environ, GUIDE_TILES_NPZ=os.path.join(out, 'tiles_arrays.npz'),
               GUIDE_SECRETS_OUT=os.path.join(out, 'secrets_raw.json'))
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(TOOLS, 'build_secrets.py')], env=env, capture_output=True, text=True, encoding='utf-8')
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr); raise SystemExit(r.returncode)
    env2 = dict(os.environ, GUIDE_CIRCUITS_NPZ=os.path.join(out, 'circuits_raw.npz'),
                GUIDE_ROUTES_OUT=os.path.join(out, 'routes.json'))
    r2 = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(TOOLS, 'build_routes.py')], env=env2, capture_output=True, text=True, encoding='utf-8')
    print(r2.stdout.strip())
    if r2.returncode != 0:
        print(r2.stderr); raise SystemExit(r2.returncode)
    if args.basemap:
        bm = os.path.join(out, 'basemap.png')
        r3 = subprocess.run(['node', 'render_terramap_map.ts', wld, bm], cwd=TOOLS, capture_output=True, text=True, encoding='utf-8', timeout=300)
        if r3.returncode != 0:
            print(r3.stdout[-2000:]); print(r3.stderr[-2000:]); raise SystemExit(r3.returncode)
        r4 = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(TOOLS, 'overlay_wires.py'), bm,
                             os.path.join(out, 'circuits_raw.npz')], capture_output=True, text=True, encoding='utf-8')
        print(r4.stdout.strip())
        if r4.returncode != 0:
            print(r4.stderr[-2000:]); raise SystemExit(r4.returncode)
        print('  basemap', os.path.getsize(bm))
    src = dict(hdr)
    src.update({'sourceWld': wld, 'generated': time.strftime('%Y-%m-%d %H:%M:%S')})
    json.dump(src, open(os.path.join(out, 'source.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('[variant] done ->', out)

if __name__ == '__main__':
    main()
