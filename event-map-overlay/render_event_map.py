"""Render tsorcRevamp event circles onto the exported world map PNG.

Stage encoding (no text): circle = PreHardmode, square = Hardmode, triangle = SuperHardmode.
Ring colour = the most contrasting colour against the terrain under the ring.
Labels sit ABOVE the ring, no background box, same colour as the ring, adaptive stroke.
Every correction the map owner asked for lives in map_overrides.json next to this file.
"""
import os, sys, json, math, argparse, collections, gzip, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
import map_style as ms

HERE      = os.path.dirname(os.path.abspath(__file__))
WS        = os.environ.get('REDCLOUD_WS') or os.path.dirname(HERE)
GAME_ROOT = os.environ.get('REDCLOUD_GAME_ROOT') or os.path.dirname(WS)
REPO      = os.environ.get('REDCLOUD_REPO') or os.path.join(WS, 'external', 'tsorcRevamp-1.4.4-tracked')
DEFAULT_BASEMAP = os.path.join(WS, 'redcloud-guide', 'tools', 'versions', '1.7.11', 'basemap.png')
ASSETS_BASEMAP  = os.path.join(WS, 'redcloud-guide', 'assets', 'basemap.png')
def _pick_map_png():
    # The current map comes from the TerraMap-exported 1.7.11 world (REDCLOUD_BASEMAP overrides).
    cands = []
    if os.environ.get('REDCLOUD_BASEMAP'):
        cands.append(os.environ['REDCLOUD_BASEMAP'])
    cands += [DEFAULT_BASEMAP, ASSETS_BASEMAP]
    for c in cands:
        if os.path.exists(c):
            return c
    return cands[0]


MAP_PNG = _pick_map_png()
EVENTS  = os.path.join(REPO, 'Content', 'DynamicEvents.json')
OVERR   = os.path.join(REPO, 'WorldData', 'ExpandedCoordOverrides.json')
HJSON   = os.path.join(REPO, 'Localization', 'zh-Hans.hjson')
OUTDIR  = HERE
OVRFILE = os.path.join(OUTDIR, 'map_overrides.json')
FONT    = r'C:\Windows\Fonts\msyh.ttc'

WIDTH_RING   = 6
LABEL_ABOVE  = 12
FONT_SIZE    = 30


# ---------------------------------------------------------------- overrides
def load_overrides():
    if not os.path.exists(OVRFILE):
        return {}
    with open(OVRFILE, encoding='utf-8') as f:
        return json.load(f)


def base_name(npc):
    return npc.split('/')[-1]


def pos_era(names, cx, cy, ov, tol=10):
    # Stage override for one specific occurrence (same NPC can exist at several stages).
    mine = [base_name(n) for n in names]
    for e in ov.get('era_overrides_pos', []):
        if base_name(e.get('npc', '')) in mine:
            if abs(cx - e['x']) <= tol and abs(cy - e['y']) <= tol:
                return e['era']
    return None


def deleted_by_class(names, ov):
    dele = set(ov.get('delete_npcs', []))
    return any(base_name(n) in dele for n in names)


def deleted_by_position(names, cx, cy, ov, tol=10):
    for d in ov.get('delete_positions', []):
        if base_name(d.get('npc', '')) in [base_name(n) for n in names]:
            if abs(cx - d['x']) <= tol and abs(cy - d['y']) <= tol:
                return True
    return False


def kept_by_whitelist(names, cx, cy, ov, tol=10):
    keep = ov.get('keep_positions', [])
    if not keep:
        return False
    mine = [base_name(n) for n in names]
    for k in keep:
        if base_name(k.get('npc', '')) in mine:
            if abs(cx - k['x']) <= tol and abs(cy - k['y']) <= tol:
                return False
            return True
    return False


# ---------------------------------------------------------------- data load
def load_transform():
    ov = json.load(open(OVERR, encoding='utf-8'))
    tbl = {(o['legacyX'], o['legacyY']): (o['newX'], o['newY']) for o in ov['overrides']}
    return ov['foldThreshold'], ov['aboveFoldOffset'], ov['belowFoldOffset'], tbl


def to_final(x, y, tf):
    fold, above, below, tbl = tf
    if (int(x), int(y)) in tbl:
        return tbl[(int(x), int(y))]
    return x, y + (below if y >= fold else above)


