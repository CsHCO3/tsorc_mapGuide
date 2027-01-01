# -*- coding: utf-8 -*-
"""Parse .wld wiring (red/blue/green/yellow) + teleporter tiles -> tools/circuits_raw.npz.

Wire bitmask: 1=red, 2=blue, 4=green, 8=yellow. Teleporter tile type = 235 (3x1).
"""
import struct, os, time, json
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
    print('world', name, 'W,H', W, H, 'version', ver)
    N = W * H
    wire = np.zeros(N, dtype=np.uint8)
    tele = np.zeros(N, dtype=np.uint8)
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
                    off += 4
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
            wm = 0
            if b2 > 1:
                if b2 & 2: wm |= 1
                if b2 & 4: wm |= 2
                if b2 & 8: wm |= 4
            if b > 1 and (b & 32):
                wm |= 8
            rle = (b4 & 0xC0) >> 6
            k = 0
            if rle == 1:
                k = data[off]; off += 1
            elif rle >= 2:
                k = struct.unpack_from('<h', data, off)[0]; off += 2
            run = k + 1
            if wm:
                wire[idx:idx + run] = wm
            if tActive and tType == 235:
                tele[idx:idx + run] = 1
            idx += run; y += run
    print('parsed in %.1fs, end diff %d' % (time.time() - t0, off - pos[2]))
    assert off == pos[2]
    return W, H, wire.reshape(W, H), tele.reshape(W, H)


if __name__ == '__main__':
    W, H, wire, tele = parse(WLD)
    np.savez_compressed(os.path.join(OUT, 'circuits_raw.npz'), wire=wire, tele=tele)
    for bit, nm in ((1, 'red'), (2, 'blue'), (4, 'green'), (8, 'yellow')):
        print('wire', nm, int(((wire & bit) != 0).sum()))
    print('teleporter cells', int(tele.sum()))
    ys, xs = np.nonzero(tele)
    if len(xs):
        print('tele x range', int(xs.min()), int(xs.max()), 'y range', int(ys.min()), int(ys.max()))
