import json, os, re, math
from collections import Counter
OUT = os.path.dirname(os.path.abspath(__file__))
chests = json.load(open(os.path.join(OUT, 'chests_raw.json'), encoding='utf-8'))['chests']
wiki = json.load(open(os.path.join(OUT, 'items_wiki.json'), encoding='utf-8'))
freq = Counter()
for c in chests:
    for iid, p, cnt in c['items']:
        freq[iid] += 1
# excluded breakdown by primary type
exc = Counter(); elig = 0
for iid in freq:
    if iid <= 0: continue
    w = wiki.get(str(iid))
    if not w: exc['(missing)'] += 1; continue
    if any(t in ('weapon','accessory','armor','tool','shield','boots','mount summon','pet summon','light pet','item summon','boss summon','event summon','permanent booster','vanity') for t in w['type']):
        elig += 1
    else:
        exc[w['type'][0] if w['type'] else '?'] += 1
print('eligible', elig, 'excluded', sum(exc.values()), dict(exc.most_common(13)))
# bars layer
bar_ids = [i for i in freq if i > 0 and 'bar' in wiki.get(str(i), {}).get('type', [])]
bar_chests = [c for c in chests if any(i in bar_ids for i, p, cnt in c['items'])]
print('bar chests', len(bar_chests), 'bar ids', len(bar_ids))
# tier counts at T=64 using same formula
ELIGIBLE_BASE = {'accessory': 46, 'shield': 46, 'boots': 46, 'weapon': 42, 'armor': 30, 'vanity': 12, 'tool': 26, 'mount summon': 40, 'pet summon': 34, 'light pet': 30, 'item summon': 30, 'boss summon': 36, 'event summon': 36, 'permanent booster': 14}
def score(iid, prefix=0):
    w = wiki.get(str(iid));
    if not w: return 0.0
    el = [t for t in w['type'] if t in ELIGIBLE_BASE]
    if not el: return 0.0
    cls = max(el, key=lambda t: ELIGIBLE_BASE[t])
    s = ELIGIBLE_BASE[cls] + 5 * min(max(w['rare'], 0), 11) + 4 * math.log10(1 + w['sell'] / 1000.0)
    f = freq[iid]
    s += 14 if f <= 1 else 9 if f == 2 else 5 if f <= 4 else 1 if f <= 8 else -10 if f >= 16 else 0
    if prefix and cls in ('weapon', 'accessory', 'armor', 'tool', 'shield', 'boots'): s += 8
    return s
tiers = Counter(); tops = []
for c in chests:
    if not c['items']: continue
    best = max(((score(i, p), i) for i, p, cnt in c['items']), default=(0, 0))
    if best[0] >= 64:
        t = 'S>=95' if best[0] >= 95 else 'A 80-95' if best[0] >= 80 else 'B 70-80' if best[0] >= 70 else 'C 64-70'
        tiers[t] += 1; tops.append(best[0])
print('T=64 top1 tiers:', dict(tiers), 'total', len(tops))
# how many have a second eligible item >= 64
two = 0
for c in chests:
    sc = sorted([score(i, p) for i, p, cnt in c['items']], reverse=True)
    if len(sc) >= 2 and sc[0] >= 64 and sc[1] >= 64: two += 1
print('chests with >=2 items scoring >=64:', two)