def on_adventure(ev):
    # Anything gated on a Remix world never fires on this adventure map.
    wc = (ev.get('WorldCondition') or '').strip()
    mc = (ev.get('MapCondition') or '').strip()
    if 'Remix' in wc or 'Remix' in mc:
        return False
    return True


def ring_center(ev, tf):
    if ev.get('ExpandedNativeCoords'):
        return ev['CenterX'], ev['CenterY']
    return to_final(ev['CenterX'], ev['CenterY'], tf)


def ring_radius(ev):
    return math.sqrt(ev['Radius']) / 16.0


def load_zh_names():
    lines = open(HJSON, encoding='utf-8').read().splitlines()
    start = None
    for i, l in enumerate(lines):
        if re.match(r'^\t\tNPCs:\s*\{\s*$', l):
            start = i
            break
    zh, cur = {}, None
    for l in lines[start + 1:]:
        if not l.strip():
            continue
        s = l.strip()
        ind = len(l) - len(l.lstrip())
        if s.startswith('}'):
            if ind <= 2:
                break
            cur = None
            continue
        if s.startswith('//') or s.startswith('/*') or s.startswith(chr(39) * 3):
            continue
        m = re.match(r'^([A-Za-z0-9_]+):\s*\{\s*$', s)
        if m:
            cur = m.group(1)
            continue
        m = re.match(r'^([A-Za-z0-9_]+)\.(DisplayName|TypeName):\s*(.+)$', s)
        if m:
            zh.setdefault(m.group(1), m.group(3).strip().strip(chr(34)))
            continue
        m = re.match(r'^(DisplayName|TypeName):\s*(.+)$', s)
        if m and cur is not None:
            zh.setdefault(cur, m.group(2).strip().strip(chr(34)))
    return zh


def load_extra_eras():
    src = open(os.path.join(REPO, 'EncounterPresentationRegistry.cs'), encoding='utf-8').read()
    out = {}
    for m in re.finditer(r'Register\(\s*ModContent\.NPCType<([A-Za-z0-9_.]+)>\(\),[^;]*?BossEncounterEra\.(\w+)', src):
        out[m.group(1).split('.')[-1]] = m.group(2)
    return out


def load_active_mods():
    d = os.path.join(GAME_ROOT, 'tModLoader', 'Worlds')
    try:
        cands = [f for f in os.listdir(d) if f.lower().endswith('.twld')]
    except OSError:
        return set()
    if not cands:
        return set()
    raw = gzip.open(os.path.join(d, cands[0]), 'rb').read()
    i = raw.find(b'usedMods')
    if i < 0:
        return set()
    seg = raw[i:i + 900]
    return set(m.decode() for m in re.findall(rb'[A-Za-z][A-Za-z0-9_]{3,40}', seg))


def load_save_state():
    d = os.path.join(GAME_ROOT, 'tModLoader', 'Worlds')
    try:
        cands = [f for f in os.listdir(d) if f.lower().endswith('.twld')]
    except OSError:
        return set(), set()
    if not cands:
        return set(), set()
    raw = gzip.open(os.path.join(d, cands[0]), 'rb').read()
    ids, names = set(), set()
    i = raw.find(b'CompletedDynamicEvents')
    if i >= 0:
        for m in re.finditer(rb'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', raw[i:i + 4000]):
            ids.add(m.group(0).decode())
    j = raw.find(b'event_types')
    if j >= 0:
        for m in re.finditer(rb'[A-Za-z][A-Za-z0-9_]{3,60}', raw[j:j + 8000]):
            names.add(m.group(0).decode())
    return ids, names


def label_for(npc_name, zh, overrides=None):
    b = base_name(npc_name)
    if overrides and b in overrides:
        return overrides[b]
    return zh.get(b, b)


# ---------------------------------------------------------------- text
def stroke_for(color):
    # Outline rule: bright/saturated fills (red, light green, white, ...) get a
    # black outline; only genuinely dark fills (e.g. black) get a white outline.
    return (255, 255, 255) if max(color) / 255.0 < 0.5 else (0, 0, 0)


