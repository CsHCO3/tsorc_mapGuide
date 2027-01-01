# -*- coding: utf-8 -*-
"""Assemble data/*.js + assets/basemap.png for the offline guide.

Inputs:
  tools/chests_raw.json, tools/items_wiki.json, tools/secrets_raw.json,
  tools/entities_raw.json, tools/tiles_frames.npz, tools/ref/*.json, content/*.json,
  event-map-overlay/render_event_map.py + map_style.py (read-only import).
Outputs:
  data/world.js GUIDE_WORLD, data/items.js GUIDE_ITEMS, data/chests.js GUIDE_CHESTS,
  data/stands.js GUIDE_STANDS, data/secrets.js GUIDE_SECRETS, data/bosses.js GUIDE_BOSSES,
  data/regions.js GUIDE_REGIONS, data/hints.js GUIDE_HINTS, assets/basemap.png.
"""
import os, sys, json, re, math, time, shutil, importlib.util, subprocess, collections

import numpy as np
from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
CONTENT = os.path.join(ROOT, 'content')
DATA = os.path.join(ROOT, 'data')
ASSETS = os.path.join(ROOT, 'assets')
WS = os.environ.get('REDCLOUD_WS') or os.path.dirname(ROOT)
OVERLAY = os.environ.get('REDCLOUD_OVERLAY') or os.path.join(WS, 'event-map-overlay')
REPO = os.environ.get('REDCLOUD_REPO') or os.path.join(WS, 'external', 'tsorcRevamp-1.4.4-tracked')
DEFAULT_VER_DIR = os.path.join(TOOLS, 'versions', '1.7.11')
MAP_PNG = os.path.join(DEFAULT_VER_DIR, 'basemap.png')
REF = os.path.join(TOOLS, 'ref')

import argparse
_AP = argparse.ArgumentParser(description='Build guide data (default world) or a variant bundle.')
_AP.add_argument('--raw-dir', default=None, help='folder holding chests_raw/secrets_raw/entities_raw/embers_raw/tiles_frames.npz')
_AP.add_argument('--map-png', default=None, help='basemap PNG used for palette sampling and assets copy')
_AP.add_argument('--variant', default=None, help='variant version key, e.g. 1.7.11 -> data/version-1711.js')
_AP.add_argument('--routes-json', default=None, help='routes.json for the variant bundle')
_AP.add_argument('--title', default=None)
_AP.add_argument('--subtitle', default=None)
_AP.add_argument('--basemap-name', default=None, help='filename under assets/ for the variant basemap')
ARGS = _AP.parse_args()
RAW = ARGS.raw_dir or DEFAULT_VER_DIR
if ARGS.map_png:
    MAP_PNG = ARGS.map_png
VERSION_KEY = ARGS.variant or '1.7.11'
if not ARGS.routes_json:
    ARGS.routes_json = os.path.join(RAW, 'routes.json')

sys.path.insert(0, OVERLAY)
import map_style as ms

T_THRESHOLD = 64
TIERS = [['S', 95], ['A', 80], ['B', 70], ['C', 64]]
EXPECTED_BOSSES = 76

ELIGIBLE_BASE = {
    'accessory': 46, 'shield': 46, 'boots': 46, 'weapon': 42, 'armor': 30, 'vanity': 12,
    'tool': 26, 'mount summon': 40, 'pet summon': 34, 'light pet': 30, 'item summon': 30,
    'boss summon': 36, 'event summon': 36, 'permanent booster': 14, 'grappling hook': 30, 'hook': 30,
    'potion': 22, 'food': 22, 'key': 20, 'soul': 20,
}
GEAR_CLASSES = {'weapon', 'accessory', 'armor', 'tool', 'shield', 'boots', 'vanity',
                'mount summon', 'pet summon', 'light pet', 'grappling hook', 'hook'}
CLASS_ZH = {
    'weapon': '武器', 'accessory': '饰品', 'armor': '护甲', 'tool': '工具', 'shield': '盾牌',
    'boots': '靴子', 'mount summon': '坐骑', 'pet summon': '宠物', 'light pet': '照明宠物',
    'item summon': '召唤物', 'boss summon': 'Boss 召唤物', 'event summon': '事件召唤物',
    'permanent booster': '永久强化', 'vanity': '时装', 'grappling hook': '钩爪', 'hook': '钩爪',
    'potion': '药水', 'food': '食物', 'key': '钥匙', 'soul': '灵魂',
}
ERA_INFO = {
    'PreHardmode': {'zh': '肉前', 'en': 'Pre-Hardmode', 'shape': 'circle'},
    'Hardmode': {'zh': '肉后', 'en': 'Hardmode', 'shape': 'square'},
    'SuperHardmode': {'zh': '卓后', 'en': 'Super Hardmode', 'shape': 'triangle'},
    'Unknown': {'zh': '未知', 'en': 'Unknown', 'shape': 'unknown'},
}
ARMOR_SUFFIXES = ['头盔', '头饰', '面具', '兜帽', '头冠', '帽子', '护胫', '护腿', '护膝',
                  '胸甲', '板甲', '链甲', '铠甲', '上衣', '长袍', '胸衣', '外衣', '风衣', '衣', '裤', '帽']
CHEST_SPECIAL = {2: ('locked_gold', '上锁金宝箱'), 4: ('locked_shadow', '上锁暗影宝箱')}
# Post-Plantera locked biome chests: tile 21 styles 23-27 are the locked variants of Jungle/
# Corruption/Crimson/Hallowed/Ice (unlocked 18-22); Desert locked is tile 467 style 13 (unlocked 12).
BIOME_LOCKED = {
    (21, 23): ('locked_jungle', '上锁丛林宝箱'),
    (21, 24): ('locked_corruption', '上锁腐化宝箱'),
    (21, 25): ('locked_crimson', '上锁猩红宝箱'),
    (21, 26): ('locked_hallowed', '上锁神圣宝箱'),
    (21, 27): ('locked_frozen', '上锁冰冻宝箱'),
    (467, 13): ('locked_desert', '上锁沙漠宝箱'),
}
# All 27 vanilla grappling hooks (terraria.wiki.gg/wiki/Hooks): always shown as ★ treasures.
HOOK_IDS = {84, 185, 437, 939, 1236, 1237, 1238, 1239, 1240, 1241, 1273, 1800, 1829, 1915, 1916,
            2360, 2585, 2800, 3020, 3021, 3022, 3023, 3572, 3623, 4257, 4759, 4980}
