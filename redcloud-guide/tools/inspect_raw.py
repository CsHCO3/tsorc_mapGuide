import json, os, re
from collections import Counter
base = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(base, 'chests_raw.json'), encoding='utf-8'))
chests = d['chests']
neg = []
names_nonempty = []
for i, c in enumerate(chests):
    if c['name']:
        names_nonempty.append((i, c['x'], c['y'], c['name'], len(c['items'])))
    for it in c['items']:
        if it[0] < 0:
            neg.append((i, c['x'], c['y'], tuple(it), len(c['items'])))
print('negative entries:')
for n in neg: print('  ', n)
print('non-empty chest names:', len(names_nonempty))
for n in names_nonempty[:20]: print('  ', n)
cnt = Counter(len(c['items']) for c in chests)
print('item count per chest histogram:', sorted(cnt.items()))
# chests with >= 5 items
many = sorted([c for c in chests if len(c['items']) >= 6], key=lambda c: -len(c['items']))
print('chests with >=6 items:', len(many))
for c in many[:8]:
    print(' ', c['x'], c['y'], 'items=', len(c['items']), c['items'][:12])
