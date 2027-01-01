import json, os, re
from collections import Counter, defaultdict
base = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(os.path.dirname(base))
TM = os.environ.get('REDCLOUD_TERRAMAP') or os.path.join(WS, 'external', 'TerraMap')
SRC = os.path.join(TM, 'src')
d = json.load(open(os.path.join(base, 'chests_raw.json'), encoding='utf-8'))
# item names from TerraMap items.ts
txt = open(os.path.join(SRC, 'items.ts'), encoding='utf-8').read()
names = {int(m.group(2)): m.group(1) for m in re.finditer(r'\{\s*name:\s*"((?:[^"\\]|\\.)*)",\s*id:\s*(\d+)', txt)}
chests = d['chests']
print('--- chests containing negative ids:')
for c in chests:
    if any(it[0] < 0 for it in c['items']):
        desc = [f"{names.get(i, i)} x{cnt}" + (f" [p{p}]" if p else "") for i, p, cnt in c['items']]
        print(f"  ({c['x']},{c['y']}) n={len(c['items'])}: " + '; '.join(desc))
# high value-ish: list distinct items excluding common consumables/materials
common = set()
agg = Counter()
stack_agg = Counter()
for c in chests:
    for i, p, cnt in c['items']:
        agg[i] += 1; stack_agg[i] += cnt
print('--- distinct items:', len(agg))
# print items with <= 60 occurrences as "rare-ish" names (limit 200)
rare = [(i, n) for i, n in agg.items() if n <= 40 and not str(i).startswith('-')]
print('rare-ish (<=40 chests) count:', len(rare))
for i, n in sorted(rare, key=lambda t: -agg[t[0]])[:120]:
    print(f"  {names.get(i, '?'+str(i))}  chests={n} total={stack_agg[i]} prefixes={sorted({p for c in chests for (ii,p,cnt) in c['items'] if ii==i})}")
