# -*- coding: utf-8 -*-
"""Build data/places.js from content/places.json."""
import os, json

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
src = os.path.join(ROOT, 'content', 'places.json')
out = os.path.join(ROOT, 'data', 'places.js')

with open(src, encoding='utf-8') as f:
    data = json.load(f)
places = data.get('places', [])
for p in places:
    p['x'] = int(p['x']); p['y'] = int(p['y'])
    assert p.get('en') and p.get('zh'), p
payload = {'places': places}
js = 'window.GUIDE_PLACES=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';\n'
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(js)
print('places.js: %d places, %d bytes' % (len(places), len(js.encode('utf-8'))))