# Pet items are never displayed anywhere (labels, details, full inventory, search).
PET_TYPES = {'pet summon', 'light pet'}
# Early consumable weapons (thrown knives/shurikens, bombs/grenades, bone javelins, bone...) are
# never displayed anywhere.
EARLY_CONSUMABLE_IDS = {
    42,    # Shuriken 手里剑
    154,   # Bone 骨头
    166,   # Bomb 炸弹
    168,   # Grenade 手榴弹
    235,   # Sticky Bomb 粘性炸弹
    279,   # Throwing Knife 投刀
    287,   # Poisoned Knife 毒刀
    1130,  # Beenade 蜜蜂手榴弹
    1913,  # Star Anise 星形茴香
    2586,  # Sticky Grenade 粘性手榴弹
    3197,  # Frost Daggerfish 寒霜飞鱼
    3378,  # Bone Javelin 骨头标枪
    3379,  # Bone Throwing Knife 骨投刀
    4423,  # Scarab Bomb 甲虫炸弹
}
# Primitive gear crafted from wood or from ores below silver/tungsten (copper/tin/iron/lead):
# armor pieces, bows, shortswords/broadswords (plus the wooden yoyo) — never displayed anywhere.
LOW_PRIMITIVE_IDS = {
    4,    # Iron Broadsword 铁阔剑
    6,    # Iron Shortsword 铁短剑
    76, 77, 80, 81, 89, 90,      # Copper / Iron armor
    99,   # Iron Bow 铁弓
    656,  # Rich Mahogany Sword 红木剑
    687, 688, 689,               # Tin armor
    733, 734, 735,               # Rich Mahogany armor
    2509, 2510, 2511,            # Boreal Wood armor
    2747, # Boreal Wood Bow 针叶木弓
    3278, # Wooden Yoyo 木悠悠球
    3492, # Lead Bow 铅弓
    3498, # Tin Bow 锡弓
    3507, # Copper Shortsword 铜短剑
}
HIDDEN_IDS = EARLY_CONSUMABLE_IDS | LOW_PRIMITIVE_IDS
# Materials whose stack count is shown: metal bars + the seven small gems + the seven large gems.
SMALL_GEMS = {177, 178, 179, 180, 181, 182, 999}   # Ruby, Sapphire, Emerald, Topaz, Amethyst, Diamond, Amber
BIG_GEMS = {1522, 1523, 1524, 1525, 1526, 1527, 3643}  # Large Amethyst ... Large Amber
# Crystal Shard (水晶碎块, 502): crafting material stocked in chests — belongs to the materials-only view.
EXTRA_MAT_IDS = {502}
# Keys (6 biome keys + Temple/Golden/Shadow keys; Bone Key is a hidden pet item) and the
# six Terraria souls are always shown when found in chests.
KEY_IDS = {327, 329, 1141, 1533, 1534, 1535, 1536, 1537, 4714}
SOUL_IDS = {520, 521, 547, 548, 549, 575}  # Light, Night, Fright, Might, Sight, Flight (575 absent from this world's chests)
# Permanent stat boosters (生命果 / 活力水晶 / 神盾果 / 奥术水晶 / 星系珍珠 / 仙馔密酒) must always show
# as ★ markers in chests even though they are consumables, not gear.
PERMANENT_BOOSTER_IDS = {1291, 5337, 5338, 5339, 5340, 5342}
# Items that must always appear as ★ markers in chests, regardless of rarity/score.
FORCE_STAR_IDS = {288, 295, 4022, 4978} | KEY_IDS | SOUL_IDS | PERMANENT_BOOSTER_IDS  # Obsidian Skin, Featherfall, Golden Delight, Fledgling Wings, keys, souls, permanent boosters
FORCE_CLASSES = {'grappling hook', 'boss summon', 'event summon'}
# style 3 = unlocked shadow chest: counted only, drawn as an ordinary chest
SHADOW_PLAIN = [0]
STAND_FILLER = {3, 9}  # Stone Block / Wood used as empty accessory-slot fillers on mannequins


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def write_js(name, varname, obj):
    os.makedirs(DATA, exist_ok=True)
    p = os.path.join(DATA, name)
    s = 'window.%s=%s;' % (varname, json.dumps(obj, ensure_ascii=False, separators=(',', ':')))
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    return len(s.encode('utf-8'))


def load_mod_zh():
    p = os.path.join(REPO, 'Localization', 'zh-Hans.hjson')
    zh = {}
    lines = open(p, encoding='utf-8').read().splitlines()
    cur, cur_ind = None, 0
    for ln in lines:
        st = ln.strip()
        if not st or st.startswith('//'):
            continue
        ind = len(ln) - len(ln.lstrip())
        m = re.match(r'^([A-Za-z0-9_]+)\.DisplayName:\s*(.+)$', st)
        if m:
            zh.setdefault(m.group(1), m.group(2).strip().strip('"'))
            continue
        m = re.match(r'^([A-Za-z0-9_]+):\s*\{\s*$', st)
        if m:
            cur, cur_ind = m.group(1), ind
            continue
        if cur is not None:
            if st.startswith('}') and ind <= cur_ind:
                cur = None
                continue
            m = re.match(r'^DisplayName:\s*(.+)$', st)
            if m:
                zh.setdefault(cur, m.group(1).strip().strip('"'))
                cur = None
    return zh


def pick_stroke(fill, black=(0, 0, 0), white=(255, 255, 255)):
    # Stroke must stay far away from the fill colour (issue: blue text with black edge).
    f = (int(fill[0]), int(fill[1]), int(fill[2]))
    return list(white) if ms.contrast(f, white) >= ms.contrast(f, black) else list(black)


def armor_base(zh):
    for suf in ARMOR_SUFFIXES:
        if zh.endswith(suf) and len(zh) > len(suf):
            return zh[:-len(suf)], suf
    return zh, ''


def common_prefix(strs):
    if not strs:
        return ''
    p = strs[0]
    for s in strs[1:]:
        i = 0
        while i < len(p) and i < len(s) and p[i] == s[i]:
            i += 1
        p = p[:i]
    return p


# ------------------------------------------------------------------ inputs
print('[load] inputs')
raw_chests = load_json(os.path.join(RAW, 'chests_raw.json'))
WIKI = load_json(os.path.join(TOOLS, 'items_wiki.json'), {})
SECRETS_RAW = load_json(os.path.join(RAW, 'secrets_raw.json'))
ENTITIES_RAW = load_json(os.path.join(RAW, 'entities_raw.json'), {'entities': []})
REF_EN = load_json(os.path.join(REF, 'items_en.json'), {})
REF_ZH = load_json(os.path.join(REF, 'items_zh.json'), {})
PFX_EN = load_json(os.path.join(REF, 'prefixes_en.json'), [])
PFX_ZH = load_json(os.path.join(REF, 'prefixes_zh.json'), {})
MOD_ZH = load_mod_zh()

content_regions = load_json(os.path.join(CONTENT, 'regions.json'), {'regions': []})
content_hints = load_json(os.path.join(CONTENT, 'hints.json'), {'hints': []})
content_cur = load_json(os.path.join(CONTENT, 'curation.json'), {'entries': {}})
content_mod = load_json(os.path.join(CONTENT, 'mod_items.json'), {'items': {}})
content_events = load_json(os.path.join(CONTENT, 'extra_events.json'), {'events': []})
content_drops = load_json(os.path.join(CONTENT, 'boss_drops.json'), {'bindings': [], 'sources': [], 'meta': {}})
content_full = load_json(os.path.join(CONTENT, 'full_drops.json'), {'entries': [], 'meta': {}})
content_special = load_json(os.path.join(CONTENT, 'special_treasures.json'), {'items': []})
content_i18n = load_json(os.path.join(CONTENT, 'i18n_en.json'), {})
I18N_TEXTS = content_i18n.get('texts', {}) or {}
I18N_BOSS = content_i18n.get('bossNames', {}) or {}
I18N_REWARD = content_i18n.get('rewardNames', {}) or {}
I18N_DROPSRC = content_i18n.get('dropSourceNames', {}) or {}
I18N_CLASS = content_i18n.get('classEn', {}) or {}
I18N_ERA = content_i18n.get('eraEn', {}) or {}
ERA_INFO.update({k: dict(v, **I18N_ERA.get(k, {})) for k, v in ERA_INFO.items()})
CLASS_EN = {
    'weapon': 'Weapon', 'accessory': 'Accessory', 'armor': 'Armor', 'tool': 'Tool', 'shield': 'Shield',
    'boots': 'Boots', 'mount summon': 'Mount', 'pet summon': 'Pet', 'light pet': 'Light Pet',
    'item summon': 'Summon Item', 'boss summon': 'Boss Summon', 'event summon': 'Event Summon',
    'permanent booster': 'Permanent Booster', 'vanity': 'Vanity', 'grappling hook': 'Grappling Hook',
    'hook': 'Grappling Hook', 'potion': 'Potion', 'food': 'Food', 'key': 'Key', 'soul': 'Soul',
}
CLASS_EN.update(I18N_CLASS)
CHEST_CN_EN = {
    '上锁金宝箱': 'Locked Gold Chest', '上锁暗影宝箱': 'Locked Shadow Chest',
    '上锁丛林宝箱': 'Locked Jungle Chest', '上锁腐化宝箱': 'Locked Corruption Chest',
    '上锁猩红宝箱': 'Locked Crimson Chest', '上锁神圣宝箱': 'Locked Hallowed Chest',
    '上锁冰冻宝箱': 'Locked Frozen Chest', '上锁沙漠宝箱': 'Locked Desert Chest',
    '上锁花后环境宝箱': 'Locked Post-Plantera Biome Chest',
}
EN_DICT = {}
EN_CONFLICTS = []

