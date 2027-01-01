import json, os, re, subprocess, time, urllib.parse
from collections import Counter
OUT = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(OUT, 'chests_raw.json'), encoding='utf-8'))
ids = sorted({it[0] for c in d['chests'] for it in c['items'] if it[0] > 0})
wiki = {}
CH = 200
for i in range(0, len(ids), CH):
    chunk = ids[i:i+CH]
    where = 'itemid IN (' + ','.join(map(str, chunk)) + ')'
    q = ('https://terraria.wiki.gg/api.php?action=cargoquery&format=json&tables=Items'
         '&fields=itemid,name,type,rare,sell&limit=500&where=' + urllib.parse.quote(where))
    ok = False
    for attempt in range(4):
        p = subprocess.run(['curl.exe', '-s', '--max-time', '40', '-A', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36', q], capture_output=True)
        try:
            j = json.loads(p.stdout.decode('utf-8', 'replace'))
            rows = j.get('cargoquery')
            if rows is not None:
                ok = True; break
        except Exception as e:
            pass
        time.sleep(4 * (attempt + 1))
    if not ok:
        print('chunk failed', i, p.stdout[:200]); continue
    print('chunk', i, '->', len(rows))
    for row in rows:
        t = row['title']
        iid = int(t['itemid'])
        sell = 0
        m = re.search(r'data-sort-value="(-?\d+)"', t.get('sell', '') or '')
        if m: sell = int(m.group(1))
        wiki[iid] = {'name': t.get('name'), 'type': [x.strip() for x in (t.get('type') or '').split('^') if x.strip()], 'rare': int(t.get('rare') or 0), 'sell': sell}
    time.sleep(1.5)
missing = [i for i in ids if i not in wiki]
print('resolved', len(wiki), 'missing', len(missing), missing[:20])
json.dump(wiki, open(os.path.join(OUT, 'items_wiki.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
tc = Counter()
for v in wiki.values():
    for x in v['type']: tc[x] += 1
print('type distribution:', tc.most_common(45))
rc = Counter(v['rare'] for v in wiki.values())
print('rare distribution:', sorted(rc.items()))
