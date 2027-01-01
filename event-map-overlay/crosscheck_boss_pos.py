import re, os, sys, json, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render_event_map as R
w = open(os.path.join(R.REPO, 'tsorcRevampWorld.cs'), encoding='utf-8').read()
tables = {}
for dn, era in [('PreHardmodeBossIDs','PreHardmode'),('HardmodeBossIDs','Hardmode'),('SHMBossIDs','SuperHardmode')]:
    i = w.index(dn + ' = new Dictionary<int, Vector2>')
    body = w[i:w.index('};', i)]
    for m in re.finditer(r'\{[^\{\}]*?new Vector2\(\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*\)[^\{\}]*?\}', body):
        nm = re.search(r'(?:NPCType<([A-Za-z0-9_.]+)>\(\)|NPCID\.([A-Za-z0-9_]+))', m.group(0))
        if not nm: continue
        key = nm.group(1).split('.')[-1] if nm.group(1) else nm.group(2)
        x, y = float(m.group(1)), float(m.group(2))
        fy = y + (400 if y >= 1791 else 200)
        tables.setdefault(key, []).append((era, x, fy))
env = os.environ.copy(); env['PYTHONIOENCODING']='utf-8'
r = subprocess.run([sys.executable, os.path.join(HERE, 'render_event_map.py'), '--all','--dry','--dump'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
items = []
for l in r.stdout.splitlines():
    m = re.match(r'^\s{2}(.+?)\s{2,}(\d+)\s+(\d+)\s+r=(\d+)\s+era=(\S+)', l)
    if m: items.append((m.group(1).strip(), int(m.group(2)), int(m.group(3)), m.group(5)))
zh = R.load_zh_names()
print('boss 表里的怪 (%d):' % len(tables))
for k, v in sorted(tables.items()):
    print('   %-22s %s' % (k, ', '.join('%s@(%d,%d)' % t for t in v)))
print()
print('--- 图上圈与 boss 表匹配情况 ---')
for name, x, y, era in sorted(items, key=lambda z: z[1]):
    best = None
    for k, v in tables.items():
        for (era_t, bx, by) in v:
            d = math.hypot(x-bx, y-by)
            if best is None or d < best[0]: best = (d, k, era_t, bx, by)
    if best and best[0] <= 220:
        flag = 'OK ' if best[2] == era else '!! '
        print('   %s %-22s %6d %6d 图=%-14s 表=%-14s %-22s 距离=%.0f' % (flag, name, x, y, era, best[2], best[1], best[0]))