def add_dict(zh, en, src='', force=False):
    if not zh or not en:
        return
    zh = str(zh); en = str(en)
    if zh == en:
        return
    if not force and not zh.isascii():
        pass
    old = EN_DICT.get(zh)
    if old is not None and old != en:
        if force:
            EN_CONFLICTS.append((zh, old, en, src))
        else:
            return
    EN_DICT[zh] = en

CUR = content_cur.get('entries', {}) if isinstance(content_cur, dict) else {}
MOD_ITEMS = content_mod.get('items', {}) if isinstance(content_mod, dict) else {}

all_chests = raw_chests['chests']
raw_nonempty = [c for c in all_chests if c['items']]
# The world file holds stale duplicate chest records at the exact same tile position (e.g. three
# copies of the Meteor Staff chest at 282,1320). Merge them into one chest per coordinate: union
# of item ids, keeping the larger stack count when both copies list the same item.
_merged_by_pos = {}
nonempty = []
_dup_records = 0
for c in raw_nonempty:
    _key = (int(c['x']), int(c['y']))
    _m = _merged_by_pos.get(_key)
    if _m is None:
        _m = {'x': c['x'], 'y': c['y'], 'name': c['name'], 'items': list(c['items'])}
        _merged_by_pos[_key] = _m
        nonempty.append(_m)
    else:
        _dup_records += 1
        _idx = {}
        for _k, (_iid, _pid, _cnt) in enumerate(_m['items']):
            _idx.setdefault(_iid, _k)
        for (_iid, _pid, _cnt) in c['items']:
            _k = _idx.get(_iid)
            if _k is None:
                _idx[_iid] = len(_m['items'])
                _m['items'].append((_iid, _pid, _cnt))
            elif _cnt > _m['items'][_k][2]:
                _m['items'][_k] = (_iid, _m['items'][_k][1], _cnt)
print('  chests total=%d nonempty raw=%d merged=%d (duplicate records merged=%d)' % (len(all_chests), len(raw_nonempty), len(nonempty), _dup_records))

# ------------------------------------------------------------------ items + scores
FREQ = collections.Counter()
for c in nonempty:
    for iid, pid, cnt in c['items']:
        FREQ[iid] += 1


def is_pet(iid):
    w = WIKI.get(str(iid))
    return bool(w and any(t in PET_TYPES for t in w.get('type', [])))


def is_material(iid):
    if iid in SMALL_GEMS or iid in BIG_GEMS or iid in EXTRA_MAT_IDS:
        return True
    w = WIKI.get(str(iid))
    return bool(w and 'bar' in w.get('type', []))


def classify_item(iid):
    if iid in HOOK_IDS:
        return 'grappling hook'
    if iid in SOUL_IDS:
        return 'soul'
    if iid in KEY_IDS:
        return 'key'
    w = WIKI.get(str(iid))
    if not w:
        return None
    # Boss/event summoners always win over a co-type (e.g. Guide Voodoo Doll is also an accessory).
    for t in ('boss summon', 'event summon'):
        if t in w['type']:
            return t
    elig = [t for t in w['type'] if t in ELIGIBLE_BASE]
    if not elig:
        return None
    return max(elig, key=lambda t: ELIGIBLE_BASE[t])


def item_score(iid, has_pref=False):
    # Prefixes are never shown in labels; a prefixed copy still adds its old quality bonus.
    if iid <= 0:
        return 0.0, None
    cls = classify_item(iid)
    if not cls:
        return 0.0, None
    w = WIKI[str(iid)]
    s = ELIGIBLE_BASE[cls]
    s += 5 * min(max(int(w.get('rare', 0)), 0), 11)
    s += 4 * math.log10(1 + max(int(w.get('sell', 0)), 0) / 1000.0)
    f = FREQ.get(iid, 0)
    s += 14 if f <= 1 else 9 if f == 2 else 5 if f <= 4 else 1 if f <= 8 else -10 if f >= 16 else 0
    if has_pref and cls in ('weapon', 'accessory', 'armor', 'tool', 'shield', 'boots'):
        s += 8
    return s, cls


STAND_IDS = set()
for _e in ENTITIES_RAW.get('entities', []):
    if _e.get('type') == 3:
        for _slot, _t in enumerate(_e.get('items', [])):
            if int(_t[0]) > 0:
                STAND_IDS.add(int(_t[0]))

print('[items] building item table')
items = {}
for iid in sorted(set(FREQ) | STAND_IDS):
    if iid <= 0:
        continue
    f = FREQ.get(iid, 0)
    w = WIKI.get(str(iid))
    en = REF_EN.get(str(iid)) or (w['name'] if w else ('Item #%d' % iid))
    zh = REF_ZH.get(str(iid)) or en
    cls = classify_item(iid) or ''
    rec = {'n': en, 'z': zh, 't': w['type'] if w else [], 'r': int(w.get('rare', 0)) if w else 0,
           'v': int(w.get('sell', 0)) if w else 0, 'e': cls, 'f': f}
    if is_material(iid):
        rec['mat'] = 1
    if not w:
        rec['missing'] = 1
    items[str(iid)] = rec

# Map-placed special treasures (e.g. the Water Bolt book) may reference items absent from chests.
for _sp in content_special.get('items', []):
    _sid = _sp.get('item')
    if _sid is None:
        continue
    _sk = str(_sid)
    if _sk in items:
        continue
    _sen = _sp.get('itemEn') or ('Item #%s' % _sk)
    _szh = _sp.get('itemName') or _sen
    items[_sk] = {'n': _sen, 'z': _szh, 't': [], 'r': 0, 'v': 0, 'e': 'weapon', 'f': 1}

mod_freq = {str(iid): n for iid, n in FREQ.items() if iid < 0}
print('  items=%d mod_ids=%s' % (len(items), mod_freq))

for _k, _it in items.items():
    add_dict(_it.get('z'), _it.get('n'), 'item')
for _pid, _pz in PFX_ZH.items():
    try:
        _pi = int(_pid)
    except Exception:
        continue
    if 0 <= _pi < len(PFX_EN):
        add_dict(_pz, PFX_EN[_pi], 'prefix')


def item_display(iid):
    if iid < 0:
        mi = MOD_ITEMS.get(str(iid)) or {}
        return mi.get('zh') or mi.get('en') or ('未知模组物品 #%d' % iid)
    rec = items.get(str(iid))
    return rec['z'] if rec else ('物品 #%d' % iid)


def item_label(iid, cnt, pid=None):
    # No prefixes anywhere in treasure labels; stack counts only for bars/gems (materials).
    txt = item_display(iid)
    if cnt > 1 and is_material(iid):
        txt += ' ×%d' % cnt
    return txt


def item_display_en(iid):
    if iid < 0:
        mi = MOD_ITEMS.get(str(iid)) or {}
        return mi.get('en') or mi.get('zh') or ('Unknown Mod Item #%d' % iid)
    rec = items.get(str(iid))
    return rec['n'] if rec else ('Item #%d' % iid)


def item_label_en(iid, cnt):
    txt = item_display_en(iid)
    if cnt > 1 and is_material(iid):
        txt += ' ×%d' % cnt
    return txt


def tier_of(score):
    for name, lo in TIERS:
        if score >= lo:
            return name
    return ''


