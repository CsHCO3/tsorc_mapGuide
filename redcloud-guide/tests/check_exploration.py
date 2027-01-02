"""Run with Python, Playwright and Chromium. No network or game files needed.

python redcloud-guide/tests/check_exploration.py
python redcloud-guide/tests/check_exploration.py --source
"""

import argparse
import mimetypes
import shutil
import struct
import tempfile
import zlib
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'http://localhost/'
DETAIL = '#details'
SEARCH = '#searchInput'


def serve(route):
    """Route only checked-in guide resources. Never start or contact a server."""
    request = route.request
    path = (ROOT / urlsplit(request.url).path.lstrip('/')).resolve()
    if not request.url.startswith(ORIGIN) or ROOT not in path.parents or not path.is_file():
        return route.abort()
    route.fulfill(path=path, content_type=mimetypes.guess_type(path)[0])


def opened(page):
    return page.evaluate('__guide.getExploration()')


def revealed(page, x, y):
    return page.evaluate('([x,y]) => __guide.isRevealed(x,y)', [x, y])


def reset_to_spawn(page):
    page.click('#hideAll')
    page.click('#blankSpawn')


def settled(page):
    page.wait_for_function('window.__guide && __guide.basemapReady()')
    page.evaluate('() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))')


def verify_coverage(page):
    result = page.evaluate("""() => {
      const atlas = GUIDE_ATLAS, marks = atlas.encounters;
      const ringsOf = r => r.enclaves && r.enclaves.length ? [r.poly].concat(r.enclaves) : [r.poly];
      const paths = atlas.regions.map(r => {
        const p = new Path2D();
        ringsOf(r).forEach(ring => {
          ring.forEach(([x,y], i) => i ? p.lineTo(x,y) : p.moveTo(x,y));
          p.closePath();
        });
        return p;
      });
      const c = document.createElement('canvas').getContext('2d');
      const locations = [...GUIDE_PLACES.places, ...atlas.places.filter(p => p.extra)];
      const items = {
        encounters: marks, chests: GUIDE_CHESTS.chests, stands: GUIDE_STANDS.stands,
        embers: Object.values(GUIDE_SECRETS.embers).flat(),
        skulls: GUIDE_SECRETS.soulSkulls.concat(GUIDE_SECRETS.hanging),
        teleporters: GUIDE_ROUTES.tele.map(([x,y]) => ({x,y})),
        places: locations
      };
      const bad = Object.values(items).flat().filter(p => paths.filter(path =>
        c.isPointInPath(path, p.x, p.y)).length !== 1);
      const anchors = atlas.regions.every(r => c.isPointInPath(paths[r.id], ...r.pin));
      const same = GUIDE_BOSSES.bosses.every(b => marks.some(p =>
        p.k === b.k && p.x === b.x && p.y === b.y));
      const classes = marks.every(p => !!p.route === ['field','boss'].includes(p.role));
      const phaseCounts = {};
      atlas.regions.forEach(r => { phaseCounts[r.era] = (phaseCounts[r.era] || 0) + 1; });
      const areaRules = atlas.regions.find(r => r.id === 11).era === 'PreHardmode' &&
        atlas.order.indexOf(11) < atlas.order.indexOf(9) &&
        c.isPointInPath(paths[11], 6000, 2340) && !c.isPointInPath(paths[11], 6300, 2340) &&
        c.isPointInPath(paths[10], 6728, 2264) && !c.isPointInPath(paths[10], 6000, 2340);
      return {bad: bad.map(p => [p.x,p.y]), anchors, same, classes, areaRules, phaseCounts,
        count: Object.fromEntries(Object.entries(items).map(([k,v]) => [k,v.length]))};
    }""")
    assert not result['bad'] and all(result[k] for k in ['anchors', 'same', 'classes', 'areaRules']), result
    assert result['phaseCounts'] == {'PreHardmode': 14, 'Hardmode': 18, 'SuperHardmode': 19}, result
    print('PASS coverage and original coordinates', result['count'], flush=True)


def query(page, text):
    page.fill(SEARCH, text)
    page.wait_for_function('q => __guide.state.search.q === q', arg=text)
    return page.evaluate("__guide.state.search.rows.map(r => [r.kind, r.title])")


def select(page, text, expected):
    page.fill(SEARCH, text)
    page.press(SEARCH, 'Enter')
    name = page.evaluate('__guide.state.selected?.ref.n')
    assert name == expected, (text, expected, name)
    return page.locator(DETAIL).inner_text()


def shot_pixels(page, kind):
    return page.evaluate("""kind => {
      const result = __guide._renderExportCanvas(kind);
      if (!result.canvas) throw new Error(result.summary.error);
      const g = result.canvas.getContext('2d');
      const rgb = (x,y) => Array.from(g.getImageData(x,y,1,1).data);
      return {spawn:rgb(4919,1020), ice:rgb(8174,1066), summary:result.summary};
    }""", kind)


