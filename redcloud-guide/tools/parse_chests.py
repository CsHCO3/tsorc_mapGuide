import struct, sys, json, re, os
from collections import Counter, defaultdict

_WLD_NAME = 'the-story-of-red-cloud.1.6.87(配合测试版0.20.1以上使用).wld'
_HERE = os.path.dirname(os.path.abspath(__file__))
_WS = os.environ.get('REDCLOUD_WS') or os.path.dirname(os.path.dirname(_HERE))
_GAME_ROOT = os.environ.get('REDCLOUD_GAME_ROOT') or os.path.dirname(_WS)
WLD = os.environ.get('REDCLOUD_WLD') or os.path.join(_GAME_ROOT, 'tModLoader', 'Worlds', _WLD_NAME)
HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(os.path.dirname(HERE))
TM = os.environ.get('REDCLOUD_TERRAMAP') or os.path.join(WS, 'external', 'TerraMap')
ITEMS_TS = os.path.join(TM, 'src', 'items.ts')

def i32(f): return struct.unpack('<i', f.read(4))[0]
def u32(f): return struct.unpack('<I', f.read(4))[0]
def i16(f): return struct.unpack('<h', f.read(2))[0]
def u16(f): return struct.unpack('<H', f.read(2))[0]
def u8(f): return f.read(1)[0]

def read_string(f):
    n, shift = 0, 0
    while True:
        b = f.read(1)[0]
        n |= (b & 0x7F) << shift
        if not (b & 0x80): break
        shift += 7
    return f.read(n).decode('utf-8', errors='replace')

def load_items(path):
    txt = open(path, encoding='utf-8').read()
    names = {}
    for m in re.finditer(r'\{\s*name:\s*"((?:[^"\\]|\\.)*)",\s*id:\s*(\d+)', txt):
        names[int(m.group(2))] = m.group(1)
    return names

def main():
    names = load_items(ITEMS_TS)
    print('vanilla items loaded:', len(names), 'max id', max(names))
    with open(WLD, 'rb') as f:
        version = i32(f)
        f.read(8)      # metadata
        rev = u32(f)
        f.read(8)      # favorite
        pos_n = i16(f)
        positions = [i32(f) for _ in range(pos_n)]
        print('version', version, 'revision', rev, 'positions', pos_n, positions[:12])
        f.seek(positions[2])
        count = i16(f)
        shared = i16(f) if version < 294 else None
        print('chestCount', count, 'sharedMaxItems', shared, 'start', positions[2], 'end expected', positions[3])
        chests = []
        anomalies = 0
        for ci in range(count):
            x, y = i32(f), i32(f)
            name = read_string(f)
            if version >= 294:
                max_items = i32(f)
            else:
                max_items = 40
            slots = min(shared, max_items) if shared is not None else max_items
            overflow = max(0, shared - max_items) if shared is not None else 0
            items = []
            for _ in range(slots):
                stack = i16(f)
                if stack == 0: continue
                iid = i32(f); prefix = u8(f)
                cnt = stack if stack > 0 else 1
                items.append((iid, prefix, cnt))
            for _ in range(overflow):
                if i16(f) > 0:
                    f.read(5)
            chests.append({'x': x, 'y': y, 'name': name, 'maxItems': max_items, 'items': items})
        end = f.tell()
        print('parsed end', end, 'positions[3]', positions[3], 'diff', end - positions[3])
        print('chests', len(chests), 'empty', sum(1 for c in chests if not c['items']))
        all_ids = Counter()
        pref = Counter()
        neg = 0; big = 0; unknown = 0
        for c in chests:
            for (iid, p, cnt) in c['items']:
                all_ids[iid] += 1
                pref[p] += 1
                if iid < 0: neg += 1
                if iid > max(names): big += 1
                if iid not in names: unknown += 1
        print('item entries', sum(all_ids.values()), 'distinct ids', len(all_ids))
        print('negative ids', neg, 'ids beyond vanilla table', big, 'unknown to table', unknown)
        print('top prefixes', pref.most_common(8))
        top = all_ids.most_common(25)
        for iid, n in top:
            print('  id', iid, names.get(iid, '???'), n)
        print('id range', min(all_ids), max(all_ids))
        # save raw
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'chests_raw.json')
        json.dump({'version': version, 'chests': chests}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('saved', out)

if __name__ == '__main__':
    main()