# ------------------------------------------------------------------ basemap palette sampling
print('[palette] opening basemap')
base_im = Image.open(MAP_PNG).convert('RGB')
W, H = base_im.size
assert (W, H) == (8400, 2400), (W, H)
ARR = np.asarray(base_im)
_contrast_cache = {}


def chest_colors(x, y):
    x0 = max(0, min(W - 2, x + 4))
    x1 = min(W, x0 + 340)
    y0 = max(0, min(H - 2, y - 14))
    y1 = min(H, y0 + 30)
    reg = ARR[y0:y1, x0:x1].reshape(-1, 3)
    cols, cnts = np.unique(reg, axis=0, return_counts=True)
    order = np.argsort(-cnts)[:5]
    pal = [(int(cols[i][0]), int(cols[i][1]), int(cols[i][2])) for i in order]
    wts = [int(cnts[i]) for i in order]
    total = float(sum(wts)) or 1.0
    key = tuple((c[0], c[1], c[2], int(round(1000 * w / total))) for c, w in zip(pal, wts))
    if key not in _contrast_cache:
        _contrast_cache[key] = ms.best_contrast_color(pal, wts)
    lc = _contrast_cache[key]
    sc = pick_stroke(lc)
    return [int(lc[0]), int(lc[1]), int(lc[2])], sc


