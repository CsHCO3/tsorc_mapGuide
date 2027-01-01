# -*- coding: utf-8 -*-
"""Parse .wld tile data WITH frameX/frameY -> tools/tiles_frames.npz (types, active, fx, fy).

Frame data is only stored for frame-important tiles (header importance bitset);
chest tiles (21/467) and books (50) rely on it for style detection.
"""
import struct, os, time
import numpy as np

_WLD_NAME = 'the-story-of-red-cloud.1.6.87(配合测试版0.20.1以上使用).wld'
_HERE = os.path.dirname(os.path.abspath(__file__))
_WS = os.environ.get('REDCLOUD_WS') or os.path.dirname(os.path.dirname(_HERE))
_GAME_ROOT = os.environ.get('REDCLOUD_GAME_ROOT') or os.path.dirname(_WS)
WLD = os.environ.get('REDCLOUD_WLD') or os.path.join(_GAME_ROOT, 'tModLoader', 'Worlds', _WLD_NAME)
OUT = os.path.dirname(os.path.abspath(__file__))


def parse(path):
    data = open(path, 'rb').read()
    off = 0
    ver = struct.unpack_from('<i', data, 0)[0]; off = 12
    off += 4; off += 8
    pn = struct.unpack_from('<h', data, off)[0]; off += 2
    pos = [struct.unpack_from('<i', data, off + 4 * i)[0] for i in range(pn)]; off += 4 * pn
    impn = struct.unpack_from('<h', data, off)[0]; off += 2
    nb = (impn + 7) // 8
    imp = np.unpackbits(np.frombuffer(data, dtype=np.uint8, count=nb, offset=off), bitorder='little')[:impn].astype(bool)
    off += nb

    def rs():
        nonlocal off
        n = 0; sh = 0
        while True:
            b = data[off]; off += 1
            n |= (b & 0x7f) << sh
            if not (b & 0x80):
                break
            sh += 7
        s = data[off:off + n].decode('utf-8', 'replace'); off += n
        return s

    name = rs(); seed = rs(); off += 8 + 16 + 4 + 16
    H = struct.unpack_from('<i', data, off)[0]
    W = struct.unpack_from('<i', data, off + 4)[0]
    imp = np.concatenate([imp, np.zeros(2048 - len(imp), dtype=bool)])
    print('world', name, 'W,H', W, H, 'tiles', pos[1], '->', pos[2], 'frameImportant', int(imp.sum()))
    N = W * H
    types = np.zeros(N, dtype=np.uint16)
    active = np.zeros(N, dtype=np.uint8)
    fx = np.zeros(N, dtype=np.int16)
    fy = np.zeros(N, dtype=np.int16)
    off = pos[1]; idx = 0; t0 = time.time()
    for x in range(W):
        y = 0
        while y < H:
            b4 = data[off]; off += 1
            b2 = 0
            if b4 & 1:
                b2 = data[off]; off += 1
            b = 0
            if b2 & 1:
                b = data[off]; off += 1
            if b & 1:
                off += 1
            tType = 0; tActive = 0
            if b4 & 2:
                tActive = 1
                if b4 & 32:
                    lo = data[off]; tType = lo | (data[off + 1] << 8); off += 2
                else:
                    tType = data[off]; off += 1
                if imp[tType]:
                    fxv = struct.unpack_from('<h', data, off)[0]
                    fyv = struct.unpack_from('<h', data, off + 2)[0]
                    off += 4
                    fx[idx] = fxv; fy[idx] = fyv
                if b & 8:
                    off += 1
            if b4 & 4:
                off += 1
                if b & 16:
                    off += 1
            if (b4 & 24) >> 3:
                off += 1
            if b > 1 and (b & 64):
                off += 1
            rle = (b4 & 0xC0) >> 6
            k = 0
            if rle == 1:
                k = data[off]; off += 1
            elif rle >= 2:
                k = struct.unpack_from('<h', data, off)[0]; off += 2
            run = k + 1
            if tActive:
                types[idx:idx + run] = tType
                active[idx:idx + run] = 1
                if run > 1 and imp[tType]:
                    fx[idx:idx + run] = fx[idx]; fy[idx:idx + run] = fy[idx]
            idx += run; y += run
    print('parsed tiles in %.1fs, end %d expected %d diff %d' % (time.time() - t0, off, pos[2], off - pos[2]))
    assert off == pos[2]
    return W, H, types.reshape(W, H), active.reshape(W, H), fx.reshape(W, H), fy.reshape(W, H)


if __name__ == '__main__':
    W, H, types, active, fx, fy = parse(WLD)
    np.savez_compressed(os.path.join(OUT, 'tiles_frames.npz'), types=types, active=active, fx=fx, fy=fy)
    act = active.astype(bool)
    t = types[act]
    ids, cnt = np.unique(t, return_counts=True)
    cm = dict(zip(ids.tolist(), cnt.tolist()))
    for tid in (21, 467, 470, 50, 566, 268, 261):
        print('  tile', tid, 'cells', cm.get(tid, 0))
    print('saved tiles_frames.npz')