def add_map_run(runs, cls, count):
    if count <= 0:
        return
    if runs and runs[-1][0] == cls:
        runs[-1] = (cls, runs[-1][1] + count)
    else:
        runs.append((cls, count))


def varint7(value):
    out = bytearray()
    while True:
        b = value & 0x7f
        value >>= 7
        out.append(b | 0x80 if value else b)
        if not value:
            return bytes(out)


def synthetic_map(rects, width=8400, height=2400, name='Synthetic World'):
    """Build a minimal Terraria .map whose revealed tiles are the given rectangles."""
    runs = []
    for y in range(height):
        spans = sorted((max(0, x0), min(width, x1)) for x0, y0, x1, y1 in rects if y0 <= y < y1)
        spans = [(a, b) for a, b in spans if a < b]
        merged = []
        for a, b in spans:
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], b))
            else:
                merged.append((a, b))
        x = 0
        for a, b in merged:
            add_map_run(runs, 0, a - x)
            add_map_run(runs, 4, b - a)
            x = b
        add_map_run(runs, 0, width - x)
    stream = bytearray()
    for cls, count in runs:
        while count > 0:
            n = min(count, 65536)
            stream += bytes([0x80 | (cls << 1)]) + struct.pack('<H', n - 1)
            count -= n
    deflater = zlib.compressobj(level=9, wbits=-15)
    payload = deflater.compress(bytes(stream)) + deflater.flush()
    name_bytes = name.encode('utf-8')
    return (struct.pack('<i', 279) + b'relogic' + bytes([1]) + struct.pack('<I', 2) +
            struct.pack('<Q', 0) + varint7(len(name_bytes)) + name_bytes +
            struct.pack('<iii', 123456, height, width) + struct.pack('<hhhhhh', 2, 2, 1, 1, 1, 1) +
            bytes([0, 0]) + payload)


def confirm_dialog(page, accept):
    seen = []
    def handler(dialog):
        seen.append(dialog.message)
        dialog.accept() if accept else dialog.dismiss()
    page.once('dialog', handler)
    return seen


def upload_map(page, name, data):
    page.set_input_files('#importMapFile', files=[
        {'name': name, 'mimeType': 'application/octet-stream', 'buffer': data}])


def test_map_import(page):
    before = opened(page)
    assert revealed(page, 8174, 1066) and not revealed(page, 3720, 770)
    assert '覆盖' in page.locator('#importMap').text_content()
    data = synthetic_map([(3600, 700, 4000, 1400)])
    # Cancelling the confirmation keeps everything unchanged.
    seen = confirm_dialog(page, False)
    upload_map(page, 'synthetic.map', data)
    page.wait_for_function("document.getElementById('toast').textContent.includes('已取消')")
    assert seen and '覆盖' in seen[0], seen
    assert page.evaluate('__guide.getImportedMap()') is None and opened(page) == before
    # A different world size is rejected with its own message.
    upload_map(page, 'small.map', synthetic_map([], width=4200, height=1200))
    page.wait_for_function("document.getElementById('toast').textContent.includes('世界尺寸不匹配')")
    assert page.evaluate('__guide.getImportedMap()') is None and opened(page) == before
    # A bogus file is rejected as well.
    upload_map(page, 'not.map', b'x' * 64)
    page.wait_for_function("document.getElementById('toast').textContent.includes('不是有效的')")
    assert page.evaluate('__guide.getImportedMap()') is None and opened(page) == before
    # Accepting replaces the previous progress instead of merging it.
    seen = confirm_dialog(page, True)
    upload_map(page, 'synthetic.map', data)
    page.wait_for_function('__guide.getImportedMap() !== null')
    expected = page.evaluate("""() => GUIDE_ATLAS.regions.filter(r => {
      const [x, y] = r.pin;
      return x >= 3600 && x < 4000 && y >= 700 && y < 1400;
    }).length""")
    imported = page.evaluate('__guide.getImportedMap()')
    assert seen and '覆盖' in seen[0] and 'Synthetic World' in seen[0], seen
    assert '可达格' in seen[0] and '19,302,400' in seen[0] and '40 格' in seen[0], seen
    assert imported['fileName'] == 'synthetic.map' and imported['worldName'] == 'Synthetic World'
    assert imported['width'] == 8400 and imported['height'] == 2400 and imported['cell'] == 1
    assert imported['revealedTiles'] == 400 * 700 and imported['totalTiles'] == 8320 * 2320
    assert imported['regions'] == expected and expected > 0, imported
    assert abs(imported['percent'] - 1.45) < 1e-9, imported
    state = opened(page)
    assert state['count'] == expected and not state['full'] and not state['painted'], state
    assert revealed(page, 3720, 770) and revealed(page, 3900, 1338)
    assert not revealed(page, 4919, 1073) and not revealed(page, 8174, 1066)
    help = page.locator('#exploreHelp').inner_text()
    assert '已载入' not in help and '覆盖' not in help, help
    assert '覆盖' in page.locator('#toast').text_content()
    # Undo restores the pre-import state including the region catalogue.
    page.click('#undoReveal')
    assert page.evaluate('__guide.getImportedMap()') is None
    assert opened(page) == before and revealed(page, 8174, 1066) and not revealed(page, 3720, 770)
    # Import again and check persistence, then clear it with hide-all + reveal-spawn.
    seen = confirm_dialog(page, True)
    upload_map(page, 'synthetic.map', data)
    page.wait_for_function('__guide.getImportedMap() !== null')
    page.reload()
    settled(page)
    assert page.evaluate('__guide.getImportedMap().fileName') == 'synthetic.map'
    assert opened(page)['count'] == expected
    assert revealed(page, 3720, 770) and not revealed(page, 8174, 1066)
    reset_to_spawn(page)
    assert page.evaluate('__guide.getImportedMap()') is None
    assert not revealed(page, 3720, 770) and revealed(page, 4919, 1073)
    page.reload()
    settled(page)
    assert page.evaluate('__guide.getImportedMap()') is None
    print('PASS .map import confirmation, overwrite, undo, persistence and reset', flush=True)