# ------------------------------------------------------------------ chest tile style lookup
print('[chests] loading tile frames for chest styles')
_tz = np.load(os.path.join(RAW, 'tiles_frames.npz'))
_t_types = _tz['types']; _t_active = _tz['active'].astype(bool); _t_fx = _tz['fx']
_chest_tiles = {}
for _x, _y in zip(*np.nonzero(_t_active & ((_t_types == 21) | (_t_types == 467)))):
    _chest_tiles[(int(_x), int(_y))] = (int(_t_types[_x, _y]), int(_t_fx[_x, _y]) // 36)


def chest_special(x, y):
    for rad in range(0, 6):
        for dx in range(-rad, rad + 1):
            for dy in range(-rad, rad + 1):
                hit = _chest_tiles.get((x + dx, y + dy))
                if not hit:
                    continue
                tt, st = hit
                if tt == 21:
                    if st == 3:
                        SHADOW_PLAIN[0] += 1
                    sp = CHEST_SPECIAL.get(st)
                    if sp:
                        return sp
                bl = BIOME_LOCKED.get((tt, st))
                if bl:
                    return bl
                return ('', '')
    return ('', '')


# ------------------------------------------------------------------ chests
print('[chests] scoring + labels')
chest_out = []
tier_count = collections.Counter()
star_chests = 0
star_groups = 0
fallback_chests = 0
multi_label = 0
special_count = collections.Counter()
missing_cur = []

for c in nonempty:
    x, y = int(c['x']), int(c['y'])
    cid = 'c%d_%d' % (x, y)
    raw_items = [t for t in ((int(i[0]), int(i[1]), int(i[2])) for i in c['items'])
                 if not is_pet(t[0]) and t[0] not in HIDDEN_IDS]
    it = [[iid, cnt, pid] for (iid, pid, cnt) in raw_items]

    # dedupe by item id (prefixes ignored, counts merged)
    dd = collections.OrderedDict()
    for idx, (iid, pid, cnt) in enumerate(raw_items):
        if iid <= 0:
            continue
        sc, cls = item_score(iid, bool(pid))
        if iid not in dd:
            w = WIKI.get(str(iid), {})
            dd[iid] = {'iid': iid, 'cnt': cnt, 'score': sc, 'cls': cls,
                       'rare': int(w.get('rare', 0) or 0), 'sell': int(w.get('sell', 0) or 0),
                       'pref': bool(pid), 'idx': []}
        else:
            dd[iid]['cnt'] += cnt
            if pid and not dd[iid]['pref']:
                dd[iid]['pref'] = True
                sc2, _ = item_score(iid, True)
                if sc2 > dd[iid]['score']:
                    dd[iid]['score'] = sc2
        dd[iid]['idx'].append(idx)

    # smart selection: all distinct gear of notable rarity (>=4) + anything scoring >= T
    auto_sel = []
    for d in dd.values():
        if d['iid'] in FORCE_STAR_IDS:
            auto_sel.append(d)
            continue
        if not d['cls']:
            continue
        if d['cls'] in FORCE_CLASSES:
            auto_sel.append(d)
        elif d['cls'] in GEAR_CLASSES and d['rare'] >= 4:
            auto_sel.append(d)
        elif d['score'] >= T_THRESHOLD:
            auto_sel.append(d)
    if auto_sel and max(d['score'] for d in auto_sel) < T_THRESHOLD:
        auto_sel = [d for d in auto_sel if d['cls'] in FORCE_CLASSES or d['iid'] in FORCE_STAR_IDS]

    # Chests with no ★ item yet get a second, lower pass: for weapons, accessories and armor
    # pieces separately, keep every item of that category whose rarity equals the highest rarity
    # found in this chest for that category. The three categories are independent.
    fallback_sel = []
    if not auto_sel:
        for _cats in (('weapon',), ('accessory', 'shield', 'boots'), ('armor',)):
            _cand = [d for d in dd.values() if d['cls'] in _cats]
            if not _cand:
                continue
            _mx = max(d['rare'] for d in _cand)
            for d in _cand:
                if d['rare'] == _mx and d not in fallback_sel:
                    fallback_sel.append(d)

    cur = CUR.get(cid) or {}
    st = cur.get('star', None)
    selected = auto_sel if auto_sel else fallback_sel
    if st is False:
        selected = []
    elif st is None or st is True:
        selected = auto_sel if auto_sel else fallback_sel
    else:
        wanted = st if isinstance(st, list) else [st]
        selected = []
        for w in wanted:
            try:
                wi = int(w)
            except Exception:
                continue
            if wi in dd and dd[wi] not in selected:
                selected.append(dd[wi])
            elif wi not in dd:
                missing_cur.append((cid, w))

    rec = {'id': cid, 'x': x, 'y': y, 'it': it}
    hidden_only = (not raw_items) and bool(c['items'])
    ct, cn = chest_special(x, y)
    if ct:
        rec['ct'] = ct; rec['cn'] = cn
        rec['cnEn'] = CHEST_CN_EN.get(cn, cn)
        special_count[ct] += 1

    if selected:
        selected.sort(key=lambda d: (-d['score'], d['iid']))
        # group armor pieces of the same set into one label/detail entry
        armor = [d for d in selected if d['cls'] == 'armor']
        others = [d for d in selected if d['cls'] != 'armor']
        bins = []
        for d in armor:
            zh = item_display(d['iid'])
            base, suf = armor_base(zh)
            placed = False
            if base:
                for b in bins:
                    cp = common_prefix(b['bases'] + [base])
                    if len(cp) >= 1 and len(b['bases'] + [base]) >= 2:
                        b['items'].append(d); b['bases'].append(base); placed = True
                        break
            if not placed:
                bins.append({'items': [d], 'bases': [base] if base else []})
        groups = []
        for b in bins:
            if len(b['items']) >= 2:
                cp = common_prefix(b['bases'])
                _en_names = [item_display_en(d['iid']) for d in b['items']]
                _en_cp = common_prefix(_en_names).rstrip()
                _en_t = (_en_cp + ' Set') if len(_en_cp) >= 2 else (' / '.join(_en_names) + ' Set')
                groups.append({'k': 'set', 't': cp + '套装', 'tEn': _en_t, 'i': [d['iid'] for d in b['items']],
                               'n': sum(d['cnt'] for d in b['items']),
                               'r': max(d['rare'] for d in b['items']),
                               's': round(max(d['score'] for d in b['items']), 1),
                               'e': 'armor', 'p': [[d['iid'], d['cnt']] for d in b['items']]})
            else:
                d = b['items'][0]
                groups.append({'k': 'item', 't': item_label(d['iid'], d['cnt']), 'tEn': item_label_en(d['iid'], d['cnt']), 'i': [d['iid']],
                               'n': d['cnt'], 'r': d['rare'], 's': round(d['score'], 1), 'e': d['cls']})
        for d in others:
            groups.append({'k': 'item', 't': item_label(d['iid'], d['cnt']), 'tEn': item_label_en(d['iid'], d['cnt']), 'i': [d['iid']],
                           'n': d['cnt'], 'r': d['rare'], 's': round(d['score'], 1), 'e': d['cls']})
        for _g in groups:
            add_dict(_g.get('t'), _g.get('tEn'), 'chest_group')
        groups.sort(key=lambda g: (-g['s'], -(g['r'] if g['r'] > 0 else -99), g['i'][0]))
        rec['sl'] = groups
        rec['ss'] = [g['s'] for g in groups]
        rec['s'] = sorted(set(i for d in selected for i in d['idx']))
        tier = tier_of(groups[0]['s'])
        if tier:
            rec['t'] = tier
            tier_count[tier] += 1
        star_chests += 1
        if not auto_sel:
            fallback_chests += 1
        star_groups += len(groups)
        if len(groups) > 1:
            multi_label += 1
        lbl = cur.get('label')
        if isinstance(lbl, str):
            labels = [lbl]
        elif isinstance(lbl, list):
            labels = [str(v) for v in lbl]
        else:
            labels = [g['t'] for g in groups]
        rec['l'] = labels
        _label_en = {g['t']: g.get('tEn', '') for g in groups}
        rec['lEn'] = [_label_en.get(lbl, '') for lbl in labels]
        for _lbl, _le in zip(labels, rec['lEn']):
            if _le:
                add_dict(_lbl, _le, 'chest_label')
            else:
                print('  [warn] chest label missing EN:', cid, repr(_lbl))
        lc, sc = chest_colors(x, y)
        rec['lc'] = lc
        rec['sc'] = sc
    if hidden_only and not cur.get('note'):
        rec['note'] = '箱内物品全部是已隐藏的前期消耗品/低阶装备，因此不显示物品列表与 ★。'
    if cur.get('note'):
        rec['note'] = cur['note']
    if cur.get('tag'):
        rec['tag'] = cur['tag']

    bars = []
    bpos = {}
    bgems = []
    gpos = {}
    for iid, pid, cnt in raw_items:
        if iid in BIG_GEMS:
            if iid in gpos:
                bgems[gpos[iid]][1] += cnt
            else:
                gpos[iid] = len(bgems)
                bgems.append([iid, cnt])
            continue
        if is_material(iid):
            if iid in bpos:
                bars[bpos[iid]][1] += cnt
            else:
                bpos[iid] = len(bars)
                bars.append([iid, cnt])
    if bars:
        rec['bars'] = bars
    if bgems:
        rec['bg'] = bgems
    if 'lc' not in rec and (bars or bgems):
        lc0, sc0 = chest_colors(x, y)
        rec['lc'] = lc0
        rec['sc'] = sc0
    chest_out.append(rec)

chest_ids = set(c['id'] for c in chest_out)
unknown_cur = [k for k in CUR if k not in chest_ids]
print('  chests=%d starred=%d (fallback-lowered=%d) groups=%d multi=%d tiers=%s' % (len(chest_out), star_chests, fallback_chests, star_groups, multi_label, dict(tier_count)))
print('  special chests:', dict(special_count))
print('  palette cache size=%d' % len(_contrast_cache))
if missing_cur:
    print('  [warn] curation item not in chest:', missing_cur)
if unknown_cur:
    print('  [warn] curation chest id not found:', unknown_cur)


# ------------------------------------------------------------------ armor stands (DisplayDoll tile entities)
print('[stands] building armor stand data')
_dolls = {}
for e in ENTITIES_RAW.get('entities', []):
    if e.get('type') == 3:
        _dolls[(int(e['x']), int(e['y']))] = e
stands = []
stand_labels = collections.Counter()
for (x, y), e in sorted(_dolls.items(), key=lambda kv: (kv[0][1], kv[0][0])):
    real = []
    fill = 0
    for slot, t in enumerate(e.get('items', [])):
        iid, pref, cnt = int(t[0]), int(t[1]), int(t[2])
        if iid <= 0:
            continue
        if is_pet(iid) or iid in HIDDEN_IDS:
            continue
        if iid in STAND_FILLER and slot >= 3:
            fill += 1
            continue
        real.append([iid, cnt or 1, slot, pref])
    if not real:
        continue
    rec = {'x': x, 'y': y, 'it': real}
    if fill:
        rec['fill'] = fill
    arm = {r[2]: r for r in real if r[2] in (0, 1, 2)}
    accs = [r for r in real if r[2] >= 3]
    label = None
    armor_label = None
    setname = None
    zh_variant = ''
    en_armor_label = None
    setname_en = None
    if len(arm) == 3:
        names = [item_display(arm[s][0]) for s in (0, 1, 2)]
        bases = [armor_base(n) for n in names]
        if all(b[0] for b in bases):
            cp = common_prefix([b[0] for b in bases])
            if cp:
                variant = bases[0][1] or ''
                zh_variant = variant
                setname = cp + '套装'
                armor_label = setname + ('（' + variant + '）' if variant else '')
                en_names0 = [item_display_en(arm[s][0]) for s in (0, 1, 2)]
                en_cp = common_prefix(en_names0).rstrip()
                if len(en_cp) >= 2:
                    setname_en = en_cp + ' Set'
                    helm_en = en_names0[0]
                    variant_en = ''
                    if helm_en.startswith(en_cp + ' '):
                        variant_en = helm_en[len(en_cp) + 1:]
                    elif helm_en.startswith(en_cp):
                        variant_en = helm_en[len(en_cp):].strip()
                    en_armor_label = setname_en + (' (' + variant_en + ')' if (zh_variant and variant_en) else '')
    if not armor_label:
        armor_label = ' / '.join(item_display(arm[s][0]) for s in sorted(arm)) if arm else ''
        en_armor_label = ' / '.join(item_display_en(arm[s][0]) for s in sorted(arm)) if arm else ''
    # Accessories on the stand are part of its label too (filler blocks in accessory slots are dropped
    # earlier as STAND_FILLER / HIDDEN_IDS).
    acc_names = []
    acc_names_en = []
    for r in accs:
        nm = item_display(r[0])
        if nm not in acc_names:
            acc_names.append(nm)
        nem = item_display_en(r[0])
        if nem not in acc_names_en:
            acc_names_en.append(nem)
    if armor_label and acc_names:
        label = armor_label + ' + ' + ' / '.join(acc_names)
        label_en = en_armor_label + ' + ' + ' / '.join(acc_names_en)
    elif armor_label:
        label = armor_label
        label_en = en_armor_label
    elif acc_names:
        label = ' / '.join(acc_names)
        label_en = ' / '.join(acc_names_en)
    else:
        label = ''
        label_en = ''
    if not label:
        label = ' / '.join(item_display(r[0]) for r in real[:3])
        label_en = ' / '.join(item_display_en(r[0]) for r in real[:3])
    rec['l'] = label
    rec['lEn'] = label_en
    if setname:
        rec['set'] = setname
        rec['setEn'] = setname_en or setname
        add_dict(setname, rec['setEn'], 'stand_set')
    add_dict(label, label_en, 'stand_label')
    stands.append(rec)
    stand_labels[label] += 1
print('  stands=%d labels=%d empty_dolls=%d' % (len(stands), len(stand_labels), len(_dolls) - len(stands)))
print('  stand label samples:', list(stand_labels.items())[:14])

# ------------------------------------------------------------------ secrets
print('[secrets] formatting')
# Green skulls / hanging skulls: weapon or accessory rewards get an always-visible map label.
# Classification checked against the mod source (tsorcRevamp 0.20.1):
#   Boomstick             vanilla gun (Items/weapons)
#   FarronDart            Content/Items/Weapons/Magic/FarronDart.cs (damage 13, magic)
#   Firebomb              Content/Items/Weapons/Classless/Firebomb.cs (damage 100, consumable throwable)
#   AaronsProtectionStone Content/Items/BossItems/AaronsProtectionStone.cs (Item.accessory = true)
SECRET_REWARD_GEAR = {
    'Boomstick': 'weapon',
    'FarronDart': 'weapon',
    'Firebomb': 'weapon',
    'AaronsProtectionStone': 'accessory',
}


def fmt_rewards(rews):
    out = []
    for r in rews or []:
        it = r.get('item', {})
        pref = r.get('prefix', {})
        zh = it.get('zh') or ''
        en = it.get('en') or ''
        if not zh and not it.get('vanilla', True):
            zh = MOD_ZH.get(en, '')
        pzh = pref.get('zh') or pref.get('en') or ''
        zh_disp = zh or en
        en_disp = I18N_REWARD.get(zh_disp) or I18N_REWARD.get(en) or en or zh_disp
        rec = {'zh': zh_disp, 'en': en, 'enDisplay': en_disp, 'n': int(r.get('count', 1)), 'p': pzh,
               'v': 1 if it.get('vanilla', True) else 0}
        add_dict(zh_disp, en_disp, 'reward')
        add_dict(pzh, I18N_TEXTS.get(pzh, ''), 'reward_prefix')
        gear = SECRET_REWARD_GEAR.get(en, '')
        if gear:
            rec['g'] = gear
        out.append(rec)
    return out


SOUL_ITEM = {'BraveWarrior': 'BraveWarriorSoul', 'ProudKnight': 'ProudKnightSoul'}
SOUL_ZH_FALLBACK = {'BraveWarrior': '勇敢战士之魂', 'ProudKnight': '骄傲骑士之魂'}
soul_skulls = []
for s in SECRETS_RAW.get('soul_skulls', []):
    soul_skulls.append({'x': s['x'], 'y': s['y'], 'r': fmt_rewards(s.get('reward'))})
# The single 2x2 reward skull is merged into the green-skull layer (no separate layer / no L-R split).
for s in SECRETS_RAW.get('reward_skulls', []):
    cls = SOUL_ITEM.get(s['kind'], s['kind'])
    _zhs = MOD_ZH.get(cls) or SOUL_ZH_FALLBACK.get(s['kind'], cls)
    _ens = I18N_REWARD.get(_zhs) or I18N_REWARD.get(cls) or cls
    add_dict(_zhs, _ens, 'reward_skull')
    soul_skulls.append({'x': s['x'], 'y': s['y'], 'rewardSkull': 1,
                        'r': [{'zh': _zhs, 'en': cls, 'enDisplay': _ens, 'n': 1, 'p': '', 'v': 0}]})
hanging = []
for s in SECRETS_RAW.get('hanging', []):
    hanging.append({'x': s['x'], 'y': s['y'], 'r': fmt_rewards(s.get('reward'))})
# Ember pickups: 2x2 Team Block markers converted to EmberVessel tiles on world load (see tools/parse_embers.py)
EMBERS_RAW = load_json(os.path.join(RAW, 'embers_raw.json'), {})
embers = {k: EMBERS_RAW.get(k, []) for k in ('pale', 'radiant', 'astral')}
ember_decor = EMBERS_RAW.get('decor', [])
print('  soul_skulls=%d hanging=%d embers pale=%d radiant=%d astral=%d (decor excluded=%d)' % (
    len(soul_skulls), len(hanging), len(embers['pale']), len(embers['radiant']), len(embers['astral']), len(ember_decor)))
special_treasures = content_special.get('items', [])
secrets = {
    'soulSkulls': soul_skulls, 'hanging': hanging, 'embers': embers, 'emberDecor': ember_decor,
    'decorHanging': SECRETS_RAW.get('decor_hanging', []),
    'specialTreasures': special_treasures,
}


# ------------------------------------------------------------------ bosses (replicate overlay logic, read-only)
print('[bosses] replicating render_event_map.py logic')
spec = importlib.util.spec_from_file_location('render_event_map', os.path.join(OVERLAY, 'render_event_map.py'))
rem = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rem)

