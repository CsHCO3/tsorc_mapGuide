"""Stage classification + contrast-ring rendering for the tsorcRevamp event map."""
import os, re, json, math, collections

HERE  = os.path.dirname(os.path.abspath(__file__))
WS    = os.environ.get('REDCLOUD_WS') or os.path.dirname(HERE)
REPO  = os.environ.get('REDCLOUD_REPO') or os.path.join(WS, 'external', 'tsorcRevamp-1.4.4-tracked')

ERA_PRE, ERA_HM, ERA_SHM = 'PreHardmode', 'Hardmode', 'SuperHardmode'


def load_stage_table():
    # NPC -> era. Source: EnemyBalance.BuildRegistry stage sections, plus the three
    # boss dictionaries in tsorcRevampWorld (bosses that EnemyBalance does not list).
    lines = open(os.path.join(REPO, 'Systems', 'EnemyBalance.cs'), encoding='utf-8').read().split('\n')
    start = next(i for i, l in enumerate(lines) if 'private void BuildRegistry()' in l)
    stage, era = {}, None
    for l in lines[start:]:
        s = l.strip()
        if s.startswith('// ----'):
            era = era_from_header(s, era)
            continue
        if era is None:
            continue
        m = re.match(r'Register(?:PhaseMod|Mod)?\(\s*(?:NPCID\.([A-Za-z0-9_]+)|"([A-Za-z0-9_]+)")', s)
        if m:
            stage.setdefault(m.group(1) or m.group(2), era)
    w = open(os.path.join(REPO, 'tsorcRevampWorld.cs'), encoding='utf-8').read()
    for dict_name, era in (('PreHardmodeBossIDs', ERA_PRE),
                           ('HardmodeBossIDs', ERA_HM),
                           ('SHMBossIDs', ERA_SHM)):
        i = w.index(dict_name + ' = new Dictionary<int, Vector2>')
        body = w[i:w.index('};', i)]
        for m in re.finditer(r'\{[^\{\}]*?new Vector2\(\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*\)[^\{\}]*?\}', body):
            nm = re.search(r'(?:NPCType<([A-Za-z0-9_.]+)>\(\)|NPCID\.([A-Za-z0-9_]+))', m.group(0))
            if nm:
                key = nm.group(1).split('.')[-1] if nm.group(1) else nm.group(2)
                stage.setdefault(key, era)
    # Intro proxies and Thorium bosses have no own registry entry; inherit their host's stage.
    stage.setdefault('PrimeIntro', stage.get('TheMachine', ERA_HM))
    stage.setdefault('PrimeV2', stage.get('TheMachine', ERA_HM))
    stage.setdefault('PrimeWelder', stage.get('TheMachine', ERA_HM))
    stage.setdefault('PrimeGatling', stage.get('TheMachine', ERA_HM))
    stage.setdefault('PrimeSiege', stage.get('TheMachine', ERA_HM))
    stage.setdefault('PrimeBeam', stage.get('TheMachine', ERA_HM))
    stage.setdefault('PrimeIon', stage.get('TheMachine', ERA_HM))
    stage.setdefault('PrimeBuzzsaw', stage.get('TheMachine', ERA_HM))
    # Intro proxies: the event spawns a placeholder NPC, the real boss is another one.
    stage.setdefault('MarilithIntro', stage.get('FireFiendMarilith', ERA_SHM))
    # The apparition that confronts you after The Sorrow is the same boss family.
    stage.setdefault('AttraidiesApparition', stage.get('Attraidies', ERA_HM))
    return stage


def era_from_header(text, current):
    # Section headers describe the HP tier the entries below them belong to.
    # A sub-section header (e.g. "Okiku chain") keeps the enclosing stage.
    t = text.lower()
    if 'super hardmode' in t or 'super-hardmode' in t:
        return ERA_SHM
    if 'before hardmode' in t or 'pre-hard' in t or 'pre hardmode' in t:
        return ERA_PRE
    if 'hardmode' in t:
        return ERA_HM
    if 'no natural spawn' in t or 'not registered' in t or 'vanilla event' in t:
        return None
    return current


def load_full_stage_table():
    # Everything load_stage_table knows, plus the Enemy(...) / Vanilla(...) entries,
    # whose section tells when the enemy first shows up.
    # Only used by the one-off --restore-deleted comparison map, never for the main map.
    stage = load_stage_table()
    lines = open(os.path.join(REPO, 'Systems', 'EnemyBalance.cs'), encoding='utf-8').read().split('\n')
    start = next(i for i, l in enumerate(lines) if 'private void BuildRegistry()' in l)
    era = None
    for l in lines[start:]:
        s = l.strip()
        if s.startswith('// ----'):
            era = era_from_header(s, era)
            continue
        if era is None:
            continue
        m = re.match(r'EnemyVariant\(\s*"([A-Za-z0-9_]+)"\s*,\s*EnemyStage\.(\w+)', s)
        if m:
            stage.setdefault(m.group(1), {'PreHardmode': ERA_PRE, 'Hardmode': ERA_HM,
                                        'SuperHardmode': ERA_SHM}.get(m.group(2), era))
            continue
        m = re.match(r'(?:Enemy)\(\s*"([A-Za-z0-9_]+)"', s)
        if m:
            stage.setdefault(m.group(1), era)
            continue
        m = re.match(r'Vanilla\(\s*NPCID\.([A-Za-z0-9_]+)', s)
        if m:
            stage.setdefault(m.group(1), era)
    return stage