def boxes_overlap(a, b, pad=4):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def place_labels(items, draw, font):
    # Every label wants to sit above its ring; when two labels would collide
    # the later one is nudged to the next free slot (below, further above, sides).
    placed = []
    out = []
    for it in items:
        txt = it['text']
        bb = draw.textbbox((0, 0), txt, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        cx, cy, r = it['cx'], it['cy'], it['r']
        cands = [
            (cx - tw / 2.0, cy - r - LABEL_ABOVE - th),
            (cx - tw / 2.0, cy + r + LABEL_ABOVE),
            (cx - tw / 2.0, cy - r - LABEL_ABOVE - th - (th + 10)),
            (cx - tw / 2.0, cy + r + LABEL_ABOVE + (th + 10)),
            (cx - r - LABEL_ABOVE - tw, cy - th / 2.0),
            (cx + r + LABEL_ABOVE, cy - th / 2.0),
        ]
        chosen = None
        for (lx, ly) in cands:
            if ly < 2 or ly + th > 2398:
                continue
            box = (lx, ly, lx + tw, ly + th)
            if not any(boxes_overlap(box, p) for p in placed):
                chosen = (lx, ly, box)
                break
        if chosen is None:
            lx, ly = cands[0]
            for k in range(1, 40):
                ny = ly - k * (th + 6)
                if ny < 2:
                    break
                box = (lx, ny, lx + tw, ny + th)
                if not any(boxes_overlap(box, p) for p in placed):
                    chosen = (lx, ny, box)
                    break
        if chosen is None:
            lx, ly = cands[0]
            chosen = (lx, ly, (lx, ly, lx + tw, ly + th))
        placed.append(chosen[2])
        out.append((it, chosen[0], chosen[1]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--npc', help='NPC name substring (comma separated) to draw')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--tag', default='final')
    ap.add_argument('--save-state', action='store_true')
    ap.add_argument('--no-labels', action='store_true')
    ap.add_argument('--width', type=int, default=WIDTH_RING)
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--dump', action='store_true')
    ap.add_argument('--dry', action='store_true', help='只算不算不画，快速列清单')
    ap.add_argument('--restore-deleted', action='store_true',
                    help='一次性对照图：把 delete_npcs 与 keep_positions 删掉的圈加回来（delete_positions 仍然生效）')
    a = ap.parse_args()

    ov = load_overrides()
    tf = load_transform()
    zh = load_zh_names()
    stage_tbl = ms.load_stage_table()
    stage_tbl.update(load_extra_eras())
    stage_tbl.update(ov.get('era_overrides', {}))
    strong = ms.load_strong_names(stage_tbl)
    # 对照图模式：阶段查全表（多读 Enemy(...)/Vanilla(...)），并放宽"强力怪"筛选
    stage_lookup = stage_tbl
    restore_classes = set()
    if a.restore_deleted:
        stage_lookup = ms.load_full_stage_table()
        stage_lookup.update(load_extra_eras())
        stage_lookup.update(ov.get('era_overrides', {}))
        restore_classes = set(ov.get('delete_npcs', []))
        restore_classes |= set(k.get('npc') for k in ov.get('keep_positions', []))
    evs = json.load(open(EVENTS, encoding='utf-8'))
    os.makedirs(OUTDIR, exist_ok=True)
    done_ids, done_names = (load_save_state() if a.save_state else (set(), set()))
    active_mods = load_active_mods()
    color_over = {k: tuple(v) for k, v in ov.get('color_overrides', {}).items()}
    stroke_over = {k: tuple(v) for k, v in ov.get('stroke_overrides', {}).items()}
    name_over = dict(ov.get('name_overrides', {}))

    im = Image.open(MAP_PNG).convert('RGB')
    draw = ImageDraw.Draw(im)
    font = ImageFont.truetype(FONT, FONT_SIZE)

    items = []
    stats = collections.Counter()
    log = []
    for ev in evs:
        if not ev.get('Npcs'):
            continue
        if not on_adventure(ev):
            continue
        mc = (ev.get('MapCondition') or '').strip()
        if not a.npc and mc == 'ThoriumActiveCondition' and 'ThoriumMod' not in active_mods:
            continue
        names = [n['NpcName'] for n in ev['Npcs']]
        if a.npc:
            want = [w.strip().lower() for w in a.npc.split(',')]
            if not any(any(w in n.lower() for w in want) for n in names):
                continue
        if not a.all and not a.npc:
            continue
        base = base_name(names[0])
        if a.all and base not in strong and not (a.restore_deleted and base in restore_classes):
            continue
        cx, cy = ring_center(ev, tf)
        r = ring_radius(ev)
        if not a.restore_deleted and deleted_by_class(names, ov):
            log.append('delete-class  %-22s %6.0f %6.0f' % (base, cx, cy))
            continue
        if deleted_by_position(names, cx, cy, ov):
            log.append('delete-pos    %-22s %6.0f %6.0f' % (base, cx, cy))
            continue
        if not a.restore_deleted and kept_by_whitelist(names, cx, cy, ov):
            log.append('delete-keep   %-22s %6.0f %6.0f' % (base, cx, cy))
            continue
        era = ms.stage_of(base, stage_lookup)
        era = pos_era(names, cx, cy, ov) or era
        unknown = era is None
        shape = 'unknown' if unknown else ms.shape_for(era)
        finished = ev['EventID'] in done_ids or any(n in done_names for n in (ev.get('ReplacedScriptedEvents') or []))
        color = None
        if not a.dry:
            if finished:
                color = (150, 150, 155)
            elif base in color_over:
                color = color_over[base]
            else:
                pal, wts = ms.terrain_colors(im, cx, cy, r)
                color = ms.best_contrast_color(pal, wts)
            if shape == 'unknown':
                ms.draw_dashed_circle(draw, cx, cy, r, color, a.width)
            else:
                ms.draw_shape(draw, shape, cx, cy, r, color, a.width)
            draw.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=color)
        stats[(era or 'UnknownStage', 'done' if finished else 'live')] += 1
        txt = label_for(names[0], zh, name_over)
        if finished:
            txt = txt + ' [已击败]'
        items.append({'text': txt, 'cx': cx, 'cy': cy, 'r': r, 'color': color, 'era': era or 'Unknown', 'key': base})

    # Manually placed circles (events that never showed up in the data).
    for mc_def in ov.get('manual_circles', []):
        cx, cy = float(mc_def['x']), float(mc_def['y'])
        r = float(mc_def.get('radius', 40))
        dup = False
        for it in items:
            if abs(it['cx'] - cx) < 12 and abs(it['cy'] - cy) < 12:
                dup = True
                break
        if dup:
            log.append('manual-dup    %-22s %6.0f %6.0f' % (mc_def['label'], cx, cy))
            continue
        era = mc_def.get('era', 'Hardmode')
        shape = ms.shape_for(era) if era in (ms.ERA_PRE, ms.ERA_HM, ms.ERA_SHM) else 'unknown'
        key = mc_def.get('npc') or mc_def['label']
        color = None
        if not a.dry:
            if key in color_over:
                color = color_over[key]
            else:
                pal, wts = ms.terrain_colors(im, cx, cy, r)
                color = ms.best_contrast_color(pal, wts)
            if shape == 'unknown':
                ms.draw_dashed_circle(draw, cx, cy, r, color, a.width)
            else:
                ms.draw_shape(draw, shape, cx, cy, r, color, a.width)
            draw.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=color)
        stats[(era, 'manual')] += 1
        items.append({'text': mc_def['label'], 'cx': cx, 'cy': cy, 'r': r, 'color': color, 'era': era, 'key': key})

    if a.dump:
        for it in sorted(items, key=lambda z: (z['cy'], z['cx'])):
            print('  %-22s %6.0f %6.0f r=%-4.0f era=%-14s color=%s' % (it['text'], it['cx'], it['cy'], it['r'], it['era'], it['color']))

    if a.dry:
        print('dry run: nothing drawn, nothing saved')
        return

    if not a.no_labels:
        for it, lx, ly in place_labels(items, draw, font):
            stroke = stroke_over.get(it.get('key')) or stroke_for(it['color'])
            draw.text((lx, ly), it['text'], font=font, fill=it['color'],
                      stroke_width=3, stroke_fill=stroke)

    out = os.path.join(OUTDIR, 'overlay_%s.png' % a.tag)
    im.save(out)
    print('drawn:', dict(stats))
    print('total labels:', len(items))
    print('saved', out)
    if a.report:
        print('--- override log ---')
        for l in log:
            print('  ', l)


if __name__ == '__main__':
    main()