ov = rem.load_overrides()
tf = rem.load_transform()
zh_npc = rem.load_zh_names()
stage_tbl = ms.load_stage_table()
stage_tbl.update(rem.load_extra_eras())
stage_tbl.update(ov.get('era_overrides', {}))
strong = ms.load_strong_names(stage_tbl)
evs = json.load(open(rem.EVENTS, encoding='utf-8'))
active_mods = rem.load_active_mods()
color_over = {k: tuple(v) for k, v in ov.get('color_overrides', {}).items()}
stroke_over = {k: tuple(v) for k, v in ov.get('stroke_overrides', {}).items()}
name_over = dict(ov.get('name_overrides', {}))
bosses = []
skipped = collections.Counter()
for ev in evs:
    if not ev.get('Npcs'):
        continue
    if not rem.on_adventure(ev):
        continue
    mc = (ev.get('MapCondition') or '').strip()
    if mc == 'ThoriumActiveCondition' and 'ThoriumMod' not in active_mods:
        continue
    names = [n['NpcName'] for n in ev['Npcs']]
    base = rem.base_name(names[0])
    if base not in strong:
        continue
    cx, cy = rem.ring_center(ev, tf)
    r = rem.ring_radius(ev)
    if rem.deleted_by_class(names, ov):
        skipped['delete-class'] += 1
        continue
    if rem.deleted_by_position(names, cx, cy, ov):
        skipped['delete-pos'] += 1
        continue
    if rem.kept_by_whitelist(names, cx, cy, ov):
        skipped['delete-keep'] += 1
        continue
    era = ms.stage_of(base, stage_tbl)
    era = rem.pos_era(names, cx, cy, ov) or era
    era = era or 'Unknown'
    shape = ms.shape_for(era) if era in (ms.ERA_PRE, ms.ERA_HM, ms.ERA_SHM) else 'unknown'
    if base in color_over:
        color = color_over[base]
    else:
        pal, wts = ms.terrain_colors(base_im, cx, cy, r)
        color = ms.best_contrast_color(pal, wts)
    stroke = pick_stroke(color)
    txt = rem.label_for(names[0], zh_npc, name_over)
    bosses.append({'n': txt, 'x': round(float(cx), 1), 'y': round(float(cy), 1), 'r': round(float(r), 1),
                   'era': era, 'sh': shape, 'c': [int(v) for v in color], 's': [int(v) for v in stroke],
                   'k': base})
for mc_def in ov.get('manual_circles', []):
    cx, cy = float(mc_def['x']), float(mc_def['y'])
    r = float(mc_def.get('radius', 40))
    dup = any(abs(b['x'] - cx) < 12 and abs(b['y'] - cy) < 12 for b in bosses)
    if dup:
        skipped['manual-dup'] += 1
        continue
    era = mc_def.get('era', 'Hardmode')
    shape = ms.shape_for(era) if era in (ms.ERA_PRE, ms.ERA_HM, ms.ERA_SHM) else 'unknown'
    key = mc_def.get('npc') or mc_def['label']
    if key in color_over:
        color = color_over[key]
    else:
        pal, wts = ms.terrain_colors(base_im, cx, cy, r)
        color = ms.best_contrast_color(pal, wts)
    stroke = pick_stroke(color)
    bosses.append({'n': mc_def['label'], 'x': round(cx, 1), 'y': round(cy, 1), 'r': round(r, 1),
                   'era': era, 'sh': shape, 'c': [int(v) for v in color], 's': [int(v) for v in stroke],
                   'k': key, 'man': 1})
