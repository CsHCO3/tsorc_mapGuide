"""自检脚本：确认工具链、数据源、修正清单都可用，新接手的人先跑这个。"""
import os, sys, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image
import render_event_map as R

ok = True
def check(label, cond, extra=''):
    global ok
    print(('[ OK ] ' if cond else '[FAIL] ') + label + (('  ->  ' + str(extra)) if extra != '' else ''))
    if not cond:
        ok = False

print('=== 1. 上游数据源 ===')
check('mod 仓库目录', os.path.isdir(R.REPO), R.REPO)
check('事件 JSON', os.path.isfile(R.EVENTS), R.EVENTS)
check('坐标覆盖表', os.path.isfile(R.OVERR))
check('中文名表', os.path.isfile(R.HJSON))
check('底图 PNG', os.path.isfile(R.MAP_PNG), R.MAP_PNG)
check('中文字体', os.path.isfile(R.FONT), R.FONT)

print('=== 2. 底图尺寸（1px = 1 格）===')
im = Image.open(R.MAP_PNG)
check('尺寸 8400x2400', im.size == (8400, 2400), im.size)

print('=== 3. JSON 可解析 ===')
for p in (R.EVENTS, R.OVERR, R.OVRFILE):
    try:
        json.load(open(p, encoding='utf-8'))
        check(os.path.basename(p), True)
    except Exception as e:
        check(os.path.basename(p), False, e)

print('=== 4. 修正清单字段 ===')
ov = json.load(open(R.OVRFILE, encoding='utf-8'))
for k in ['era_terms','era_overrides','era_overrides_pos','delete_npcs','delete_positions','keep_positions','manual_circles','name_overrides','color_overrides']:
    check('字段 ' + k, k in ov)

print('=== 5. dry run 快速清单 ===')
env = os.environ.copy()
env['PYTHONIOENCODING'] = 'utf-8'
r = subprocess.run([sys.executable, os.path.join(HERE, 'render_event_map.py'), '--all', '--dry', '--dump'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
lines = [l for l in r.stdout.splitlines() if l.startswith('  ') and 'era=' in l]
check('退出码 0', r.returncode == 0, r.stderr[-300:])
check('圈数 >= 60', len(lines) >= 60, len(lines))
unknown = [l.strip() for l in lines if 'era=Unknown' in l]
ov = json.load(open(R.OVRFILE, encoding='utf-8'))
declared = set((m['x'], m['y']) for m in ov.get('manual_circles', []) if m.get('era') == 'Unknown')
declared |= set((m['x'], m['y']) for m in ov.get('era_overrides_pos', []) if m.get('era') == 'Unknown')
stray = []
for l in unknown:
    import re as _re
    mm = _re.search(r'(\d+)\s+(\d+)\s+r=', l)
    if mm and (int(mm.group(1)), int(mm.group(2))) not in declared:
        stray.append(l)
check('阶段未知圈均已在清单中声明', not stray, stray)
print('  阶段未知圈:', len(unknown), unknown)
print('  圈数:', len(lines))

print()
print('SELFTEST ' + ('PASS' if ok else 'FAIL'))
sys.exit(0 if ok else 1)