def load_strong_names(stage_tbl):
    # 'Strong enemy' set: every boss in the boss tables, every boss the
    # encounter registry knows, and every PuppetNPC-derived invader.
    names = set(stage_tbl.keys())
    for root, _dirs, files in os.walk(os.path.join(REPO, 'NPCs')):
        for f in files:
            if not f.endswith('.cs'):
                continue
            s = open(os.path.join(root, f), encoding='utf-8', errors='replace').read()
            cls = os.path.splitext(f)[0]
            if re.search(r':\s*(?:PuppetNPC|BossBase)\b', s):
                names.add(cls)
    return names


def stage_of(npc_name, stage_tbl):
    return stage_tbl.get(npc_name.split('/')[-1])


def contrast(c1, c2):
    # Perceptual-ish distance: redmean weighted RGB.
    r1, g1, b1 = c1
    r2, g2, b2 = c2
    rm = (r1 + r2) / 2.0
    dr, dg, db = r1 - r2, g1 - g2, b1 - b2
    return math.sqrt((2 + rm / 256) * dr * dr + 4 * dg * dg + (2 + (255 - rm) / 256) * db * db)


def best_contrast_color(colors, weights=None):
    # Colour that maximises the AREA-WEIGHTED mean contrast against the terrain
    # palette under the ring, with a floor on the worst-case contrast so the
    # ring never blends into one dominant block.
    if not colors:
        return (255, 255, 255)
    if weights is None:
        weights = [1.0] * len(colors)
    total = float(sum(weights)) or 1.0
    best, best_score = (255, 255, 255), -1.0
    for rr in range(0, 256, 16):
        for gg in range(0, 256, 16):
            for bb in range(0, 256, 16):
                cand = (rr, gg, bb)
                mean = sum(w * contrast(cand, c) for w, c in zip(weights, colors)) / total
                worst = min(contrast(cand, c) for c in colors)
                score = mean + 0.35 * worst
                if score > best_score:
                    best, best_score = cand, score
    return best


def terrain_colors(im, cx, cy, radius, samples=64):
    # Dominant colours of the area the ring covers.
    px = im.load()
    W, H = im.size
    counts = collections.Counter()
    for i in range(samples):
        a = 2 * math.pi * i / samples
        for rr in (radius * 0.97, radius * 0.85, radius * 0.7, radius * 0.45):
            x = int(cx + math.cos(a) * rr)
            y = int(cy + math.sin(a) * rr)
            if 0 <= x < W and 0 <= y < H:
                counts[px[x, y]] += 3
    step = max(1, int(radius * 0.07))
    for dx in range(-int(radius * 0.55), int(radius * 0.55) + 1, step):
        for dy in range(-int(radius * 0.55), int(radius * 0.55) + 1, step):
            x, y = int(cx + dx), int(cy + dy)
            if 0 <= x < W and 0 <= y < H:
                counts[px[x, y]] += 1
    if not counts:
        return [], []
    top = counts.most_common(5)
    return [c for c, n in top], [n for c, n in top]


def shape_for(era):
    # Three distinct shapes encode the three stages.
    return {ERA_PRE: 'circle', ERA_HM: 'square', ERA_SHM: 'triangle'}[era]


def draw_dashed_circle(draw, cx, cy, r, color, width, dashes=28):
    # Dashed circle = stage unknown (neither pre / hard / super-hard).
    step = 2 * math.pi / dashes
    for i in range(dashes):
        a0 = i * step
        a1 = a0 + step * 0.55
        x0, y0 = cx + math.cos(a0) * r, cy + math.sin(a0) * r
        x1, y1 = cx + math.cos(a1) * r, cy + math.sin(a1) * r
        draw.line([x0, y0, x1, y1], fill=color, width=width)


def draw_shape(draw, shape, cx, cy, r, color, width):
    if shape == 'square':
        draw.rectangle([cx - r, cy - r, cx + r, cy + r], outline=color, width=width)
    elif shape == 'triangle':
        pts = [(cx, cy - r), (cx - r * 0.87, cy + r * 0.5), (cx + r * 0.87, cy + r * 0.5)]
        draw.polygon(pts, outline=color, width=width)
    else:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=width)