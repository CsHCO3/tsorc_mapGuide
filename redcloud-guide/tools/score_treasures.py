import json, os, re, math
from collections import Counter, defaultdict

OUT = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(os.path.dirname(OUT))
TM = os.environ.get('REDCLOUD_TERRAMAP') or os.path.join(WS, 'external', 'TerraMap')
SRC = os.path.join(TM, 'src')
chests = json.load(open(os.path.join(OUT, 'chests_raw.json'), encoding='utf-8'))['chests']
wiki = json.load(open(os.path.join(OUT, 'items_wiki.json'), encoding='utf-8'))
txt = open(os.path.join(SRC, 'items.ts'), encoding='utf-8').read()
en = {int(m.group(2)): m.group(1) for m in re.finditer(r'\{\s*name:\s*"((?:[^"\\]|\\.)*)",\s*id:\s*(\d+)', txt)}
zh = json.load(open(os.path.join(SRC, 'i18n', 'blockNames', 'zh-CN.json'), encoding='utf-8'))['items']
pfx_txt = open(os.path.join(SRC, 'itemPrefixes.ts'), encoding='utf-8').read()
pfx = [m.group(1) for m in re.finditer(r'name:\s*"([^"]*)"', pfx_txt)]

# frequency of each item across non-empty chests
freq = Counter()
for c in chests:
    for iid, p, cnt in c['items']:
        freq[iid] += 1

ELIGIBLE_BASE = {
    'accessory': 46, 'shield': 46, 'boots': 46, 'weapon': 42, 'armor': 30, 'vanity': 12,
    'tool': 26, 'mount summon': 40, 'pet summon': 34, 'light pet': 30, 'item summon': 30,
    'boss summon': 36, 'event summon': 36, 'permanent booster': 14, 'grappling hook' : 30, 'hook': 30,
}
EXCLUDE = set('potion food ammunition bar ore gem furniture block wall light source storage seeds key mechanism dye bait'.split()) | {'light Source'}
# multi-word exclusion care: 'crafting material' excluded only if no eligible type

def classify(iid):
    w = wiki.get(str(iid))
    if not w: return None
    types = w['type']
    eligible = [t for t in types if t in ELIGIBLE_BASE]
    if not eligible: return None
    best = max(eligible, key=lambda t: ELIGIBLE_BASE[t])
    return best, w

def score(iid, prefix=0):
    r = classify(iid)
    if not r: return 0.0, None
    cls, w = r
    s = ELIGIBLE_BASE[cls]
    s += 5 * min(max(w['rare'], 0), 11)
    s += 4 * math.log10(1 + w['sell'] / 1000.0)
    f = freq[iid]
    s += 14 if f <= 1 else 9 if f == 2 else 5 if f <= 4 else 1 if f <= 8 else -10 if f >= 16 else 0
    if prefix and cls in ('weapon', 'accessory', 'armor', 'tool', 'shield', 'boots'):
        s += 8
    return s, cls

def sname(iid):
    return zh.get(str(iid), en.get(iid, '?' + str(iid)))

# score all distinct items
rows = []
for iid in freq:
    if iid <= 0: continue
    sc, cls = score(iid)
    if cls:
        w = wiki[str(iid)]
        rows.append((sc, iid, cls, w['rare'], w['sell'], freq[iid]))
rows.sort(reverse=True)
print('eligible distinct items:', len(rows), 'of', len(freq))
for sc, iid, cls, rare, sell, f in rows[:35]:
    print('  %5.1f %-12s rare=%2d sell=%7d freq=%2d %s' % (sc, cls, rare, sell, f, sname(iid)))
print('--- bottom sample:')
for sc, iid, cls, rare, sell, f in rows[-12:]:
    print('  %5.1f %-12s rare=%2d sell=%7d freq=%2d %s' % (sc, cls, rare, sell, f, sname(iid)))

def star_for_chest(c, T):
    cand = []
    for iid, p, cnt in c['items']:
        sc, cls = score(iid, p)
        if sc > 0: cand.append((sc, iid, p, cnt, cls))
    cand.sort(reverse=True)
    if not cand: return []
    top = cand[0]
    if top[0] < T: return []
    out = [top]
    if len(cand) > 1 and cand[1][0] >= T and top[0] - cand[1][0] < 6:
        out.append(cand[1])
    return out

nonempty = [c for c in chests if c['items']]
for T in (52, 56, 60, 64, 68, 72, 76):
    tot = 0; starred = 0; two = 0
    for c in nonempty:
        st = star_for_chest(c, T)
        if st:
            starred += 1; tot += len(st); two += (len(st) == 2)
    print('T=%d -> starred chests %d / %d (%.0f%%), labels %d, double %d' % (T, starred, len(nonempty), 100.0*starred/len(nonempty), tot, two))

print('--- sample chests at T=64:')
shown = 0
for c in nonempty:
    st = star_for_chest(c, 64)
    if st and shown < 18:
        shown += 1
        desc = '; '.join('%s%s x%d [%s %.0f]' % ((pfx[p] + ' ') if 0 < p < len(pfx) else '', sname(i), cnt, cls, sc) for sc, i, p, cnt, cls in st)
        print('  (%d,%d) items=%d :: %s' % (c['x'], c['y'], len(c['items']), desc))
