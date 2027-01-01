import struct, json, os, sys, time
import numpy as np

_WLD_NAME = 'the-story-of-red-cloud.1.6.87(配合测试版0.20.1以上使用).wld'
_HERE = os.path.dirname(os.path.abspath(__file__))
_WS = os.environ.get('REDCLOUD_WS') or os.path.dirname(os.path.dirname(_HERE))
_GAME_ROOT = os.environ.get('REDCLOUD_GAME_ROOT') or os.path.dirname(_WS)
WLD = os.environ.get('REDCLOUD_WLD') or os.path.join(_GAME_ROOT, 'tModLoader', 'Worlds', _WLD_NAME)
OUT = os.path.dirname(os.path.abspath(__file__))

def parse_tiles(path):
    data = open(path, 'rb').read()
    off = 0
    def rd(fmt, n):
        nonlocal off
        v = struct.unpack_from('<' + fmt, data, off); off += n
        return v
    ver = rd('i', 4)[0]; off += 8
    rev = rd('I', 4)[0]; off += 8
    pn = rd('h', 2)[0]
    positions = [rd('i', 4)[0] for _ in range(pn)]
    imp_n = rd('h', 2)[0]
    imp_bytes = (imp_n + 7) // 8
    imp = np.unpackbits(np.frombuffer(data, dtype=np.uint8, count=imp_bytes, offset=off), bitorder='little')[:imp_n].astype(bool)
    off += imp_bytes
    # header: name, seed (7bit strings), 8 bytes, 16 uuid, id, bounds, height, width
    def rs():
        nonlocal off
        n = 0; sh = 0
        while True:
            b = data[off]; off += 1
            n |= (b & 0x7f) << sh
            if not (b & 0x80): break
            sh += 7
        s = data[off:off+n].decode('utf-8', 'replace'); off += n
        return s
    name = rs(); seed = rs(); off += 8 + 16 + 4 + 16
    height = struct.unpack_from('<i', data, off)[0]; width = struct.unpack_from('<i', data, off+4)[0]
    # importance bitset length must cover all tile types; pad to 1024
    imp = np.concatenate([imp, np.zeros(2048 - len(imp), dtype=bool)])
    print('world', name, 'ver', ver, 'W,H', width, height, 'tiles', positions[1], '->', positions[2])
    N = width * height
    types = np.zeros(N, dtype=np.uint16)
    walls = np.zeros(N, dtype=np.uint16)
    active = np.zeros(N, dtype=np.uint8)
    off = positions[1]
    end = positions[2]
    rd = lambda fmt, n: None
    idx = 0
    t0 = time.time()
    for x in range(width):
        y = 0
        while y < height:
            b4 = data[off]; off += 1
            b2 = 0
            if b4 & 1:
                b2 = data[off]; off += 1
            b = 0
            if b2 & 1:
                b = data[off]; off += 1
            b3 = 0
            if b & 1:
                b3 = data[off]; off += 1
            tType = 0; tWall = 0; tActive = 0; tActiveFlag = 0
            if b4 & 2:
                tActive = 1
                if b4 & 32:
                    lo = data[off]; off += 1
                    tType = lo | (data[off] << 8); off += 1
                else:
                    tType = data[off]; off += 1
                if imp[tType]:
                    off += 4
                if b & 8:
                    off += 1
            if b4 & 4:
                tWall = data[off]; off += 1
                if b & 16:
                    off += 1
            liq = (b4 & 24) >> 3
            if liq:
                off += 1
            if b > 1 and (b & 64):
                hi = data[off]; off += 1
                tWall = (hi << 8) | tWall
            rle = (b4 & 0xC0) >> 6
            k = 0
            if rle == 1:
                k = data[off]; off += 1
            elif rle >= 2:
                k = struct.unpack_from('<h', data, off)[0]; off += 2
            run = k + 1
            if tActive:
                types[idx:idx+run] = tType
                active[idx:idx+run] = 1
                if tWall:
                    walls[idx:idx+run] = tWall
            elif tWall:
                walls[idx:idx+run] = tWall
            idx += run
            y += run
    print('parsed tiles in %.1fs, end off %d expected %d diff %d' % (time.time()-t0, off, end, off-end))
    return width, height, types.reshape(width, height), walls.reshape(width, height), active.reshape(width, height)

if __name__ == '__main__':
    W, H, types, walls, active = parse_tiles(WLD)
    np.savez_compressed(os.path.join(OUT, 'tiles_arrays.npz'), types=types, walls=walls, active=active)
    act = active.astype(bool)
    t = types[act]
    ids, cnt = np.unique(t, return_counts=True)
    print('active tiles', int(act.sum()), 'distinct tile ids', len(ids), 'max id', int(ids.max()))
    cntmap = dict(zip(ids.tolist(), cnt.tolist()))
    for tid in [193, 371, 328, 329, 155, 156, 153, 154, 566, 21, 0]:
        print('  tile', tid, 'count', cntmap.get(tid, 0))
    print('  ids >= 693:', int((ids >= 693).sum()), 'count cells:', int(cnt[ids >= 693].sum()))