def verify_titles(page, english=False):
    # Capture the actual text sent to the PNG canvas, including routes above pins.
    title = 'Dawnborn' if english else '黎明之子'
    names = ['The Hunter', 'The Sorrow', 'The Rage'] if english else [
        '茂林飞鸟—「猎手」', '寒霜飞鸟—「悲伤」', '熔火飞鸟—「愤怒」']
    for q in ('黎明之子', 'Dawnborn'):
        rows = query(page, q)
        assert len(rows) == 3 and {r[1].rstrip('*') for r in rows} == set(names), rows
        assert page.locator('#searchResults').inner_text().count(title) == 3
    for name in names:
        body = select(page, name, name)
        assert page.locator('#details .dt-title .byname').inner_text() == title
        assert 'undefined' not in body and '称号出自' not in body
    for en, zh, nickname in [('Skeletron', '骷髅王', '囊得过分'), ('The Machine', '旧日机械支配者', '头尖尖的')]:
        query(page, en)
        label = page.locator('#searchResults').inner_text()
        assert (nickname in label) == (not english), label[:130]
        body = select(page, en, en if english else zh)
        assert (nickname in body) == (not english)
        if english:
            assert 'ezfic' not in body and not page.locator('#details .byname').count()
            assert not query(page, nickname)
    page.click('#searchClear')
    lines = page.evaluate("""() => {
      const proto = CanvasRenderingContext2D.prototype, fn = proto.fillText, labels = [];
      proto.fillText = function(text, ...pos) {
        if (this.canvas.width === 8400) labels.push(String(text));
        return fn.call(this, text, ...pos);
      };
      try { __guide._renderExportCanvas('flow'); } finally { proto.fillText = fn; }
      return labels.filter(line => /Dawnborn|黎明之子|囊得过分|头尖尖的|ezfic/.test(line));
    }""")
    assert sum(title in x for x in lines) == 3, lines
    assert len(lines) == (3 if english else 5), lines
    print('PASS title search, detail cards and PNG labels', lines, flush=True)


def test_search_sort(page):
    assert page.locator('#searchSort').get_attribute('aria-pressed') == 'false'
    page.evaluate("() => { __guide.state.clickPos = null; __guide.state.selected = null; }")
    page.click('#searchSort')
    assert page.locator('#searchSort').get_attribute('aria-pressed') == 'true'
    assert page.evaluate("localStorage.getItem('redcloud-search-sort-v1')") == 'distance'
    assert '当前坐标' in page.locator('#toast').text_content()
    rows = query(page, '余烬')
    assert len(rows) == 71
    assert page.locator('#searchResults .sr-notice').inner_text().startswith('尚未设置当前坐标')
    view = page.evaluate("__guide.state.search.view.map(r => r.title)")
    assert view == [r[1] for r in rows]
    page.click('#searchClear')
    # Set the current position by clicking the map, then search again.
    page.evaluate("() => { __guide.cam.zoom = 0.8; __guide.cam.x = 5000; __guide.cam.y = 1100; }")
    box = page.locator('#map').bounding_box()
    page.mouse.click(box['x'] + box['width'] * .5, box['y'] + box['height'] * .5)
    origin = page.evaluate('__guide.state.clickPos')
    assert origin and abs(origin['x'] - 5000) <= 2 and abs(origin['y'] - 1100) <= 2, origin
    query(page, '余烬')
    view = page.evaluate("__guide.state.search.view.map(r => [r._dist, r.title, r.sub])")
    assert len(view) == 71
    dists = [v[0] for v in view]
    assert all(dists[i - 1] <= dists[i] + 1e-9 for i in range(1, len(dists))), dists[:8]
    assert all(v[2].startswith('距 ') for v in view)
    assert page.locator('#searchResults .sr-group').first.inner_text() == \
        '按与当前坐标 (%d, %d) 的距离由近到远排序' % (origin['x'], origin['y'])
    # Enter activates the first sorted row, not the first relevance row.
    page.press(SEARCH, 'Enter')
    assert page.evaluate("() => { const v = __guide.state.search.view[0], s = __guide.state.selected;"
                         " return !!(v && s && v.ref === s.ref); }")
    # The Water Bolt is an ordinary treasure row (chest), with no extra-hint layer.
    page.click('#searchClear')
    page.fill(SEARCH, '水矢')
    page.wait_for_function("__guide.state.search.q === '水矢'")
    rows = page.evaluate("__guide.state.search.rows.map(r => ({kind:r.kind, title:r.title, cid:r.cid}))")
    chest_idx = [i for i, r in enumerate(rows) if r['kind'] == 'chest' and '水矢' in r['title']]
    assert chest_idx, rows[:10]
    view_idx = page.evaluate("""cid => __guide.state.search.view.findIndex(r => r.cid === cid)""",
                             rows[chest_idx[0]]['cid'])
    assert view_idx >= 0
    page.click('#searchResults .sr-item[data-idx="%d"]' % view_idx)
    assert page.evaluate('__guide.state.selected.kind') == 'chest'
    assert '水矢' in page.locator(DETAIL).inner_text()
    # Turn sorting off and make sure the preference is saved.
    page.click('#searchClear')
    page.click('#searchSort')
    assert page.locator('#searchSort').get_attribute('aria-pressed') == 'false'
    assert page.evaluate("localStorage.getItem('redcloud-search-sort-v1')") == 'relevance'
    # Restore the flow view used by the remaining checks.
    page.click('#viewMode button[data-mode="flow"]')
    print('PASS search distance sorting and Water Bolt as a normal treasure', flush=True)