# extra hand-placed circles kept in content/extra_events.json (overlay files stay read-only)
_extra_n = 0
for ex in content_events.get('events', []):
    cx, cy = float(ex['x']), float(ex['y'])
    r = float(ex.get('radius', 40))
    if any(abs(b['x'] - cx) < 12 and abs(b['y'] - cy) < 12 for b in bosses):
        continue
    era = ex.get('era', 'Hardmode')
    shape = ms.shape_for(era) if era in (ms.ERA_PRE, ms.ERA_HM, ms.ERA_SHM) else 'unknown'
    key = ex.get('key') or ex['label']
    if ex.get('color'):
        color = [int(v) for v in ex['color']]
    else:
        pal, wts = ms.terrain_colors(base_im, cx, cy, r)
        color = ms.best_contrast_color(pal, wts)
    stroke = pick_stroke(color)
    _exrec = {'n': ex['label'], 'x': round(cx, 1), 'y': round(cy, 1), 'r': round(r, 1),
              'era': era, 'sh': shape, 'c': [int(v) for v in color], 's': [int(v) for v in stroke],
              'k': key, 'man': 1}
    if ex.get('note'):
        _exrec['note'] = ex['note']
    bosses.append(_exrec)
    _extra_n += 1
bosses.sort(key=lambda b: (b['y'], b['x']))
for _b in bosses:
    _k = _b.get('k', '')
    _n = _b.get('n', '')
    _ne = I18N_BOSS.get(_k) or I18N_BOSS.get(_n) or _n
    _b['nEn'] = _ne
    add_dict(_n, _ne, 'boss')

# Attach Boss drop records (content/boss_drops.json, sourced from BOSS掉落统计_专家魂模式.md).
_drop_bind_ok = 0
for bind in content_drops.get('bindings', []):
    matched = [b for b in bosses if b.get('k') == bind.get('k')
               and ('x' not in bind or (abs(b['x'] - bind['x']) <= 1 and abs(b['y'] - bind['y']) <= 1))]
    if not matched:
        print('  [warn] boss drop binding unmatched:', bind.get('k'), bind.get('x'), bind.get('y'))
        continue
    rows = []
    for s in bind.get('sources', []):
        for d in s.get('drops', []):
            rows.append({'src': s.get('zh', ''), 'srcEn': s.get('en', ''),
                         'item': d[0], 'itemEn': d[1] if len(d) > 1 else '',
                         'n': d[2] if len(d) > 2 else 1, 'how': s.get('how', '')})
    for b in matched:
        b['drops'] = rows
    _drop_bind_ok += 1
_drop_sources = []
for ds in content_drops.get('sources', []):
    rec = {'zh': ds.get('zh', ''), 'en': ds.get('en', ''), 'era': ds.get('era', ''),
           'how': ds.get('how', ''), 'note': ds.get('note', ''), 'search': ds.get('search', True),
           'drops': [{'src': ds.get('zh', ''), 'srcEn': ds.get('en', ''),
                      'item': d[0], 'itemEn': d[1] if len(d) > 1 else '',
                      'n': d[2] if len(d) > 2 else 1, 'how': ds.get('how', '')}
                     for d in ds.get('drops', [])]}
    if 'x' in ds:
        rec['x'] = ds['x']
        rec['y'] = ds['y']
    _drop_sources.append(rec)
print('  boss drops: bindings=%d/%d circles_with_drops=%d extra_sources=%d' % (
    _drop_bind_ok, len(content_drops.get('bindings', [])),
    sum(1 for b in bosses if b.get('drops')), len(_drop_sources)))

# Attach full drop tables (content/full_drops.json, imported from event-map-overlay/boss_drops.json).
def _fd_group(ent, drops):
    return {'id': ent.get('id', ''), 'zh': ent.get('zh', ''), 'en': ent.get('en', ''),
            'era': ent.get('era', ''), 'cat': ent.get('cat', 'boss'),
            'bags': ent.get('bags', []), 'notes': ent.get('notes', []),
            'aliases': ent.get('aliases', []), 'drops': drops}
_full_ok = 0
_full_unmatched = []
for ent in content_full.get('entries', []):
    _all = ent.get('drops', [])
    for tg in ent.get('targets', []):
        _sel = [d for d in _all if not tg.get('bags') or d.get('bag') in tg['bags']]
        if 'source' in tg:
            _ds = [x for x in _drop_sources if x.get('en') == tg['source'] or x.get('zh') == tg['source']]
            if not _ds:
                _full_unmatched.append('%s->source:%s' % (ent.get('id'), tg['source']))
                continue
            for x in _ds:
                x.setdefault('fullDrops', []).append(_fd_group(ent, _sel))
            _full_ok += 1
            continue
        _matched = [b for b in bosses if b.get('k') == tg.get('k')
                    and ('x' not in tg or (abs(b['x'] - tg['x']) <= 1 and abs(b['y'] - tg['y']) <= 1))]
        if not _matched:
            _full_unmatched.append('%s->k:%s' % (ent.get('id'), tg.get('k')))
            continue
        for b in _matched:
            b.setdefault('fullDrops', []).append(_fd_group(ent, _sel))
        _full_ok += 1
_full_circles = sum(1 for b in bosses if b.get('fullDrops'))
_full_sources = sum(1 for x in _drop_sources if x.get('fullDrops'))
_full_drops = sum(len(g.get('drops', [])) for b in bosses for g in b.get('fullDrops', [])) + \
              sum(len(g.get('drops', [])) for x in _drop_sources for g in x.get('fullDrops', []))
print('  full drops: entries=%d targets_ok=%d circles=%d sources=%d drops=%d unmatched=%s' % (
    len(content_full.get('entries', [])), _full_ok, _full_circles, _full_sources, _full_drops, _full_unmatched))
for _x in bosses + _drop_sources:
    for _d in _x.get('drops', []):
        add_dict(_d.get('src'), _d.get('srcEn'), 'drop_src')
        add_dict(_d.get('item'), _d.get('itemEn'), 'drop_item')
    for _g in _x.get('fullDrops', []):
        _gzh = _g.get('zh', '')
        _gen = _g.get('en', '') or _g.get('id', '')
        _gm = re.search(r'（(\d+,\d+)）', _gzh)
        if _gm and _gen and '(' not in _gen:
            _gen += ' (' + _gm.group(1) + ')'
        _g['zhEn'] = _gen
        add_dict(_gzh, _gen, 'fd_group')
        for _dr in _g.get('drops', []):
            add_dict(_dr.get('name'), _dr.get('nameEn'), 'fd_drop')
for _ds in _drop_sources:
    _dsn = I18N_DROPSRC.get(_ds.get('zh', '')) or _ds.get('en') or _ds.get('zh', '')
    _ds['zhEn'] = _dsn
    add_dict(_ds.get('zh'), _dsn, 'drop_source')
    add_dict(_ds.get('how'), I18N_TEXTS.get(_ds.get('how', ''), ''), 'drop_how')
    add_dict(_ds.get('note'), I18N_TEXTS.get(_ds.get('note', ''), ''), 'drop_note')
print('  bosses=%d (overlay expected %d + extra %d) skipped=%s' % (len(bosses), EXPECTED_BOSSES, _extra_n, dict(skipped)))

