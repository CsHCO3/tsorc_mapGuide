# -*- coding: utf-8 -*-
"""Parse world tile entities (mannequins, racks, frames, dummies, sensors) -> tools/entities_raw.json.

Section layout (tModLoader 1.4.4 / world version 279), positions[5]..positions[6]:
  int32 count, then per entity: u8 type, int32 id, int16 x, int16 y, payload.
DisplayDoll (type 3) payload on disk: u8 itemMask, u8 dyeMask, 8 item slots, 8 dye slots;
an item slot is (int16 id, u8 prefix, int16 count).  Duplicate positions can appear in the
file (older ignored copies); the last one wins, matching TileEntitiesManager.
"""
import struct, json, os, collections

_WLD_NAME = 'the-story-of-red-cloud.1.6.87(配合测试版0.20.1以上使用).wld'
_HERE = os.path.dirname(os.path.abspath(__file__))
_WS = os.environ.get('REDCLOUD_WS') or os.path.dirname(os.path.dirname(_HERE))
_GAME_ROOT = os.environ.get('REDCLOUD_GAME_ROOT') or os.path.dirname(_WS)
WLD = os.environ.get('REDCLOUD_WLD') or os.path.join(_GAME_ROOT, 'tModLoader', 'Worlds', _WLD_NAME)
OUT = os.path.dirname(os.path.abspath(__file__))


def main():
    data = open(WLD, 'rb').read()
    i32 = lambda o: struct.unpack_from('<i', data, o)[0]
    i16 = lambda o: struct.unpack_from('<h', data, o)[0]
    ver = i32(0); off = 12 + 4 + 8
    pn = i16(off); off += 2
    pos = [i32(off + 4 * i) for i in range(pn)]
    o = pos[5]; n = i32(o); o += 4
    end = pos[6] if pn > 6 else len(data)

    def read_item(o):
        return [i16(o), data[o + 2], i16(o + 3)], o + 5

    ents = []
    for _ in range(n):
        tt = data[o]; o += 1
        eid = i32(o); o += 4
        px = i16(o); py = i16(o + 2); o += 4
        e = {'type': tt, 'id': eid, 'x': px, 'y': py}
        if tt == 0:
            e['ai'] = i16(o); o += 2
        elif tt in (1, 4, 6, 8):
            it, o = read_item(o)
            e['item'] = it
        elif tt in (9, 10):
            e['item'] = [i16(o), 0, 0]; o += 2
        elif tt == 2:
            e['logic'] = data[o]; e['on'] = data[o + 1]; o += 2
        elif tt == 3:
            m1 = data[o]; m2 = data[o + 1]; o += 2
            e['m1'] = m1; e['m2'] = m2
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
            raise ValueError('unknown tile entity type %d at %d' % (tt, o))
        ents.append(e)
    assert o == end, (o, end)
    print('version', ver, 'positions', pos, 'tile entities', len(ents), 'end', o, '==', end)
    print('  types', dict(collections.Counter(e['type'] for e in ents)))
    json.dump({'entities': ents}, open(os.path.join(OUT, 'entities_raw.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('saved entities_raw.json')


if __name__ == '__main__':
    main()
