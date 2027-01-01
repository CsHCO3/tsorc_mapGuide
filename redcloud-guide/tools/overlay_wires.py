# -*- coding: utf-8 -*-
"""Overlay Terraria wiring onto a rendered basemap PNG (1.6.87 map style).

render_terramap_map.ts draws only tiles and walls; the official 1.6.87 map PNG
additionally paints the wiring.  Fitted against the 1.6.87 map pixel-by-pixel:
on a wired cell every channel dims to 95/255 and the channels used by the wire
are raised by 160 (alpha 160/255) - red/yellow boost R, green/yellow boost G,
blue boosts B (so red+green looks yellow, blue+green looks cyan, ...).

Usage:
  python -X utf8 tools/overlay_wires.py <basemap.png> <circuits_raw.npz> [out.png]

Input wire array: uint8 shape (W, H) indexed [x, y], bitmask 1=red 2=blue
4=green 8=yellow (see parse_circuits.py).  Out defaults to the input path.
Run it once on the un-wired render; overlaying twice would darken the wires.
"""
import os, sys, argparse
import numpy as np
from PIL import Image

ALPHA = 160  # wire colour at alpha 160/255 over the terrain pixel


def overlay(src_png, circuits_npz, out_png=None, alpha=ALPHA):
    arr = np.asarray(Image.open(src_png).convert('RGB')).astype(np.uint16).copy()
    H, W = arr.shape[:2]
    wire = np.load(circuits_npz)['wire']
    assert wire.shape == (W, H), (wire.shape, (W, H))
    w = wire.T  # [y, x]
    keep = 255 - alpha
    any_wire = (w != 0)
    if not any_wire.any():
        Image.fromarray(arr.astype(np.uint8), 'RGB').save(out_png or src_png)
        return 0
    # every wired cell dims all channels toward 0, then each channel used by a
    # wire on the cell is raised toward 255 (red+yellow->R, green+yellow->G, blue->B)
    ch_masks = (
        (w & (1 | 8)) != 0,  # R: red or yellow
        (w & (4 | 8)) != 0,  # G: green or yellow
        (w & 2) != 0,        # B: blue
    )
    for ch in range(3):
        px = arr[..., ch][any_wire].astype(np.uint32)
        boost = np.where(ch_masks[ch][any_wire], 255 * alpha, 0)
        arr[..., ch][any_wire] = ((px * keep + boost + 128) // 255).astype(np.uint16)
    Image.fromarray(arr.astype(np.uint8), 'RGB').save(out_png or src_png)
    return int((w != 0).sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('basemap')
    ap.add_argument('circuits')
    ap.add_argument('out', nargs='?', default=None)
    ap.add_argument('--alpha', type=int, default=ALPHA)
    a = ap.parse_args()
    n = overlay(a.basemap, a.circuits, a.out, a.alpha)
    dst = a.out or a.basemap
    print('[wires] %d wired cells overlaid -> %s (%d bytes)' % (n, dst, os.path.getsize(dst)))


if __name__ == '__main__':
    main()