try:
    out = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(OVERLAY, 'render_event_map.py'),
                          '--all', '--dry', '--dump'], capture_output=True, text=True, encoding='utf-8', timeout=120)
    dry = collections.Counter()
    rx = re.compile(r'^\s+(.+?)\s+(-?\d+)\s+(-?\d+)\s+r=(\d+)\s+era=(\S+)')
    for ln in out.stdout.splitlines():
        m = rx.match(ln)
        if m:
            dry[(m.group(1).strip(), int(m.group(2)), int(m.group(3)), m.group(5))] += 1
    mine = collections.Counter((b['n'], int(round(b['x'])), int(round(b['y'])), b['era']) for b in bosses)
    diff_a = dry - mine
    diff_b = mine - dry
    print('  dry-dump count=%d match=%s' % (sum(dry.values()), not diff_a and not diff_b))
    if diff_a:
        print('   only in dump:', list(diff_a.items())[:8])
    if diff_b:
        print('   only in mine:', list(diff_b.items())[:8])
except Exception as ex:
    print('  [warn] dry-dump cross-check failed:', ex)

# ------------------------------------------------------------------ base image -> lossless png
bm_name = ARGS.basemap_name or 'basemap.png'
print('[basemap] copying assets/%s (lossless original)' % bm_name)
os.makedirs(ASSETS, exist_ok=True)
shutil.copyfile(MAP_PNG, os.path.join(ASSETS, bm_name))
print('  %s -> %.1f KB' % (bm_name, os.path.getsize(os.path.join(ASSETS, bm_name)) / 1024.0))

# ------------------------------------------------------------------ world + regions + hints
world = {
    'title': ARGS.title or 'The Story of Red Cloud 1.7.11',
    'subtitle': ARGS.subtitle or 'tsorcRevamp 0.20.1 · 离线攻略地图',
    'ver': ARGS.variant or '1.7.11',
    'w': W, 'h': H,
    'basemap': 'assets/' + bm_name,
    'threshold': T_THRESHOLD,
    'tiers': TIERS,
    'classZh': CLASS_ZH,
    'classEn': CLASS_EN,
    'built': time.strftime('%Y-%m-%d %H:%M'),
    'stats': {
        'chestsTotal': len(all_chests),
        'chestsNonEmpty': len(nonempty),
        'chestsDupMerged': _dup_records,
        'chestsStarred': star_chests,
        'chestsFallback': fallback_chests,
        'starGroups': star_groups,
        'tiers': dict(tier_count),
        'items': len(items),
        'bosses': len(bosses),
        'stands': len(stands),
        'soulSkulls': len(soul_skulls),
        'hanging': len(hanging),
        'emberPale': len(embers['pale']),
        'emberRadiant': len(embers['radiant']),
        'emberAstral': len(embers['astral']),
        'embersTotal': len(embers['pale']) + len(embers['radiant']) + len(embers['astral']),
        'barChests': sum(1 for c in chest_out if c.get('bars')),
        'lockedGold': special_count.get('locked_gold', 0),
        'lockedShadow': special_count.get('locked_shadow', 0),
        'lockedBiome': sum(v for k2, v in special_count.items() if k2.startswith('locked_') and k2 not in ('locked_gold', 'locked_shadow')),
        'lockedBiomeTypes': {k2: v for k2, v in special_count.items() if k2.startswith('locked_') and k2 not in ('locked_gold', 'locked_shadow')},
        'shadowPlain': SHADOW_PLAIN[0],
        'specialTreasures': len(special_treasures),
    },
}

regions = {'regions': content_regions.get('regions', [])}
hints = {'hints': content_hints.get('hints', [])}

items_payload = {
    'items': items,
    'prefixesEn': PFX_EN,
    'prefixesZh': PFX_ZH,
    'modItems': MOD_ITEMS,
    'modFreq': mod_freq,
}
chests_payload = {
    'threshold': T_THRESHOLD,
    'total': len(all_chests),
    'empty': len(all_chests) - len(nonempty),
    'chests': chest_out,
}
stands_payload = {'total': len(stands), 'stands': stands}
bosses_payload = {'eras': ERA_INFO, 'bosses': bosses,
                    'dropSources': _drop_sources, 'dropMeta': content_drops.get('meta', {}),
                    'fullMeta': content_full.get('meta', {})}

if ARGS.variant:
    routes_payload = load_json(ARGS.routes_json) if ARGS.routes_json else None
    assert routes_payload and routes_payload.get('tele'), 'variant build needs --routes-json'
    payload = {'label': world['title'], 'world': world, 'chests': chests_payload,
               'stands': stands_payload, 'secrets': secrets, 'routes': routes_payload}
    fname = 'version-%s.js' % re.sub(r'[^0-9A-Za-z]', '', ARGS.variant)
    s = ('window.GUIDE_VARIANTS=window.GUIDE_VARIANTS||{};window.GUIDE_VARIANTS[%s]=%s;' % (
        json.dumps(ARGS.variant), json.dumps(payload, ensure_ascii=False, separators=(',', ':'))))
    p = os.path.join(DATA, fname)
    os.makedirs(DATA, exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    print('[done] variant file:', fname, '%d KB' % (len(s.encode('utf-8')) // 1024))
else:
    routes_payload = load_json(ARGS.routes_json)
    assert routes_payload and routes_payload.get('tele'), 'base build needs routes.json (--routes-json)'
    sizes = {}
    sizes['world.js'] = write_js('world.js', 'GUIDE_WORLD', world)
    sizes['items.js'] = write_js('items.js', 'GUIDE_ITEMS', items_payload)
    sizes['chests.js'] = write_js('chests.js', 'GUIDE_CHESTS', chests_payload)
    sizes['stands.js'] = write_js('stands.js', 'GUIDE_STANDS', stands_payload)
    sizes['secrets.js'] = write_js('secrets.js', 'GUIDE_SECRETS', secrets)
    sizes['bosses.js'] = write_js('bosses.js', 'GUIDE_BOSSES', bosses_payload)
    sizes['regions.js'] = write_js('regions.js', 'GUIDE_REGIONS', regions)
    sizes['hints.js'] = write_js('hints.js', 'GUIDE_HINTS', hints)
    sizes['routes.js'] = write_js('routes.js', 'GUIDE_ROUTES', routes_payload)
    print('[done] data files:', {k: '%d KB' % (v // 1024) for k, v in sizes.items()})

# ---------------------------------------------------------------- English dictionary (data/i18n.js)
_places_path = os.path.join(DATA, 'places.js')
if os.path.exists(_places_path):
    _ps = open(_places_path, encoding='utf-8').read()
    _pi = _ps.find('=')
    try:
        _pl = json.loads(_ps[_pi + 1:].strip().rstrip(';').strip())
        for _p in _pl.get('places', []):
            add_dict(_p.get('zh'), _p.get('en'), 'place')
    except Exception as _ex:
        print('  [warn] places.js parse for i18n failed:', _ex)
for _k, _zh in CLASS_ZH.items():
    add_dict(_zh, CLASS_EN.get(_k, _zh), 'class')
for _k, _v in ERA_INFO.items():
    add_dict(_v.get('zh'), _v.get('en'), 'era')
for _zh, _en in CHEST_CN_EN.items():
    add_dict(_zh, _en, 'chest_cn')
def _add_bag_dict(_o):
    for _g in (_o.get('fullDrops') or []):
        for _bg in (_g.get('bags') or []):
            add_dict(_bg.get('zh'), _bg.get('en'), 'bag')
for _b in bosses:
    _add_bag_dict(_b)
for _ds in _drop_sources:
    _add_bag_dict(_ds)
for _zh, _en in I18N_TEXTS.items():
    add_dict(_zh, _en, 'texts', force=True)
if EN_CONFLICTS:
    print('  [i18n] text overrides (%d):' % len(EN_CONFLICTS))
    for _c in EN_CONFLICTS[:60]:
        print('   ', repr(_c[0]), ':', repr(_c[1]), '->', repr(_c[2]))
_sz = write_js('i18n.js', 'GUIDE_I18N_EN', {'dict': EN_DICT})
print('[i18n] dict entries=%d, i18n.js %d KB' % (len(EN_DICT), _sz // 1024))
print('[stats]', json.dumps(world['stats'], ensure_ascii=False))