def test_desktop(page, out):
    verify_coverage(page)
    assert page.locator('#nearPanel, #showSpoilers, #spoilerList, #spawnOnly').count() == 0
    assert page.locator('#legend').count() == 0 and '拖动平移' not in page.locator('#sidebar').inner_text()
    logo = page.evaluate("() => { const e = document.getElementById('brandLogo'); return e && [e.complete, e.naturalWidth, e.naturalHeight]; }")
    assert logo == [True, 252, 164], logo
    assert page.locator('#layersBody [data-key="regions"], #layersBody [data-key="places"]').count() == 0
    assert page.locator('#zoneDirectory #zoneOptions input[data-key="regions"]').count() == 1
    assert page.locator('#importHint').count() == 0
    title = page.locator('#importMap').get_attribute('title') or ''
    assert 'My Games' in title and 'tModLoader' in title, title
    boxes = page.evaluate("""() => {
      const box = id => { const b = document.getElementById(id).getBoundingClientRect();
        return {x:b.x, y:b.y, r:b.right, w:b.width, h:b.height}; };
      return {stage:box('stage'), tools:box('stageTools'), area:box('areaDock'), explore:box('exploreDock')};
    }""")
    assert boxes['area']['w'] > 0 and boxes['explore']['w'] > 0, boxes
    assert boxes['area']['x'] < boxes['explore']['x'], boxes
    assert abs(boxes['area']['y'] - boxes['explore']['y']) < 2, boxes
    assert boxes['explore']['r'] <= boxes['stage']['r'] + 1, boxes
    assert boxes['area']['r'] <= boxes['explore']['x'] + 6, boxes
    assert page.evaluate("typeof GUIDE_HINTS === 'undefined' && !('hints' in __guide.layers)")
    assert page.locator('#areaList [data-z]').count() == 51
    assert page.locator('#zoneGrid [data-z]').count() == 51
    assert page.evaluate('__guide.layers.regions === false && __guide.layers.places === false && __guide.layers.zoneFill === false')
    vm = [page.locator('#viewMode button[data-mode="%s"]' % m).text_content().strip()
          for m in ('treasure', 'mats', 'tele', 'flow')]
    assert vm == ['宝藏', '材料', '传送机', '战斗'], vm
    exports = [page.locator(s).text_content().strip() for s in ('#shotFlow', '#shotFlowTele', '#shotCombo')]
    assert exports == ['↓ 战斗', '↓ 战斗＋传送机', '↓ 宝藏＋材料'], exports
    assert opened(page) == dict(full=False, count=1, painted=False, spoilers=False, pairs=0, bosses=0)
    assert revealed(page, 4919, 1073) and not revealed(page, 4966, 1082)
    assert not revealed(page, 3900, 1338)
    assert not query(page, '掉落:') and not query(page, 'boss') and not query(page, 'Dawnborn')
    page.click('#searchClear')
    if out:
        page.screenshot(path=out / 'start-zh.png')
    black = [3, 5, 7, 255]
    for kind in ['flow', 'flowtele', 'combo']:
        pixels = shot_pixels(page, kind)
        assert pixels['ice'] == black and pixels['spawn'] != black, pixels
        assert pixels['summary']['width'] == 8400 and pixels['summary']['height'] == 2400
    assert page.evaluate("""() => {
      const m = document.getElementById('minimap');
      const c = m.getContext('2d');
      return c.getImageData(m.width*.96,m.height*.5,1,1).data[0] < 18;
    }""")
    print('PASS spawn-only, fogged minimap, search and three PNG renderers', flush=True)
    for button, panel in [('exploreToggle','exploreBody'), ('layersToggle','layersBody'),
                          ('sideRail','sidebar')]:
        target = page.locator('#' + panel)
        toggle = page.locator('#' + button)
        initial = target.is_visible()
        for i in range(4):
            toggle.click()
            assert toggle.is_visible() and target.is_visible() == (initial if i % 2 else not initial), button
            assert toggle.get_attribute('aria-expanded') == str(target.is_visible()).lower()
    print('PASS exploration, layers and sidebar controls twice each', flush=True)
    page.click('#areaList [data-z="1"]')
    assert revealed(page, 3720, 770) and not revealed(page, 3900, 1338)
    page.click('#zoneListBtn')
    page.click('#zoneGrid [data-z="42"]')
    assert revealed(page, 3900, 1338) and not revealed(page, 4139, 1123)
    assert not revealed(page, 8174, 1066)
    assert '主线' in select(page, 'Vessel of Souls', '灵魂容器')
    page.click('#areaList [data-z="5"]')
    assert not revealed(page, 5376, 920) and revealed(page, 5422, 1125)
    page.click('#areaList [data-z="50"]')
    assert revealed(page, 5376, 920)
    body = select(page, 'Old One\'s Army', '撒旦军团')
    assert all(label in body for label in ('肉前', '一王后', '石后', '奥里德')) and '乌拉席露' not in body
    assert '主线' not in body and '支线' not in body
    assert not any('撒旦军团' in row[1] for row in query(page, 'boss'))
    page.click('#searchClear')
    page.reload()
    settled(page)
    assert opened(page)['count'] == 5 and not opened(page)['full']
    assert not opened(page)['spoilers']
    print('PASS independent mountain/temple, Orid vs Oolacile, event tiers and reload', flush=True)
    assert not revealed(page, 288, 227)
    page.click('#hideAll')
    assert page.locator('#blankState').is_visible() and not revealed(page, 4919, 1073)
    assert shot_pixels(page, 'flow')['spawn'] == black
    assert opened(page)['bosses'] == 0 and not query(page, '余烬')
    page.click('#searchClear')
    page.click('#undoReveal')
    assert opened(page)['count'] == 5
    reset_to_spawn(page)
    page.wait_for_timeout(570)
    page.click('#drawMode')
    box = page.locator('#map').bounding_box()
    x, y = box['x'] + box['width'] * .48, box['y'] + box['height'] * .19
    point = page.evaluate("""([x,y]) => {
        const cam=__guide.cam, s=__guide.getView().stage;
        return [cam.x+(x-s.x-s.width/2)/cam.zoom,cam.y+(y-s.y-s.height/2)/cam.zoom];
    }""", [x,y])
    assert not revealed(page, *point)
    page.mouse.click(x, y)
    assert revealed(page, *point)
    page.click('#brushUndo')
    assert not revealed(page, *point)
    page.mouse.move(x-130, y)
    page.mouse.down()
    page.mouse.move(x+130, y, steps=8)
    page.mouse.up()
    assert revealed(page, *point) and opened(page)['painted']
    page.click('#brushDone')
    page.reload()
    settled(page)
    assert revealed(page, *point)
    page.click('#showAll')
    assert opened(page)['full'] and opened(page)['pairs'] == 45
    page.click('#showAll')
    assert not opened(page)['full'] and revealed(page, *point) and not revealed(page, 8174, 1066)
    reset_to_spawn(page)
    assert not revealed(page, *point)
    print('PASS hide, undo, reset, brush tap + stroke, persistence and full preview', flush=True)
    assert query(page, '枯萎')[0][0] == 'revealPin'
    assert '8174' not in page.locator('#searchResults').inner_text() and not revealed(page, 8174, 1066)
    page.press(SEARCH, 'Enter')
    assert revealed(page, 8174, 1066) and not revealed(page, 7737, 1746)
    assert '神之虫群*' in page.locator(DETAIL).inner_text()
    assert '肉后' in page.locator(DETAIL).inner_text() and '卓后' in page.locator(DETAIL).inner_text()
    page.click('#showAll')
    assert opened(page)['bosses'] == 87
    assert '堕渊瑞德' in select(page, 'Dark Cloud', '堕渊瑞德')
    verify_titles(page)
    for q in ('原初扎伊尔', 'Prime Gwyn', '送葬者', '扶柩者', '阿劳丁', 'Tariq', 'Pallbearers',
              'Absolute Death', 'TrueDeath', '绝对死神', 'Ornstein'):
        assert not query(page, q), q
    for old, new in [('石巨人','被遗忘的石巨人'),('巫师王','米赫兰—自我放逐者'),('亚尔特留斯','哈利德'),
                     ('水之恶魔','克拉肯'), ('葛温','扎伊尔——初晓帝王'),('世纪之花','苍翠君王'),
                     ('ezfic','骷髅王'), ('Black Ninja','暗黑忍者'),('苍翠君王*','苍翠君王'),
                     ('墓王尼特','冢王奥斯里克'),('火焰恶魔马瑞丽斯','莱伊拉'),('无鳞冰龙希斯','瓦拉克—不眠的学者'),
                     ('火凤凰','熔火飞鸟—「愤怒」'),('沙漠巨鹫','茂林飞鸟—「猎手」'),('寒水之鹰','寒霜飞鸟—「悲伤」'),
                     ('机械旧日支配者','旧日机械支配者')]:
        body = select(page, old, new)
        if old not in ('石巨人','ezfic','Black Ninja','苍翠君王*'):
            assert old not in body.replace('世纪之花面具', '') and new + '*' in body, (old, body[:300])
        if old == '水之恶魔':
            assert '克拉肯领域' in body
        if old == 'ezfic':
            assert '囊得过分' in body and '骷髅王*' not in body
        if old == '石巨人':
            assert all(x not in body for x in ('送葬者','塔里克','阿劳丁','Pallbearers','Ornstein'))
        if old == 'Black Ninja':
            assert '入侵者' in body and '主线' not in body and '支线' not in body
    for term, count in [('苍白余烬',32),('Radiant Ember',25),('星界余烬',14),('余烬',71)]:
        rows = query(page, term)
        assert len(rows) == count and all(row[0] == 'ember' for row in rows), term
    assert query(page, '掉落:哈利德之戒')
    assert query(page, 'drop:Ring of Artorias')
    page.click('#searchClear')
    assert len(query(page, '主线')) == 20
    page.click('#searchClear')
    assert not query(page, '送葬者') and not query(page, '原初扎伊尔')
    page.click('#searchClear')
    test_search_sort(page)
    page.click('#zoneListBtn')
    page.locator('#zoneDirectory').wait_for(state='visible')
    opts = page.locator('#zoneOptions').inner_text()
    assert all(s in opts for s in ('地理标注', '探索分区', '地名水印', '地名不透明度', '标记与资料说明')), opts
    assert page.evaluate('__guide.layers.regions') is False
    assert page.evaluate('__guide.layers.places') is False
    # Area colors are a sub-option that only appears once areas are enabled.
    assert page.locator('#zoneOptions input[data-key="zoneFill"]').count() == 0 or not page.locator('#zoneOptions input[data-key="zoneFill"]').is_visible()
    page.click('#zoneOptions input[data-key="regions"]')
    assert page.evaluate('__guide.layers.regions') is True
    page.click('#zoneOptions input[data-key="zoneFill"]')
    assert page.evaluate('__guide.layers.zoneFill') is True
    page.click('#zoneOptions input[data-key="zoneFill"]')
    assert page.evaluate('__guide.layers.zoneFill') is False
    page.click('#zoneOptions input[data-key="regions"]')
    assert page.evaluate('__guide.layers.regions') is False
    places = page.evaluate('__guide.layers.places')
    page.click('#zoneOptions input[data-key="places"]')
    assert page.evaluate('__guide.layers.places') is (not places)
    page.click('#zoneOptions input[data-key="places"]')
    assert page.evaluate('__guide.layers.places') is places
    page.locator('#zoneOptions #placeAlpha').evaluate("el => { el.value = '55'; el.dispatchEvent(new Event('input', { bubbles: true })); }")
    assert page.locator('#zoneOptions #placeAlphaVal').inner_text() == '55%'
    page.click('#zoneClose')
    # Clicking a phase shows areas; clicking the same phase again cancels the filter.
    page.click('#phaseBtns button[data-phase="PreHardmode"]')
    assert page.evaluate('__guide.layers.regions') is True
    assert page.locator('#phaseBtns button[data-phase="PreHardmode"]').get_attribute('aria-pressed') == 'true'
    page.click('#phaseBtns button[data-phase="PreHardmode"]')
    assert page.evaluate('__guide.layers.regions') is False
    assert page.locator('#phaseBtns button[aria-pressed="true"]').count() == 0
    page.click('#bossOnly')
    data = shot_pixels(page, 'flow')
    assert data['summary']['hits']['boss:circle'] == 58, data
    page.click('#bossOnly')
    data = shot_pixels(page, 'flowtele')
    assert data['ice'] != black and data['summary']['hits']['boss:circle'] == 87
    assert data['summary']['placeLabels'] == 67
    print('PASS encounters, names, routes, aliases, all 71 embers, full PNG', flush=True)
    page.click('#shotFlowTele')
    page.locator('#shotResult').wait_for(state='visible',timeout=60000)
    with tempfile.TemporaryDirectory() as temp, page.expect_download(timeout=30000) as download:
        page.click('#shotSave')
        path = Path(temp) / 'route.png'
        download.value.save_as(path)
        with path.open('rb') as f:
            data = f.read(24)
        assert data[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>II', data[16:24]) == (8400,2400)
        print('PASS PNG download, 8400 x 2400,', path.stat().st_size, 'bytes', flush=True)
    page.click('#shotClose')
    page.reload()
    settled(page)
    assert not opened(page)['full'] and not opened(page)['spoilers'] and opened(page)['count']==2
    test_map_import(page)


def test_mobile(page, out):
    assert page.locator('#menuBtn').is_visible() and not opened(page)['full']
    assert page.locator('#importMap').text_content().strip() == 'Import .map'
    assert 'overwrites' in (page.locator('#importMap').get_attribute('title') or '')
    assert [t.strip() for t in page.locator('#phaseBtns button').all_text_contents()] == ['All', 'Pre', 'Hard', 'Super']
    assert page.locator('#zoneListBtn').text_content().strip() == 'List'
    vm = [page.locator('#viewMode button[data-mode="%s"]' % m).text_content().strip()
          for m in ('treasure', 'mats', 'tele', 'flow')]
    assert vm == ['Treasure', 'Materials', 'Teleporters', 'Combat'], vm
    exports = [page.locator(s).text_content().strip() for s in ('#shotFlow', '#shotFlowTele', '#shotCombo')]
    assert exports == ['↓ Combat', '↓ Combat + Teleporters', '↓ Treasure + Materials'], exports
    assert page.locator('#legend').count() == 0
    page.tap('#mobileList')
    opts = page.locator('#zoneOptions').inner_text()
    assert 'Geography' in opts and 'Areas' in opts and 'Place name opacity' in opts, opts
    assert 'Map key & notes' in opts, opts
    page.tap('#zoneGrid [data-z="42"]')
    assert revealed(page,3900,1338) and opened(page)['count'] == 2
    page.tap('#menuBtn')
    assert page.locator('#importHint').count() == 0
    page.tap('#layersToggle')
    assert not page.locator('#layersBody').is_visible()
    page.tap('#layersToggle')
    assert page.locator('#layersBody').is_visible()
    page.tap('#sideClose')
    assert not page.locator('body.side-open').count()
    assert page.locator('#showAll').is_visible()
    page.tap('#showAll')
    page.wait_for_timeout(600)
    assert opened(page)['full']
    verify_titles(page, english=True)
    assert 'Forgotten Stone Golem' in select(page,'石巨人','Forgotten Stone Golem')
    assert '*' not in page.locator('#details .dt-title').inner_text()
    assert '*' not in page.locator('#areaList').text_content()
    assert page.locator('#showSpoilers, #spoilerList, #nearPanel, #spawnOnly').count() == 0
    assert page.locator('#searchSort').text_content().strip() == 'By distance'
    assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
    page.tap('#langBtn')
    page.wait_for_function('window.__guide && __guide.getLang() === "zh"')
    settled(page)
    assert page.locator('#searchSort').text_content().strip() == '按距离'
    assert not opened(page)['spoilers'] and not opened(page)['full'] and opened(page)['count']==2
    page.tap('#mobileBrush')
    page.touchscreen.tap(120, 212)
    assert opened(page)['painted']
    page.tap('#brushDone')
    if out:
        page.screenshot(path=out / 'touch-zh.png')
    print('PASS mobile drawer, touch, English names without stars, language switch',flush=True)


def test_desktop_english(page, out):
    assert page.locator('#legend').count() == 0 and page.locator('#importHint').count() == 0
    assert page.locator('#spawnOnly').count() == 0
    logo = page.evaluate("() => { const e = document.getElementById('brandLogo'); return e && [e.complete, e.naturalWidth, e.naturalHeight]; }")
    assert logo == [True, 252, 164], logo
    vm = [page.locator('#viewMode button[data-mode="%s"]' % m).text_content().strip()
          for m in ('treasure', 'mats', 'tele', 'flow')]
    assert vm == ['Treasure', 'Materials', 'Teleporters', 'Combat'], vm
    exports = [page.locator(s).text_content().strip() for s in ('#shotFlow', '#shotFlowTele', '#shotCombo')]
    assert exports == ['↓ Combat', '↓ Combat + Teleporters', '↓ Treasure + Materials'], exports
    assert [t.strip() for t in page.locator('#phaseBtns button').all_text_contents()] == ['All', 'Pre', 'Hard', 'Super']
    assert page.locator('#zoneListBtn').text_content().strip() == 'List'
    explore = [t.strip() for t in page.locator('#exploreDock button').all_text_contents()]
    assert explore == ['Paint', 'Undo', 'Reveal all', 'Hide all', 'Import .map', 'Go to spawn'], explore
    # The fog-of-war hint is triggered by painting and disappears after about 2 seconds.
    page.click('#drawMode')
    assert page.locator('#spoilerHint').is_visible()
    page.wait_for_function("document.getElementById('spoilerHint').classList.contains('hidden')", timeout=4000)
    page.click('#brushDone')
    boxes = page.evaluate("""() => {
      const box = id => { const b = document.getElementById(id).getBoundingClientRect();
        return {x:b.x, y:b.y, r:b.right, b:b.bottom, w:b.width, h:b.height}; };
      const buttons = [...document.querySelectorAll('#exploreDock button')].map(b => {
        const r = b.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.right)]; });
      const hint = document.getElementById('spoilerHint'); hint.classList.remove('hidden');
      const sb = document.getElementById('stage').getBoundingClientRect();
      const hb = hint.getBoundingClientRect(), tb = document.getElementById('stageTools').getBoundingClientRect();
      return {stage:box('stage'), area:box('areaDock'), explore:box('exploreDock'), buttons,
        hintTop:hb.top - sb.top, toolsBottom:tb.bottom - sb.top};
    }""")
    assert boxes['area']['w'] > 0 and boxes['explore']['w'] > 0, boxes
    assert abs(boxes['area']['y'] - boxes['explore']['y']) < 2, boxes
    assert boxes['area']['r'] <= boxes['explore']['x'] + 6, boxes
    assert boxes['explore']['h'] <= 46, boxes
    assert len({b[0] for b in boxes['buttons']}) == 1, boxes['buttons']
    assert boxes['explore']['r'] <= boxes['stage']['r'] + 1, boxes
    assert boxes['hintTop'] >= boxes['toolsBottom'], boxes
    assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
    # The phase filter bar stays visible in every view; a phase button switches back to Combat.
    page.click('#viewMode button[data-mode="treasure"]')
    assert 'active' in (page.locator('#viewMode button[data-mode="treasure"]').get_attribute('class') or '')
    assert page.locator('#areaDock').is_visible()
    page.click('#phaseBtns button[data-phase="PreHardmode"]')
    assert 'active' in (page.locator('#viewMode button[data-mode="flow"]').get_attribute('class') or '')
    assert page.locator('#phaseBtns button[data-phase="PreHardmode"]').get_attribute('aria-pressed') == 'true'
    assert page.locator('#areaDock').is_visible()
    page.click('#phaseBtns button[data-phase="PreHardmode"]')
    assert page.evaluate('__guide.layers.regions') is False
    assert page.locator('#phaseBtns button[aria-pressed="true"]').count() == 0
    # Combat labels are not drawn for encounters off-screen or hugging the viewport edge.
    page.click('#showAll')
    page.evaluate("""() => {
      const v = __guide.getView();
      const bwf = GUIDE_ATLAS.encounters.find(e => e.k === 'WallofFlesh');
      __guide.flyTo(bwf.x + (v.w / 2 + 12) / 0.6, bwf.y, 0.6, 1);
    }""")
    page.wait_for_timeout(150)
    edge = page.evaluate("""() => {
      const own = __guide.getHits().filter(h => h.kind === 'boss' && h.ref && h.ref.k === 'WallofFlesh');
      return own.map(h => ({type: h.type, cx: h.cx}));
    }""")
    assert not any(h['type'] == 'rect' for h in edge), edge
    page.evaluate("__guide.flyTo(3400, 1900, 0.6, 1)")
    page.wait_for_timeout(150)
    inside = page.evaluate("""() => {
      const own = __guide.getHits().filter(h => h.kind === 'boss' && h.ref && h.ref.k === 'WallofFlesh');
      return own.map(h => h.type);
    }""")
    assert 'rect' in inside, inside
    page.click('#showAll')
    print('PASS English desktop: Combat labels, compact toolbar, 2s fog hint, persistent phase bar, edge labels', flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', action='store_true')
    parser.add_argument('--screens', type=Path)
    args = parser.parse_args()
    if args.screens:
        args.screens.mkdir(parents=True, exist_ok=True)
    url = ORIGIN + ('index.html' if args.source else 'export/redcloud-guide-single.html')
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=shutil.which('chromium'))
        cases = [(False, 'zh', test_desktop), (False, 'en', test_desktop_english), (True, 'en', test_mobile)]
        for mobile, lang, run in cases:
            page = br.new_page(viewport=({'width':390,'height':844} if mobile else {'width':1440,'height':930}),
                               has_touch=mobile,is_mobile=mobile,accept_downloads=True)
            errors, requests = [], []
            page.on('pageerror',lambda error: errors.append(str(error)))
            page.on('request',lambda req: requests.append(req.url))
            page.set_default_timeout(10000)
            page.route('**/*',serve)
            page.goto(url + '?lang=' + lang)
            settled(page)
            run(page, args.screens)
            assert not errors, errors
            if not args.source:
                assert all(u.split('?')[0].split('#')[0] == url or u.startswith(('data:', 'blob:')) for u in requests), requests
            page.close()
        br.close()
    print('PASS',url.split('/')[-1])


if __name__ == '__main__':
    main()
