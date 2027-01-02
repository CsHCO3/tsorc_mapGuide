(function () {
'use strict';

// World-version selection: default data/*.js is the 1.7.11 world; optional variant bundles
// registered in window.GUIDE_VARIANTS can still swap the world/chest/stand/secret/route payloads
// before anything is derived from them. The selector stays in place for future versions.
var BASE_VER = (window.GUIDE_WORLD && window.GUIDE_WORLD.ver) || '1.7.11';
var VER_KEY = 'redcloud-guide-world-ver-v2';
var VARIANT_MAP = window.GUIDE_VARIANTS || {};
var CURRENT_VER = BASE_VER;
(function () {
  var pick = '';
  try { pick = localStorage.getItem(VER_KEY) || ''; } catch (e) {}
  try {
    var m = /[?&]ver=([^&#]+)/.exec(location.search || '');
    if (m) pick = decodeURIComponent(m[1]);
  } catch (e) {}
  if (pick && (pick === BASE_VER || VARIANT_MAP[pick])) CURRENT_VER = pick;
})();
var W = window.GUIDE_WORLD, IT = window.GUIDE_ITEMS, CH = window.GUIDE_CHESTS, ST = window.GUIDE_STANDS,
    SEC = window.GUIDE_SECRETS, BOSS = window.GUIDE_BOSSES, REG = window.GUIDE_REGIONS,
    RT = window.GUIDE_ROUTES, PL = window.GUIDE_PLACES || { places: [] };
(function () {
  var V = CURRENT_VER !== BASE_VER ? VARIANT_MAP[CURRENT_VER] : null;
  if (!V) return;
  if (V.world) W = V.world;
  if (V.chests) CH = V.chests;
  if (V.stands) ST = V.stands;
  if (V.secrets) SEC = V.secrets;
  if (V.routes) RT = V.routes;
})();
if (!W || !IT || !CH || !ST || !SEC || !BOSS || !RT) {
  document.body.innerHTML = '<div style="padding:24px;color:#e8edf5;font-family:sans-serif">数据文件缺失：请确认 data/ 目录下的 GUIDE_*.js 已生成。</div>';
  return;
}

var WIDTH = W.w, HEIGHT = W.h;
var stageEl = document.getElementById('stage');
var canvas = document.getElementById('map');
var ctx = canvas.getContext('2d');
var mini = document.getElementById('minimap');
var mctx = mini.getContext('2d');
var $ = function (id) { return document.getElementById(id); };
var clamp = function (v, a, b) { return v < a ? a : (v > b ? b : v); };
var esc = function (s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
    return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
  });
};
var rgb = function (c) { return 'rgb(' + c[0] + ',' + c[1] + ',' + c[2] + ')'; };
var rgba = function (c, a) { return 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',' + a + ')'; };
var FONT = '"Microsoft YaHei","PingFang SC","Segoe UI",system-ui,sans-serif';

// ------------------------------------------------------------------ language / i18n
// "en" = full English UI (data names use their English originals; Chinese-only notes
// fall back through the generated dictionary). "zh" = best-effort Chinese localization.
var LANG_KEY = 'redcloud-guide-lang-v1';
var LANG = 'zh';
(function () {
  var pick = '';
  try { pick = localStorage.getItem(LANG_KEY) || ''; } catch (e) {}
  try {
    var m = /[?&]lang=([^&#]+)/.exec(location.search || '');
    if (m) pick = decodeURIComponent(m[1]);
  } catch (e) {}
  pick = String(pick || '').toLowerCase();
  if (pick === 'en') LANG = 'en';
  else if (pick === 'zh' || pick === 'zh-cn') LANG = 'zh';
})();
var IS_EN = LANG === 'en';
function tr(zh, en) { return IS_EN ? en : zh; }
var EN_DICT = (window.GUIDE_I18N_EN && window.GUIDE_I18N_EN.dict) || {};
// Hand-written UI strings take priority over generated translations.
Object.assign(EN_DICT, window.GUIDE_ATLAS.english);
var T_RE = null, T_CACHE = Object.create(null);
function escRe(s) { return String(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
function buildTransRegex() {
  var keys = [];
  for (var k in EN_DICT) if (Object.prototype.hasOwnProperty.call(EN_DICT, k) && /[\u3400-\u9fff\uf900-\ufaff\u3000-\u303f\uff00-\uffef]/.test(k)) keys.push(k);
  keys.sort(function (a, b) { return (b.length - a.length) || (a < b ? -1 : 1); });
  if (keys.length) T_RE = new RegExp(keys.map(escRe).join('|'), 'g');
}
function normalizeEnPunct(s) {
  return String(s)
    .replace(/（/g, ' (').replace(/）/g, ')')
    .replace(/「/g, '"').replace(/」/g, '"')
    .replace(/、/g, ', ').replace(/，/g, ', ')
    .replace(/；/g, '; ').replace(/：/g, ': ')
    .replace(/。/g, '.').replace(/！/g, '!').replace(/？/g, '?')
    .replace(/～/g, '~').replace(/　/g, ' ');
}
function T(s) {
  if (s == null) return s;
  if (!IS_EN) return s;
  s = String(s);
  if (!s) return s;
  var hit = T_CACHE[s];
  if (hit !== undefined) return hit;
  var out = s;
  if (Object.prototype.hasOwnProperty.call(EN_DICT, out)) {
    out = String(EN_DICT[out]);
  } else if (/[\u3400-\u9fff\uf900-\ufaff\u3000-\u303f\uff00-\uffef]/.test(out)) {
    if (!T_RE) buildTransRegex();
    if (T_RE) {
      T_RE.lastIndex = 0;
      out = out.replace(T_RE, function (m) { return EN_DICT[m] != null ? String(EN_DICT[m]) : m; });
    }
    out = normalizeEnPunct(out);
  }
  T_CACHE[s] = out;
  return out;
}
function installI18nRuntime() {
  if (!IS_EN) return;
  var de = document.documentElement;
  if (de) de.lang = 'en';
  var innerDesc = Object.getOwnPropertyDescriptor(Element.prototype, 'innerHTML');
  if (innerDesc && innerDesc.set && innerDesc.configurable) {
    Object.defineProperty(Element.prototype, 'innerHTML', {
      configurable: true,
      enumerable: innerDesc.enumerable,
      get: innerDesc.get,
      set: function (v) { innerDesc.set.call(this, T(v)); }
    });
  }
  var textDesc = Object.getOwnPropertyDescriptor(Node.prototype, 'textContent');
  if (textDesc && textDesc.set && textDesc.configurable) {
    Object.defineProperty(Node.prototype, 'textContent', {
      configurable: true,
      enumerable: textDesc.enumerable,
      get: textDesc.get,
      set: function (v) { textDesc.set.call(this, T(v)); }
    });
  }
  if (window.CanvasRenderingContext2D && CanvasRenderingContext2D.prototype) {
    var proto = CanvasRenderingContext2D.prototype;
    var origFill = proto.fillText;
    if (origFill) {
      proto.fillText = function (text, x, y, maxW) {
        var tr = T(text);
        return arguments.length > 3 ? origFill.call(this, tr, x, y, maxW) : origFill.call(this, tr, x, y);
      };
    }
    var origStroke = proto.strokeText;
    if (origStroke) {
      proto.strokeText = function (text, x, y, maxW) {
        var tr = T(text);
        return arguments.length > 3 ? origStroke.call(this, tr, x, y, maxW) : origStroke.call(this, tr, x, y);
      };
    }
    var origMeasure = proto.measureText;
    if (origMeasure) {
      proto.measureText = function (text) { return origMeasure.call(this, T(text)); };
    }
  }
}
function translateStaticDom() {
  if (!IS_EN) return;
  var skip = { SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, TEXTAREA: 1 };
  var nodes = [], walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null, false);
  var n;
  while ((n = walker.nextNode())) {
    if (n.parentNode && skip[n.parentNode.nodeName]) continue;
    if (/[\u3400-\u9fff\uf900-\ufaff\u3000-\u303f\uff00-\uffef]/.test(n.nodeValue || '')) nodes.push(n);
  }
  for (var i = 0; i < nodes.length; i++) {
    var v = T(nodes[i].nodeValue);
    if (v !== nodes[i].nodeValue) nodes[i].nodeValue = v;
  }
  var attrs = ['title', 'placeholder', 'aria-label'];
  var els = document.querySelectorAll('[title],[placeholder],[aria-label]');
  for (var j = 0; j < els.length; j++) {
    for (var a = 0; a < attrs.length; a++) {
      var old = els[j].getAttribute(attrs[a]);
      if (old && /[\u3400-\u9fff\u3000-\u303f\uff00-\uffef]/.test(old)) els[j].setAttribute(attrs[a], T(old));
    }
  }
  var ttl = document.querySelector('title');
  if (ttl && ttl.textContent) ttl.textContent = T(ttl.textContent);
}
installI18nRuntime();

// ------------------------------------------------------------------ data lookups
var items = IT.items || {};
var pfxEn = IT.prefixesEn || [];
var pfxZh = IT.prefixesZh || {};
var modItems = IT.modItems || {};
var modFreq = IT.modFreq || {};
var classZh = W.classZh || {};
var eras = (BOSS && BOSS.eras) || {};

function itemInfo(iid) {
  if (iid < 0) {
    var mi = modItems[String(iid)] || {};
    return { zh: mi.zh || mi.en || ('未知模组物品 #' + iid), en: mi.en || '', mod: true, note: mi.note || '', r: 0, v: 0, e: '' };
  }
  var it = items[String(iid)];
  if (!it) return { zh: '物品 #' + iid, en: '', t: [], r: 0, v: 0, e: '', f: 0 };
  return { zh: it.z, en: it.n, t: it.t || [], r: it.r || 0, v: it.v || 0, e: it.e || '', f: it.f || 0, mat: it.mat || 0 };
}
function prefixText(pid) {
  if (!pid) return '';
  return pfxZh[String(pid)] || pfxEn[pid] || '';
}
// Treasure labels never show prefixes and never repeat the same item id.
function itemLabel(iid, cnt) {
  var info = itemInfo(iid);
  var s = info.zh;
  // Stack counts are only written for bars / gems (materials), never for gear, phones, etc.
  if (cnt > 1 && info.mat) s += ' ×' + cnt;
  return s;
}
function rarityText(r) {
  if (r > 0) return '稀有度 ' + r;
  if (r < 0) return '专家稀有度';
  return '';
}
function fmtValue(v) {
  if (!v) return '—';
  var p = Math.floor(v / 1000000); v %= 1000000;
  var g = Math.floor(v / 10000); v %= 10000;
  var s = Math.floor(v / 100); var c = v % 100;
  var parts = [];
  if (IS_EN) {
    if (p) parts.push(p + ' Platinum');
    if (g) parts.push(g + ' Gold');
    if (s) parts.push(s + ' Silver');
    if (c) parts.push(c + ' Copper');
  } else {
    if (p) parts.push(p + '铂');
    if (g) parts.push(g + '金');
    if (s) parts.push(s + '银');
    if (c) parts.push(c + '铜');
  }
  return parts.join(' ') || '0';
}

var chests = (CH.chests || []).slice();
// Map-placed special treasures (e.g. the Water Bolt on a bookshelf) join the chest
// list so they render, highlight, search and click like normal treasures.
(function () {
  var sps = SEC.specialTreasures || [];
  for (var si = 0; si < sps.length; si++) {
    var sp = sps[si];
    var info = itemInfo(sp.item);
    var nm = info.zh || sp.itemName || sp.name || '特殊物品';
    chests.push({
      id: sp.id || ('book' + sp.x + '_' + sp.y), x: sp.x, y: sp.y,
      cn: nm,
      it: sp.it || [[sp.item, 1, 0]],
      sl: sp.sl || [{ k: 'item', t: nm, i: [sp.item], n: 1, r: 0, s: 0, e: 'weapon' }],
      l: sp.l || [nm], s: sp.s || [0], ss: sp.ss || [0],
      lc: sp.lc || [140, 210, 255], sc: sp.sc || [8, 24, 44],
      note: ''
    });
  }
})();
var chestById = new Map();
var itemChests = new Map();
function rebuildChestIndex() {
  itemChests.clear(); chestById.clear();
  for (var i = 0; i < chests.length; i++) {
    var c = chests[i];
    chestById.set(c.id, c);
    var seen = new Set();
    for (var j = 0; j < c.it.length; j++) {
      var iid = c.it[j][0];
      if (seen.has(iid)) continue;
      seen.add(iid);
      var a = itemChests.get(iid);
      if (!a) { a = []; itemChests.set(iid, a); }
      a.push(c);
    }
  }
}
var stands = ST.stands || [];
var itemStands = new Map();
function rebuildStandIndex() {
  itemStands.clear();
  for (var i = 0; i < stands.length; i++) {
    var s = stands[i];
    s._id = 'st' + s.x + '_' + s.y;
    var seen = new Set();
    for (var j = 0; j < s.it.length; j++) {
      var iid = s.it[j][0];
      if (seen.has(iid)) continue;
      seen.add(iid);
      var a = itemStands.get(iid);
      if (!a) { a = []; itemStands.set(iid, a); }
      a.push(s);
    }
  }
}
var searchableItems = [];
(function () {
  for (var k in items) searchableItems.push({ id: +k, zh: items[k].z || '', en: items[k].n || '', f: items[k].f || 0 });
  for (var m in modItems) {
    var mi = modItems[m] || {};
    searchableItems.push({ id: +m, zh: mi.zh || mi.en || '', en: mi.en || '', f: modFreq[m] || 0, mod: true });
  }
})();

var EMBER_META = {
  pale: { zh: '苍白余烬', en: 'Pale Ember', fill: '#ffe0a0', stroke: '#5c3d12', core: '#fff8e2', halo: 'rgba(255,205,110,.36)' },
  radiant: { zh: '辉光余烬', en: 'Radiant Ember', fill: '#ff8fd4', stroke: '#5a1440', core: '#ffe0f2', halo: 'rgba(255,110,205,.38)' },
  astral: { zh: '星界余烬', en: 'Astral Ember', fill: '#9fe8ff', stroke: '#3a1a66', core: '#efe2ff', halo: 'rgba(170,120,255,.42)' }
};
var secretMarkers = [];
(function () {
  (SEC.soulSkulls || []).forEach(function (s) { secretMarkers.push({ kind: 'soul', id: 's' + s.x + '_' + s.y, s: s, x: s.x, y: s.y }); });
  (SEC.hanging || []).forEach(function (s) { secretMarkers.push({ kind: 'hang', id: 'h' + s.x + '_' + s.y, s: s, x: s.x, y: s.y }); });
  var EMB = SEC.embers || {};
  [['pale', 'p'], ['radiant', 'r'], ['astral', 'a']].forEach(function (pair) {
    (EMB[pair[0]] || []).forEach(function (e, i) { secretMarkers.push({ kind: 'ember', type: pair[0], id: pair[1] + i, e: e, x: e.x, y: e.y }); });
  });
})();
// Skull rewards classified as weapon/accessory in data/secrets.js (field g).
// Those rewards always get a label next to the skull icon (never dropped by collision).
function skullGearRewards(mk) {
  var rw = (mk && mk.s && mk.s.r) || [], out = [];
  for (var i = 0; i < rw.length; i++) if (rw[i].g === 'weapon' || rw[i].g === 'accessory') out.push(rw[i]);
  return out;
}

// ------------------------------------------------------------------ layers
var DEFAULT_LAYERS = {
  stars: true, chests: true, chestHi: true, stands: true,
  bosses: true, eraPre: true, eraHm: true, eraShm: true,
  soul: true, hanging: true, emberPale: true, emberRadiant: true, emberAstral: true,
  regions: false, places: false, onlyBoss: false, zoneFill: false
};
var LAYERS_KEY = 'redcloud-guide-layers-v3';
var layers = Object.assign({}, DEFAULT_LAYERS);
try {
  var saved = JSON.parse(localStorage.getItem(LAYERS_KEY) || 'null');
  if (saved) layers = Object.assign(layers, saved);
} catch (e) {}
function saveLayers() {
  try { localStorage.setItem(LAYERS_KEY, JSON.stringify(layers)); } catch (e) {}
}
// Place-name watermark opacity (0.15-0.95), default raised from the old fixed 0.40.
var PLACE_ALPHA_MIN = 0.15, PLACE_ALPHA_MAX = 0.95, PLACE_ALPHA_DEFAULT = 0.62;
var placeAlpha = PLACE_ALPHA_DEFAULT;
try {
  var paSaved = parseFloat(localStorage.getItem('redcloud-guide-place-alpha-v1'));
  if (isFinite(paSaved)) placeAlpha = clamp(paSaved, PLACE_ALPHA_MIN, PLACE_ALPHA_MAX);
} catch (e) {}
function savePlaceAlpha() {
  try { localStorage.setItem('redcloud-guide-place-alpha-v1', String(placeAlpha)); } catch (e) {}
}
function eraEnabled(era) {
  if (era === 'PreHardmode') return !!layers.eraPre;
  if (era === 'Hardmode') return !!layers.eraHm;
  if (era === 'SuperHardmode') return !!layers.eraShm;
  return true;
}

// ------------------------------------------------------------------ view modes
// treasure = 宝藏视图（宝箱/盔甲架/隐藏要素/余烬，不含矿锭/普通宝石/灵魂）
// mats = 仅材料视图（矿锭+普通宝石+灵魂，不含大宝石）
// tele = 传送机视图（底图 + 电线相连的传送机对）
// flow = 流程视图（Boss/精英事件圈 + 区域名 + 地名）
var BIG_GEM_IDS = { 1522: 1, 1523: 1, 1524: 1, 1525: 1, 1526: 1, 1527: 1, 3643: 1 };
var VIEW_MODE = 'flow';
var MODE_ALIASES = { normal: 'treasure', routes: 'tele', treasure: 'treasure', mats: 'mats', tele: 'tele', flow: 'flow' };
try {
  var sv = localStorage.getItem('redcloud-guide-view-v1');
  if (sv && MODE_ALIASES[sv]) VIEW_MODE = MODE_ALIASES[sv];
} catch (e) {}
function saveViewMode() {
  try { localStorage.setItem('redcloud-guide-view-v1', VIEW_MODE); } catch (e) {}
}
function isMatView() { return VIEW_MODE === 'mats'; }
function isTeleView() { return VIEW_MODE === 'tele'; }
function isFlowView() { return VIEW_MODE === 'flow'; }
function isTreasureView() { return VIEW_MODE === 'treasure'; }
// Which views each layer row belongs to (rows outside the current view are not rendered at all).
var LAYER_MODES = {
  stars: { treasure: 1 }, chests: { treasure: 1, mats: 1 }, chestHi: { treasure: 1, mats: 1 },
  stands: { treasure: 1 },
  bosses: { flow: 1 }, eraPre: { flow: 1 }, eraHm: { flow: 1 }, eraShm: { flow: 1 },
  soul: { treasure: 1 }, hanging: { treasure: 1 },
  emberPale: { treasure: 1 }, emberRadiant: { treasure: 1 }, emberAstral: { treasure: 1 },
  regions: { flow: 1 }, places: { flow: 1 }
};
function layerRowVisible(key, mode) { return !!(LAYER_MODES[key] && LAYER_MODES[key][mode]); }
function rowLabelFor(key, mode) {
  if (mode === 'mats') {
    if (key === 'chests') return '全部材料宝箱';
    if (key === 'chestHi') return '高亮材料宝箱';
  }
  return null;
}
function isSoulItem(iid) { return itemInfo(iid).e === 'soul'; }
function soulList(c) {
  var out = [], pos = {};
  for (var i = 0; i < c.it.length; i++) {
    var iid = c.it[i][0];
    if (!isSoulItem(iid)) continue;
    if (pos[iid] != null) { out[pos[iid]][1] += c.it[i][1]; continue; }
    pos[iid] = out.length;
    out.push([iid, c.it[i][1]]);
  }
  return out;
}
function hasMaterialContent(c) {
  return !!((c.bars && c.bars.length) || soulList(c).length);
}
function soulNameSet(c) {
  var s = {}, sl = soulList(c);
  for (var i = 0; i < sl.length; i++) s[itemInfo(sl[i][0]).zh] = 1;
  return s;
}
// Original-view ★ labels: soul entries belong to the materials-only view.
function chestStarLabels(c) {
  if (!c.l || !c.l.length) return [];
  var sn = soulNameSet(c), out = [];
  for (var i = 0; i < c.l.length; i++) if (!sn[c.l[i]]) out.push(c.l[i]);
  return out;
}
function matChestCount() {
  var n = 0;
  for (var i = 0; i < chests.length; i++) if (hasMaterialContent(chests[i])) n++;
  return n;
}

var stats = W.stats || {};
// Independent exploration overlay. Time of travel is not an NPC's spawn condition.
var phaseList = ['PreHardmode','Hardmode','SuperHardmode'];
var phaseDetails = ['击败血肉之墙前','击败血肉之墙后','击败阿卓迪斯真身后'];
var roleNames = {boss:'首领',field:'小首领 / 野外首领',elite:'精英',invader:'入侵者',event:'事件',summon:'召唤物位置'};
// Keep master datasets immutable. All discovery paths, including nearest targets
// and drop-only searches, read the same subset as the current map.
var atlas = RedCloudAtlas.translateAtlas(window.GUIDE_ATLAS, BOSS.bosses, PL.places, IS_EN);
var regions = atlas.regions;
var fog = RedCloudAtlas.createExploration(regions, CURRENT_VER, { w: WIDTH, h: HEIGHT });
var spoilers = false, painting = false, penId = null;
var allData = {
  chests: chests, stands: stands, secrets: secretMarkers,
  sources: BOSS.dropSources || [], pairs: RT.pairs
};
BOSS = Object.assign({}, BOSS);
PL = Object.assign({}, PL);
RT = Object.assign({}, RT);
REG = { regions: [] };

function refreshVisibleData() {
  function here(p) { return fog.visible(p.x, p.y); }
  function endpoint(index) {
    var v = RT.tele[index];
    return v && fog.visible(v[0], v[1]);
  }
  chests = allData.chests.filter(here);
  stands = allData.stands.filter(here);
  secretMarkers = allData.secrets.filter(here);
  BOSS.bosses = atlas.encounters(spoilers).filter(here);
  BOSS.dropSources = fog.full ? allData.sources : allData.sources.filter(p => p.x != null && p.y != null && here(p));
  PL.places = atlas.locations.filter(here);
  RT.pairs = allData.pairs.filter(p => endpoint(p.a) && endpoint(p.b));
  REG.regions = atlas.ordered.filter(r => fog.has(r.id));
  rebuildChestIndex();
  rebuildStandIndex();
  _fullDropIndex = null;
  placeLayout = null;
}

function annotated(o, text) {
  return !IS_EN && o.star ? text + '*' : text;
}
function displayPin(b) { return annotated(b, b.n); }
function stageText(b) {
  return b.tiers ? tr('肉前 · 一王后 · 石后', 'Pre-HM · Post-mech · Post-Golem') : phaseName(b.era);
}
function currentRoute(b) {
  return b.route === 'main' ? tr('主线','Main') : b.route === 'side' ? tr('支线','Side') : '';
}
function badge(b) {
  return b.route ? '<span class="chip path-' + b.route + '">' + currentRoute(b) + '</span>' : '';
}
function phaseTitle(era) { return IS_EN ? eras[era].en : eras[era].zh; }
function updateExploreUI() {
  $('revealedCount').textContent = fog.full ? tr('全图','Full map') : fog.count + ' / ' + regions.length;
  $('progressFill').style.width = (fog.full ? 100 : 100 * fog.count / regions.length) + '%';
  $('exploreHelp').textContent = !fog.saved ? tr('本浏览器无法保存进度。','Progress cannot be saved in this browser.')
    : fog.full ? tr('正在预览全图，收起后恢复探索进度。','Full preview. Close it to return to your progress.')
    : tr('按顺序点地名揭图，也可手绘。仅搜索已揭开的内容。','Pick a location or paint the map. Search covers revealed areas only.');
  $('showAll').textContent = fog.full ? tr('收起全图','End preview') : tr('显示全图','Reveal all');
  $('showAll').setAttribute('aria-pressed', String(fog.full));
  $('hideAll').disabled = fog.empty;
  $('undoReveal').disabled = $('brushUndo').disabled = !fog.canUndo;
  $('blankState').hidden = !fog.empty || painting;
  $('drawMode').disabled = $('mobileBrush').disabled = fog.full;
  document.querySelectorAll('[data-z]').forEach(function (btn) {
    var open = fog.has(+btn.dataset.z);
    btn.classList.toggle('revealed', open);
    btn.setAttribute('aria-pressed', String(open));
    btn.title = open ? tr('定位已揭开的地区','Focus revealed area') : tr('只揭开这个地区','Reveal this area');
  });
  document.querySelectorAll('#areaList [data-era]').forEach(function (el) {
    var list = atlas.ordered.filter(r => r.era === el.dataset.era);
    el.textContent = list.filter(r => fog.has(r.id)).length + ' / ' + list.length;
  });
  var counts = { chests: chests.length, chestHi: chests.length, stands: stands.length,
    stars: chests.filter(c => c.sl && c.sl.length).length,
    places: PL.places.length,
    soul: secretMarkers.filter(m => m.kind === 'soul').length, hanging: secretMarkers.filter(m => m.kind === 'hang').length };
  ['pale', 'radiant', 'astral'].forEach(function (kind) {
    counts['ember' + kind[0].toUpperCase() + kind.slice(1)] = secretMarkers.filter(m => m.type === kind).length;
  });
  if (isMatView()) counts.chestHi = counts.chests = matChestCount();
  Object.keys(counts).forEach(function (key) {
    var el = document.querySelector('label[data-key="' + key + '"] .ly-count');
    if (el) el.textContent = counts[key];
  });
}
function refreshMap() {
  clearTimeout(searchInput._t);
  clearSearch();
  hideTip();
  state.hover = state.clickPos = null;
  clearSelection();
  refreshVisibleData();
  hits = [];
  syncLayerUI();
  dirty = true;
  ensureFrame();
}
function focusArea(r, animate) {
  var x = (r.rect[0] + r.rect[2]) / 2, y = (r.rect[1] + r.rect[3]) / 2;
  var z = clamp(Math.min(viewW * .8 / (r.rect[2] - r.rect[0]), viewH * .65 / (r.rect[3] - r.rect[1])), minZoom, 3.4);
  if (animate) flyTo(x, y, z, 420);
  else {
    fly = null;
    cam.x = x; cam.y = y; cam.zoom = z;
    clampCam(); dirty = true; ensureFrame();
  }
}
function revealArea(r) {
  if (!r) return;
  setPainting(false);
  document.body.classList.remove('side-open');
  fog.reveal(r.id);
  refreshMap();
  focusArea(r, true);
}
function setPainting(value) {
  if (fog.drawing) finishStroke();
  painting = !!value && !fog.full;
  $('brushBar').hidden = !painting;
  $('brushCursor').hidden = true;
  $('drawMode').setAttribute('aria-pressed', String(painting));
  $('blankState').hidden = !fog.empty || painting;
  stageEl.classList.toggle('painting', painting);
  if (painting) {
    document.body.classList.remove('side-open');
    clearSelection();
    hideTip();
    closeResults();
    fly = null;
    showSpoilerHint();
  }
}
var spoilerHintTimer = 0;
function showSpoilerHint() {
  var el = $('spoilerHint'); if (!el) return;
  var touch = !!(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
  el.textContent = touch
    ? tr('防剧透已开启：按住拖动涂开黑幕，或点左侧地名逐区揭开。', 'Fog of war is on: drag to paint or pick an area on the left.')
    : tr('防剧透已开启：左键清除黑幕，中键拖动移动地图。', 'Fog of war is on: left-click to clear the fog, middle-drag to pan.');
  el.classList.remove('hidden');
  clearTimeout(spoilerHintTimer);
  spoilerHintTimer = setTimeout(function () { el.classList.add('hidden'); }, 2000);
}
function finishStroke() {
  if (!fog.drawing) return;
  penId = null;
  fog.end();
  refreshMap();
}
function handleBrush(e) {
  if (!painting) return;
  if (e.type === 'pointerdown') {
    if (e.button !== 0 || (e.buttons & 4)) return;
  } else {
    if (penId === null || penId !== e.pointerId || (e.buttons & 4)) return;
  }
  e.stopImmediatePropagation();
  if (penId !== null && penId !== e.pointerId) return;
  var pt = eventPos(e), wp = worldAt(pt.x, pt.y), r = +$('brushSize').value;
  var cursor = $('brushCursor');
  cursor.hidden = e.pointerType === 'touch' || e.type === 'pointercancel' || e.type === 'pointerleave';
  cursor.style.width = cursor.style.height = (2 * r) + 'px';
  cursor.style.transform = 'translate(' + (pt.x - r) + 'px,' + (pt.y - r) + 'px)';
  if (e.type === 'pointerdown') {
    fly = null;
    penId = e.pointerId;
    canvas.setPointerCapture(e.pointerId);
    fog.begin(wp.x, wp.y, r / cam.zoom);
  } else if (e.type === 'pointermove') {
    if (!fog.drawing) return;
    fog.extend(wp.x, wp.y);
  } else if (e.type === 'pointerup' || e.type === 'pointercancel') {
    if (e.type === 'pointerup') fog.extend(wp.x, wp.y);
    finishStroke();
  }
  dirty = true;
  ensureFrame();
}
function pickMapFile() {
  var input = $('importMapFile');
  if (typeof window.showOpenFilePicker === 'function' && window.isSecureContext !== false) {
    try {
      var opened = window.showOpenFilePicker({
        id: 'redcloud-map-import',
        multiple: false,
        startIn: 'documents',
        types: [{ description: tr('Terraria 地图文件 (.map)', 'Terraria map file (.map)'),
          accept: { 'application/octet-stream': ['.map'] } }]
      });
      opened.then(function (handles) {
        if (!handles || !handles.length) return null;
        return handles[0].getFile();
      }).then(function (file) {
        if (!file) return;
        input.value = '';
        importMapFile(file);
      }).catch(function (err) {
        if (err && err.name === 'AbortError') return;
        input.value = '';
        input.click();
      });
      return;
    } catch (e) {}
  }
  input.value = '';
  input.click();
}
function importMapErrorMessage(err) {
  var code = err && err.code ? err.code : '';
  if (code === 'size') {
    var dims = err.width && err.height ? err.width + '×' + err.height : '?';
    return tr('世界尺寸不匹配：文件为 ' + dims + '，当前地图为 ' + WIDTH + '×' + HEIGHT + '。请选择同一世界的地图文件。',
      'World size mismatch: file is ' + dims + ', this map is ' + WIDTH + '×' + HEIGHT + '. Choose a .map from the same world.');
  }
  if (code === 'magic' || code === 'kind') return tr('这不是有效的 Terraria .map 文件。','This is not a valid Terraria .map file.');
  if (code === 'inflate' || code === 'format') return tr('无法解析地图数据（文件可能已损坏或由其他版本生成）。','Could not read the map data (the file may be corrupted or from another version).');
  if (code === 'empty') return tr('文件里没有已揭示的区域。','The file contains no explored area.');
  if (code === 'truncated' || code === 'tiles') return tr('地图文件不完整或数据尺寸不符。','The map file is incomplete or its tile data does not match.');
  if (code === 'too_complex') return tr('探索区域过于零散，无法导入。','The explored area is too fragmented to import.');
  return tr('导入失败：无法读取这个文件。','Import failed: could not read this file.');
}
function importMapFile(file) {
  if (!file) return Promise.resolve();
  var btn = $('importMap');
  var oldLabel = btn.textContent;
  btn.disabled = true;
  btn.textContent = tr('正在解析…', 'Reading…');
  var buffer;
  return file.arrayBuffer().then(function (buf) {
    buffer = buf;
    // Let the button repaint before the synchronous decoding work.
    return new Promise(function (done) { setTimeout(done, 30); });
  }).then(function () {
    return RedCloudAtlas.parseTerrariaMap(buffer, WIDTH, HEIGHT);
  }).then(function (mask) {
    mask.fileName = file.name;
    var world = mask.worldName || tr('未知世界', 'Unknown world');
    var pct = (Math.round(mask.percent * 10) / 10) + '%';
    var revNo = Number(mask.revealedTiles || 0).toLocaleString('en-US');
    var totNo = Number(mask.totalTiles || 0).toLocaleString('en-US');
    var revLine = tr('已揭示：' + pct + '（' + revNo + ' / ' + totNo + ' 可达格，不含四周 40 格世界边界）',
      'Revealed: ' + pct + ' (' + revNo + ' / ' + totNo + ' accessible tiles; the 40-tile outer border is excluded)');
    var ok = window.confirm(tr(
      '导入 .map 会覆盖浏览器里当前保存的探索进度：已揭开的分区、手绘笔迹和撤销记录都会被替换。\n\n' +
      '文件：' + file.name + '\n世界：' + world + '（' + mask.width + '×' + mask.height + '）\n' +
      revLine + '\n\n确定导入吗？',
      'Importing a .map file overwrites the exploration saved in this browser: revealed areas, painted strokes and undo history will be replaced.\n\n' +
      'File: ' + file.name + '\nWorld: ' + world + ' (' + mask.width + '×' + mask.height + ')\n' +
      revLine + '\n\nImport this file?'));
    if (!ok) { toast(tr('已取消导入。', 'Import cancelled.')); return; }
    var result = fog.importMask(mask);
    setPainting(false);
    refreshMap();
    fitAll();
    document.body.classList.remove('side-open');
    var msg = tr('已导入「' + world + '」的地图进度：揭示 ' + pct + '（按可达区域统计，不含四周 40 格边界），覆盖了浏览器此前保存的揭示区域。',
      'Imported map progress from "' + world + '": ' + pct + ' revealed (accessible area; outer 40-tile border excluded); previous browser progress was overwritten.');
    if (!result.saved) msg += tr('（浏览器无法保存，刷新后需要重新导入）', ' (browser storage unavailable; re-import after reload)');
    toast(msg, 5200);
  }).catch(function (err) {
    toast(importMapErrorMessage(err), 5200);
  }).then(function () {
    btn.disabled = false;
    btn.textContent = oldLabel;
  });
}
function bindExploration() {
  if ($('importMap')) $('importMap').title = tr(
    '从 Terraria / tModLoader 的 .map 文件导入已探索区域；会覆盖浏览器里当前的揭示进度。文件通常在 文档\\My Games\\Terraria\\Players\\<角色名>\\ 或 tModLoader\\Players\\<角色名>\\ 下。',
    'Import explored areas from a Terraria / tModLoader .map file; overwrites the exploration stored in this browser. Usually under Documents\\My Games\\Terraria\\Players\\<character>\\ or tModLoader\\Players\\<character>\\.');
  var areaList = $('areaList');
  areaList.innerHTML = phaseList.map(function (era, i) {
    var list = atlas.ordered.filter(r => r.era === era);
    return '<details class="' + ['pre','hm','shm'][i] + '"' + (i === 0 ? ' open' : '') + '>' +
      '<summary><i></i>' + phaseTitle(era) + '<small data-era="' + era + '"></small></summary>' +
      '<div class="area-scroll">' + list.map(function (r) {
        var num = String(atlas.ordered.indexOf(r) + 1).padStart(2, '0');
        return '<button type="button" data-z="' + r.id + '"><small>' + num + '</small><span>' +
          esc(annotated(r,r.name)) + '</span></button>';
      }).join('') + '</div></details>';
  }).join('');
  areaList.addEventListener('click', function (e) {
    var btn = e.target.closest('button[data-z]');
    if (btn) revealArea(regions[+btn.dataset.z]);
  });
  areaList.querySelectorAll('details').forEach(function (el) {
    el.addEventListener('toggle', function () {
      if (el.open) areaList.querySelectorAll('details').forEach(other => { if (other !== el) other.open = false; });
    });
  });
  $('exploreToggle').onclick = function () {
    var hide = $('exploreBody').hidden = !$('exploreBody').hidden;
    this.textContent = hide ? '▸' : '▾';
    this.setAttribute('aria-expanded', String(!hide));
  };
  $('sideRail').onclick = function () {
    var closed = document.body.classList.toggle('side-collapsed');
    this.setAttribute('aria-expanded', String(!closed));
    this.textContent = closed ? '›' : '‹';
    resize();
  };
  $('importMap').onclick = function () { pickMapFile(); };
  $('importMapFile').onchange = function () {
    var input = this, file = input.files && input.files[0];
    if (!file) return;
    importMapFile(file).then(function () { input.value = ''; });
  };
  $('drawMode').onclick = $('mobileBrush').onclick = function () { setPainting(!painting); };
  $('brushDone').onclick = function () { setPainting(false); };
  $('mobileList').onclick = $('blankDirectory').onclick = function () { $('zoneDirectory').showModal(); };
  $('undoReveal').onclick = $('brushUndo').onclick = function () {
    if (fog.drawing) return;
    fog.undo();
    if (fog.full) setPainting(false);
    refreshMap();
  };
  $('showAll').onclick = function () {
    setPainting(false);
    fog.toggleFull();
    refreshMap();
    if (fog.full) fitAll();
    else if (fog.count) focusArea(fog.last, true);
    document.body.classList.remove('side-open');
  };
  $('hideAll').onclick = function () {
    setPainting(false);
    fog.reset(false);
    refreshMap();
    document.body.classList.remove('side-open');
  };
  $('goSpawn').onclick = $('blankSpawn').onclick = function () { revealArea(regions[0]); };
  ['pointerdown','pointermove','pointerup','pointercancel','pointerleave'].forEach(function (type) {
    canvas.addEventListener(type, handleBrush, true);
  });
  canvas.addEventListener('lostpointercapture', finishStroke);
  window.addEventListener('blur', finishStroke);
  document.addEventListener('keydown', function (e) {
    if (!painting || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
    if (e.key === 'Escape') { setPainting(false); e.stopImmediatePropagation(); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
      e.preventDefault();
      $('brushUndo').click();
    }
  }, true);
  updateExploreUI();
}

var filterPhase = 'all';
try {var fp=localStorage.getItem('redcloud-zone-filter');if(phaseList.indexOf(fp)>=0)filterPhase=fp;}catch(e){}
function phaseName(era){return (eras[era]||{}).zh||era;}
function roleName(b){return roleNames[b.role]||'遭遇';}
function isBossEntry(b){return b.role==='boss'||b.role==='field';}
function pinVisible(b){return layers.bosses&&(eraEnabled(b.era)||(b.tiers&&layers.eraHm))&&(!layers.onlyBoss||isBossEntry(b));}
function zoneVisible(r){return fog.has(r.id)&&layers.regions&&(filterPhase==='all'||r.era===filterPhase);}
function regionRings(r){return (r.enclaves&&r.enclaves.length)?[r.poly].concat(r.enclaves):[r.poly];}
function zonePath(r,z,ox,oy){
  ctx.beginPath();
  regionRings(r).forEach(function(ring){
    for(var i=0;i<ring.length;i++){var p=ring[i],x=p[0]*z+ox,y=p[1]*z+oy;if(i)ctx.lineTo(x,y);else ctx.moveTo(x,y);}
    ctx.closePath();
  });
}
function ringContains(poly,x,y){
  var on=false;
  for(var i=0,j=poly.length-1;i<poly.length;j=i++){
    var p=poly[i],q=poly[j];
    if((p[1]>y)!==(q[1]>y)&&x<(q[0]-p[0])*(y-p[1])/(q[1]-p[1])+p[0])on=!on;
  }
  return on;
}
function zoneContains(r,x,y){
  if(x<r.rect[0]||x>r.rect[2]||y<r.rect[1]||y>r.rect[3])return false;
  var rings=regionRings(r);
  for(var i=0;i<rings.length;i++)if(ringContains(rings[i],x,y))return true;
  return false;
}
function regionAt(x,y,visibleOnly){
  for(var i=0;i<regions.length;i++){
    var r=regions[i];
    if(fog.has(r.id)&&(!visibleOnly||zoneVisible(r))&&zoneContains(r,x,y))return r;
  }
  return null;
}
function drawZones(z,ox,oy,cw,ch){
  ctx.save();ctx.lineJoin='round';
  var solo=filterPhase!=='all', sel=state.selected;
  if(solo){ctx.fillStyle='rgba(3,8,17,.33)';ctx.fillRect(ox,oy,WIDTH*z,HEIGHT*z);}
  for(var i=0;i<regions.length;i++){
    var r=regions[i],a=r.rect;
    if(!zoneVisible(r)||a[0]*z+ox>cw||a[1]*z+oy>ch||a[2]*z+ox<0||a[3]*z+oy<0)continue;
    var focus=sel&&sel.kind==='region'&&sel.ref===r;
    zonePath(r,z,ox,oy);
    if(layers.zoneFill){
      var density=solo?.37:z<.28?.235:z<.7?.155:.107;
      if(EXPORT_ACTIVE&&!solo)density=.10;
      if(r.estimate)density*=.67;
      ctx.fillStyle=rgba(r.color,focus?.32:density);
      ctx.fill();
    }
    ctx.setLineDash(r.estimate?[5,4]:[]);
    var size=(focus?2.9:solo?2:1.18)+.26*Math.min(2,z);
    ctx.lineWidth=size+1.55;ctx.strokeStyle='rgba(5,11,22,.54)';ctx.stroke();
    ctx.lineWidth=size;ctx.strokeStyle=rgba(r.color,focus?1:solo?.99:.88);ctx.stroke();
  }
  ctx.restore();
}
function ensurePhase(era){
  var k={PreHardmode:'eraPre',Hardmode:'eraHm',SuperHardmode:'eraShm'}[era];if(k)layers[k]=true;
}
function syncZones(){
  var flow=isFlowView(),all=filterPhase==='all',dock=$('areaDock');
  dock.classList.remove('hidden');
  dock.querySelectorAll('[data-phase]').forEach(function(btn){btn.setAttribute('aria-pressed',String(layers.regions&&btn.dataset.phase===filterPhase));});
  var foot=$('zoneFoot'),show=flow&&layers.regions;
  foot.classList.toggle('hidden',!show);
  var count=regions.filter(zoneVisible).length;
  if (IS_EN) foot.innerHTML = all ? '<b>Areas</b> First access (border colour)　·　<b>Shapes</b> Encounter phase　·　Select an area for tips' : phaseTitle(filterPhase) + ' · ' + count + ' areas · ' + T(phaseDetails[phaseList.indexOf(filterPhase)]);
  else foot.innerHTML=all?'<b>分区</b> 首次探索阶段（边框颜色）　<span>·</span>　<b>外框</b> 遭遇阶段　<span>·</span>　点分区查看通路':'<b>'+phaseName(filterPhase)+' · '+count+' 处</b>　'+phaseDetails[phaseList.indexOf(filterPhase)]+'可新探索的区域　<span>·</span>　首领标记独立显示';
  var areaGroup=$('regionControls');if(areaGroup)areaGroup.hidden=!layers.regions;
  ['eraPre','eraHm','eraShm'].forEach(function(key,i){var num=document.querySelector('label[data-key="'+key+'"] .ly-count');if(num)num.textContent=BOSS.bosses.filter(function(b){return b.era===phaseList[i]&&(!layers.onlyBoss||isBossEntry(b));}).length;});
  var countNode=$('zoneVisibleCount');if(countNode)countNode.textContent=count+' / '+regions.length;
  var note=$('regionRule');if(note)note.hidden=!layers.regions;
  var n=$('markerCount');if(n)n.textContent=BOSS.bosses.filter(pinVisible).length;
  var only=$('bossOnly');if(only){only.setAttribute('aria-pressed',String(!!layers.onlyBoss));only.disabled=!layers.bosses;}
  syncStageToolsBottom();
}
function setZones(value){
  var sameView=VIEW_MODE==='flow';
  if(!sameView){VIEW_MODE='flow';saveViewMode();clearSelection();renderLayerPanel();}
  // Clicking the active phase button again cancels the area filter (same as hiding areas).
  var cancel=sameView&&layers.regions&&filterPhase===value;
  layers.regions=!cancel;
  if(layers.regions)filterPhase=value;
  try{localStorage.setItem('redcloud-zone-filter',filterPhase);}catch(e){}
  if(state.selected&&state.selected.kind==='region'&&!zoneVisible(state.selected.ref))clearSelection();
  saveLayers();syncLayerUI();hideTip();dirty=true;ensureFrame();
}
function zoneZoom(r){
  var width=r.rect[2]-r.rect[0],height=r.rect[3]-r.rect[1];
  return clamp(Math.min(viewW*.78/width,viewH*.7/height),minZoom,1.25);
}
function openZone(r){
  if(!r||!fog.has(r.id))return;
  if(VIEW_MODE!=='flow'){VIEW_MODE='flow';saveViewMode();renderLayerPanel();}
  if(filterPhase!=='all'&&filterPhase!==r.era)filterPhase=r.era;
  layers.regions=true;
  setZones(filterPhase);
  selectObj('region',r);
  flyTo((r.rect[0]+r.rect[2])/2,(r.rect[1]+r.rect[3])/2,zoneZoom(r),550);
}
function bindAtlas(){
  $('areaDock').addEventListener('click',function(e){
    var b=e.target.closest('button');if(!b)return;
    if(b.dataset.phase)setZones(b.dataset.phase);
    if(b.id==='zoneListBtn'){$('zoneDirectory').showModal();hideTip();}
  });
  $('smPlus').onclick=function(){zoomCenter(1.45);};
  $('smMinus').onclick=function(){zoomCenter(1/1.45);};
  $('smFit').onclick=function(){clearSelection();fitAll();};
  var dlg=$('zoneDirectory');
  $('zoneCount').textContent=IS_EN?regions.length+' areas':'共 '+regions.length+' 处';
  $('zoneGrid').innerHTML=phaseList.map(function(era,i){
    var list=atlas.ordered.filter(function(z){return z.era===era;});
    return '<section class="'+['pre','hm','shm'][i]+'"><h3><i></i>'+phaseName(era)+' <small>'+list.length+'</small></h3><p>'+phaseDetails[i]+'</p>'+
      list.map(function(z){return '<button type="button" data-z="'+z.id+'">'+(z.estimate?'<b>≈</b> ':'')+esc(annotated(z,z.name))+'</button>';}).join('')+'</section>';
  }).join('');
  $('zoneClose').onclick=function(){dlg.close();};
  dlg.addEventListener('click',function(e){
    var b=e.target.closest('button[data-z]');if(b){dlg.close();revealArea(regions[+b.dataset.z]);}
    if(e.target===dlg){var box=dlg.getBoundingClientRect();if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)dlg.close();}
  });
}

function lookupKey(s){return String(s||'').normalize('NFKC').toLowerCase().replace(/[\s,.，。·*—_’'“”"「」【】（）()&\-:：]/g,'');}
function nameRank(b,text){
  var query=lookupKey(text);if(!query)return 50;
  if(lookupKey(b.n)===query)return 0;
  if([b.en,b.k,b.old,b.legacy].concat(b.aliases||[]).some(function(a){return lookupKey(a)===query;}))return 1;
  if(lookupKey(b.n).indexOf(query)>=0)return 2;
  if((b.aliases||[]).some(function(a){return lookupKey(a).indexOf(query)>=0;}))return 3;
  return 50;
}
function pinSearchRow(b){
  var sub=(b.route?currentRoute(b)+' · ':'')+roleName(b)+' · '+stageText(b);
  if(b.epithet)sub+=' · '+b.epithet;
  if(!IS_EN&&b.en)sub+=' · '+b.en;
  if(b.special)sub+=' · '+b.special;
  else if(b.k==='Gigas'||b.k==='RedKnight'||b.k==='IceGigas'||b.k==='BlackKnight'||b.k==='Deerclops'||b.k==='AncientDemon'){
    var r=regionAt(b.x,b.y,false);if(r)sub+=' · '+annotated(r,r.name);
  }
  sub+=' · ('+b.x+', '+b.y+')';
  return {group:isBossEntry(b)?'首领定位':(b.role==='summon'?'召唤物位置':'其他标记'),ico:b.sh==='square'?'□':b.sh==='triangle'?'△':'○',title:displayPin(b),sub:sub,kind:'boss',ref:b,pinMatch:true};
}
function areaRow(r){
  return {group:'可探索区域 · '+phaseName(r.era),ico:r.estimate?'≈':'▧',title:annotated(r,r.name),sub:(r.estimate?'推测 · ':'')+r.desc.slice(0,48),kind:'region',ref:r};
}
function specialSearch(ql){
  var key=ql.replace('pre-hardmode','肉前').replace('super hardmode','卓后').replace('hardmode','肉后').replace('regions','区域').replace('areas','区域').replace('bosses','boss').replace('main','主线').replace('side','支线').replace(/[\s·]/g,'');
  if (key === 'dawnborn' || key === '黎明之子') {
    return BOSS.bosses.filter(b => b.epithetEn === 'Dawnborn').map(pinSearchRow);
  }
  if(/^(主线|支线)(?:boss|首领)?$/i.test(key)){
    return BOSS.bosses.filter(b=>b.route===(key.startsWith('主线')?'main':'side')).map(pinSearchRow);
  }
  if(/^(boss|bosses|首领|所有首领|全部首领|boss列表|首领列表)$/i.test(key)){
    return BOSS.bosses.filter(isBossEntry).sort(function(a,b){return phaseList.indexOf(a.era)-phaseList.indexOf(b.era);}).map(pinSearchRow);
  }
  if(/^(肉前|肉后|卓后)?(区域|分区|可探索区域|探索分区|可探索|地图区域)?$/.test(key)&&key){
    var stage=key.match(/^(肉前|肉后|卓后)/);
    return REG.regions.filter(function(r){return !stage||phaseName(r.era)===stage[1];}).sort(function(a,b){return phaseList.indexOf(a.era)-phaseList.indexOf(b.era);}).map(areaRow);
  }
  var query=key.match(/^(肉前|肉后|卓后)(?:boss|首领)$/i);
  if(query)return BOSS.bosses.filter(function(b){return isBossEntry(b)&&phaseName(b.era)===query[1];}).map(pinSearchRow);
  return null;
}

function markerPath(b,x,y,r){
  ctx.beginPath();
  if(b.sh==='square')ctx.rect(x-r,y-r,r*2,r*2);
  else if(b.sh==='triangle'){
    ctx.moveTo(x,y-r);ctx.lineTo(x-r*.87,y+r*.5);ctx.lineTo(x+r*.87,y+r*.5);ctx.closePath();
  }else ctx.arc(x,y,r,0,Math.PI*2);
}
function drawEncounterPins(z,ox,oy,cw,ch,pct){
  var labels=[];
  if(!layers.bosses)return labels;
  var seq=BOSS.bosses.filter(pinVisible).slice().sort(function(a,b){return Number(isBossEntry(a))-Number(isBossEntry(b))||b.r-a.r;});
  ctx.save();ctx.lineJoin='round';
  for(var i=0;i<seq.length;i++){
    var b=seq[i], x=b.x*z+ox,y=b.y*z+oy,main=isBossEntry(b);
    var sr=Math.max(b.r*z,main?Math.min(6.5,3.5+z*14):Math.min(4.35,2.35+z*11));
    if(b.sh==='triangle')sr=Math.max(sr,main?Math.min(8.4,4.1+z*19):4.8);
    var pad=sr+85;
    if(x<-pad||y<-pad||x>cw+pad||y>ch+pad)continue;
    var strong=main?'#ffe4ad':b.role==='summon'?'#88e3ff':b.role==='event'?'#b7d2ff':'#d3dcea';
    var lw=clamp((main?1.58:1.16)+z*1.8,1,4.8);
    ctx.save();
    if(!main&&sr>5.7)ctx.setLineDash([4,3]);
    markerPath(b,x,y,sr);
    ctx.lineWidth=lw+(main?2.75:2.15);ctx.strokeStyle='rgba(8,11,18,.94)';ctx.stroke();
    ctx.lineWidth=lw;ctx.strokeStyle=strong;ctx.stroke();
    if(sr<13){ctx.fillStyle=main?'rgba(95,21,30,.85)':'rgba(15,29,51,.83)';ctx.fill();}
    ctx.setLineDash([]);
    var dot=main?clamp(1.8+z*3,2,5.3):clamp(1.6+z*2.2,1.8,4);
    if(main){
      ctx.beginPath();ctx.arc(x,y,dot,0,Math.PI*2);ctx.fillStyle=b.route==='main'?'#ffbb50':'#73caff';ctx.fill();
      ctx.strokeStyle=sr<13?'#fff2d8':'#1b0e12';ctx.lineWidth=sr<13?.68:1.4;ctx.stroke();
    }else if(b.role==='summon'){
      drawDiamond(x,y,dot+1,'#8ae7ff','#122038',1.2);
    }else{
      ctx.beginPath();ctx.moveTo(x-dot,y-dot);ctx.lineTo(x+dot,y+dot);ctx.moveTo(x-dot,y+dot);ctx.lineTo(x+dot,y-dot);
      ctx.lineWidth=3.1;ctx.strokeStyle='#091321';ctx.stroke();ctx.lineWidth=1.3;ctx.strokeStyle=strong;ctx.stroke();
    }
    ctx.restore();
    hits.push({kind:'boss',ref:b,type:'circle',cx:x,cy:y,r:Math.max(7,sr+lw/2),visualRadius:sr});
    var d=Math.min(15,sr+2);
    placed.push({x0:x-d,y0:y-d,x1:x+d,y1:y+d});
    var selectedPin=state.selected&&state.selected.ref===b;
    // Never collect labels for encounters off-screen or hugging the viewport edge: their labels
    // would otherwise be clamped and pile up along the edge (same rule as treasure labels).
    if((pct>=34&&(EXPORT_ACTIVE||selectedPin||(x>=24&&x<=cw-24&&y>=24&&y<=ch-24)))||selectedPin)labels.push({b:b,sx:x,sy:y,sr:sr,main:main});
  }
  ctx.restore();return labels;
}
function drawEncounterLabels(labels,z,pct){
  if(!labels.length)return;
  ctx.save();ctx.lineJoin='round';ctx.textAlign='center';ctx.textBaseline='middle';
  labels.sort(function(a,b){
    var sel=state.selected&&state.selected.ref;
    return Number(sel===b.b)-Number(sel===a.b)||Number(b.main)-Number(a.main)||Number(!!b.b.epithet)-Number(!!a.b.epithet)||a.b.y-b.b.y;
  });
  for(var i=0;i<labels.length;i++){
    var L=labels[i],b=L.b,strong=L.main,selected=state.selected&&state.selected.ref===b;
    var fs=clamp(10+z*(strong?10:6.5),12,strong?24:18);
    if (IS_EN && b.n && b.n.length > 22) fs=Math.min(fs,Math.max(12,viewW*1.35/b.n.length));
    var lines=[],extra=pct>=55?bossFullDropExtra(b):null,summary=bossDropSummary(b);
    function line(text,size,color,weight){
      ctx.font=weight+' '+size+'px '+FONT;
      lines.push({text:text,font:ctx.font,sz:size,w:ctx.measureText(text).width,fill:color,h:size+3});
    }
    if (b.route) line((b.epithet ? b.epithet + '  ·  ' : '') + currentRoute(b),
      Math.max(10, fs * .64), b.route === 'main' ? '#ffcd71' : '#93d3ff', '800');
    if (b.tiers) line(stageText(b), Math.max(10, fs * .74), '#e2cbff', '800');
    line(displayPin(b),fs,strong?'#ff625b':b.role==='summon'?'#98e7ff':'#e5ecfa',strong?'900':'700');
    if(summary)line('掉落  '+summary,clamp(fs*.72,10,14.5),'#ffdc80','700');
    if(extra&&extra.text)line(summary?extra.text:extra.text.replace(/^另有：/,'掉落  '),clamp(fs*.61,10,12.8),'#e4ebfc','600');
    var chosen=null,bw=0,bh=0;
    var gap=L.sr+8,cx=L.sx,cy=L.sy;
    var topFirst=b.k!=='Plantera'&&b.k!=='CursedDragon'&&b.k!=='TrueDeath';
    for(var pass=0;pass<3&&!chosen;pass++){
      bw=Math.max.apply(null,lines.map(function(l){return l.w;}))+9;
      bh=lines.reduce(function(n,l){return n+l.h;},0)+4;
      var yd=gap+bh/2,xd=gap+bw/2,sg=topFirst?-1:1;
      var slots=[[0,sg*yd],[0,-sg*yd],[xd,0],[-xd,0],[0,sg*(yd+bh+5)],[0,-sg*(yd+bh+5)],[xd,sg*yd],[-xd,sg*yd],[xd,-sg*yd],[-xd,-sg*yd],[0,sg*(yd+bh*2+9)],[0,-sg*(yd+bh*2+9)]];
      if (!fog.full) slots.splice(2, 0, [bw*.23,sg*yd],[-bw*.23,sg*yd],[bw*.23,-sg*yd],[-bw*.23,-sg*yd]);
      var candidates=slots.map(function(s){
        var xx=clamp(cx+s[0],bw/2+3,viewW-bw/2-3),yy=clamp(cy+s[1],bh/2+2,viewH-bh/2-2);
        return {x:xx,y:yy,x0:xx-bw/2,x1:xx+bw/2,y0:yy-bh/2,y1:yy+bh/2};
      });
      for(var j=0;j<candidates.length;j++){
        var a=candidates[j];
        var wp = worldAt(a.x, a.y);
        if (inView(a) && !collides(a,1.5) && insideFogWindow(wp.x, wp.y, bw/z, bh/z)) { chosen=a; break; }
      }
      if(chosen||lines.length<=((b.route||b.tiers)?2:1))break;
      lines.pop();
    }
    if(!chosen)continue;
    placed.push(chosen);
    if(Math.abs(chosen.x-cx)>16||Math.abs(chosen.y-cy)>gap+bh/2+10){
      var endX=clamp(cx,chosen.x0,chosen.x1),endY=clamp(cy,chosen.y0,chosen.y1);
      var len=Math.hypot(endX-cx,endY-cy);
      if(len>L.sr+1){
        ctx.beginPath();ctx.moveTo(cx+(endX-cx)*L.sr/len,cy+(endY-cy)*L.sr/len);ctx.lineTo(endX,endY);
        ctx.lineWidth=2.5;ctx.strokeStyle='#10151cbb';ctx.stroke();ctx.lineWidth=1;ctx.strokeStyle='#ffeac3cf';ctx.stroke();
      }
    }
    var yy=chosen.y0+2;
    for(var k=0;k<lines.length;k++){
      var l=lines[k];ctx.font=l.font;
      var base=yy+l.h/2;
      ctx.lineWidth=clamp(l.sz*.28,3.1,6.8);ctx.strokeStyle='#080912';ctx.strokeText(l.text,chosen.x,base);
      ctx.fillStyle=l.fill;ctx.fillText(l.text,chosen.x,base);yy+=l.h;
    }
    hits.push({kind:'boss',ref:b,type:'rect',x0:chosen.x0,y0:chosen.y0,x1:chosen.x1,y1:chosen.y1});
  }
  ctx.restore();
}
function hitAt(mx,my){
  var pos = worldAt(mx, my);
  if (!fog.visible(pos.x, pos.y)) return null;
  var pick=null,score=Infinity;
  for(var i=hits.length-1;i>=0;i--){
    var h=hits[i];
    if(h.type==='circle'){
      var dx=mx-h.cx,dy=my-h.cy,dist=Math.sqrt(dx*dx+dy*dy);
      if(dist>h.r)continue;
      if(h.kind!=='boss')return h;
      // The closest centre wins, even when two encounters share a large ring.
      var v=dist<7?dist:Math.min(12+dist,10+Math.abs(dist-h.visualRadius));
      if(v<score){pick=h;score=v;}
    }else if(mx>=h.x0&&mx<=h.x1&&my>=h.y0&&my<=h.y1){
      if(h.kind!=='region')return h;
      if(!pick){pick=h;score=8;}
    }
  }
  if(pick)return pick;
  if(isFlowView()&&layers.regions){
    var wp=worldAt(mx,my),zone=regionAt(wp.x,wp.y,true);
    if(zone)return {kind:'region',ref:zone};
  }
  return null;
}

var layerDefs = [
  { title: '宝藏（宝箱）', rows: [
    { key: 'stars', label: '★ 重要宝藏标签', sw: '<span style="color:#ffd166">★</span>', count: (stats.chestsStarred || 0) + (stats.specialTreasures || 0), tip: '去重后：稀有度≥4 的装备全部列出 + 评分≥' + (CH.threshold || 64) + ' 的物品；缩放 ≥ 42% 显示' },
    { key: 'chests', label: '全部宝箱（含矿锭）', sw: '<span style="color:#e0b05a">▣</span>', count: (stats.chestsNonEmpty || 0) + (stats.specialTreasures || 0), tip: '非空宝箱（不再单独区分矿锭箱；未上锁的暗影宝箱也按普通宝箱显示）；缩放 ≥ 28% 显示，矿锭名称在 ≥ 55% 显示' },
    { key: 'chestHi', label: '高亮全部宝箱', sw: '<span style="color:#fff3b0">◎</span>', count: (stats.chestsNonEmpty || 0) + (stats.specialTreasures || 0), tip: '给所有宝箱加亮色光环与描边，普通/无★宝箱也一眼可见；仅影响外观，缩放 ≥ 28% 生效' }
  ] },
  { title: '盔甲架 / 套装', rows: [
    { key: 'stands', label: '盔甲架（DisplayDoll）', sw: '<span style="color:#8fe8ff">⛨</span>', count: stats.stands, tip: '共 ' + (stats.stands || 0) + ' 个有装备的盔甲架；缩放 ≥ 26% 显示图标，≥ 36% 显示套装名' }
  ] },
  { title: '遭遇标记', rows: [
    { key: 'bosses', label: '标记与掉落', sw: '<span style="color:#ffcf66">◯</span>', count: stats.bosses },
    { key: 'eraPre', label: '肉前', sw: '○', sub: true, tip: '肉前首领与遭遇点 · 圆形', count: 32 },
    { key: 'eraHm', label: '肉后', sw: '□', sub: true, tip: '肉后首领与遭遇点 · 方形', count: 21 },
    { key: 'eraShm', label: '卓后', sw: '△', sub: true, tip: '卓后首领与遭遇点 · 三角形', count: 35 }
  ] },
  { title: '隐藏要素', rows: [
    { key: 'soul', label: '绿色骷髅头（含战利品）', sw: '<span style="color:#6ff07a">☠</span>', count: stats.soulSkulls, tip: '共 ' + (stats.soulSkulls || 0) + ' 处（含原灵魂奖励骷髅 1 处，已合并；不再区分左右方向）；缩放 ≥ 36% 显示战利品文字，其中武器/饰品奖励自动标注（不会被其他标签挤掉）' },
    { key: 'hanging', label: '绿色悬挂骷髅', sw: '<span style="color:#8ef58a">⚲</span>', count: stats.hanging, tip: '共 ' + (stats.hanging || 0) + ' 处；缩放 ≥ 36% 显示战利品文字，其中武器/饰品奖励自动标注（不会被其他标签挤掉）' },
  ] },
  { title: '余烬（Ember）', rows: [
    { key: 'emberPale', label: '苍白余烬（Pale Ember）', sw: '<span style="color:#ffe1a0">✦</span>', count: stats.emberPale, tip: '武器强化 +1～+5 段材料；世界存档里是 2×2 黄队块，开档时由模组转成浮动余烬' },
    { key: 'emberRadiant', label: '辉光余烬（Radiant Ember）', sw: '<span style="color:#ff8fd4">✦</span>', count: stats.emberRadiant, tip: '武器强化 +6～+8 段材料；世界存档里是 2×2 粉队块' },
    { key: 'emberAstral', label: '星界余烬（Astral Ember）', sw: '<span style="color:#8fe9ff">✦</span>', count: stats.emberAstral, tip: '武器强化 +9/+10 段材料，世界拾取极少；世界存档里是 2×2 蓝队块' }
  ] }
];
var geoLayerDefs = [
  { key: 'regions', label: '探索分区', sw: '<span class="miniSw"></span>', count: regions.length, tip: '切换地图的分区边框与阶段底色，不改变首领标记' },
  { key: 'places', label: '地名水印', sw: '<span style="color:#ffe3b0">文</span>', count: (PL && PL.places ? PL.places.length : 0) }
];

function layerRowHtml(r) {
  var label = rowLabelFor(r.key, VIEW_MODE) || r.label;
  var html = '<label class="ly-row' + (r.sub ? ' ly-sub' : '') + '" data-key="' + r.key + '"' + (r.tip ? ' title="' + esc(r.tip) + '"' : '') + '>' +
    '<input type="checkbox" data-key="' + r.key + '">' +
    '<span class="ly-swatch">' + (r.sw || '') + '</span>' +
    '<span class="ly-label">' + esc(label) + '</span>' +
    '<span class="ly-count"' + (r.key==='regions'?' id="zoneVisibleCount"':r.key==='bosses'?' id="markerCount"':'') + '>' + (r.count != null ? esc(String(r.count)) : '') + '</span></label>';
  if(r.key==='eraShm')html+='<div class="markerKey"><span><b style="color:#ffbb50">●</b> 主线　<b style="color:#73caff">●</b> 支线</span><button id="bossOnly" type="button" title="隐藏入侵、精英、事件及召唤物标记">只看首领</button></div>';
  if(r.key==='regions')html+='<div id="regionControls"><div class="areaParts"><label><input type="checkbox" data-key="zoneFill">分区底色</label></div></div><div id="regionRule">虚线或 ≈ 表示推测，点分区查看通路。</div>';
  if (r.key === 'places' && VIEW_MODE === 'flow') {
    html += '<div class="ly-slider" id="placeAlphaWrap" title="拖动滑块调节地名水印的不透明度">' +
      '<div class="ly-slider-head"><span>地名不透明度</span><span id="placeAlphaVal">' + Math.round(placeAlpha * 100) + '%</span></div>' +
      '<input id="placeAlpha" type="range" min="' + Math.round(PLACE_ALPHA_MIN * 100) + '" max="' + Math.round(PLACE_ALPHA_MAX * 100) +
      '" step="1" value="' + Math.round(placeAlpha * 100) + '" aria-label="地名不透明度"></div>';
  }
  return html;
}
function renderZoneOptions() {
  var host = $('zoneOptions');
  if (!host) return;
  var rows = geoLayerDefs.filter(function (r) { return layerRowVisible(r.key, VIEW_MODE); });
  var html = '<div class="zo-col zo-geo"><div class="ly-group">' + tr('地理标注', 'Geography') + '</div>';
  if (!rows.length) html += '<p class="zo-note">' + tr('探索分区和地名水印仅在战斗视图生效。', 'Areas and place names are available in Combat view.') + '</p>';
  rows.forEach(function (r) { html += layerRowHtml(r); });
  html += '</div><div class="zo-col zo-notes"><div class="ly-group">' + tr('标记与资料说明', 'Map key &amp; notes') + '</div>' +
    tr('<p>区域边框颜色表示首次探索阶段（绿肉前、橙肉后、紫卓后）；首领标记外框表示遭遇阶段：○ 肉前　□ 肉后　△ 卓后。金点主线，蓝点支线，× 为其他遭遇。主支线综合首领登记与深渊印记的要求整理。地名旁的时期只表示通常能抵达的阶段。</p><p>地区边界为示意，≈ 代表推测。计数和搜索按已揭开的范围更新。传送机两端都揭开后才连线，导出 PNG 也保留黑幕。</p>',
      '<p>Region border colours show first access (green Pre-Hardmode, orange Hardmode, purple Super Hardmode); encounter marker shapes show encounter phase: ○ Pre-Hardmode　□ Hardmode　△ Super Hardmode. Gold dots mark main bosses, blue dots mark side bosses, and × marks other encounters. Routes follow the encounter registry and the Abyss seal requirements.</p><p>Area phases show first access. Boundaries are approximate. ≈ marks a suggested route. Counts and search follow exploration. Connections require both ends. PNGs preserve the fog.</p>') +
    '</div>';
  host.innerHTML = html;
}
function renderLayerPanel() {
  var body = $('layersBody');
  var html = '' +
    '<div id="viewMode" class="view-mode">' +
      '<button type="button" data-mode="treasure" class="vm-btn' + (VIEW_MODE === 'treasure' ? ' active' : '') + '" title="' + tr('宝藏：只显示 ★ 标签、宝箱、盔甲架、隐藏要素与余烬', 'Treasure: ★ labels, chests, armor stands, secrets and embers') + '">' + tr('宝藏', 'Treasure') + '</button>' +
      '<button type="button" data-mode="mats" class="vm-btn' + (VIEW_MODE === 'mats' ? ' active' : '') + '" title="' + tr('材料：只显示矿锭、普通宝石（不含大宝石）与 XX之魂', 'Materials: bars, ordinary gems (no large gems) and souls') + '">' + tr('材料', 'Materials') + '</button>' +
      '<button type="button" data-mode="tele" class="vm-btn' + (VIEW_MODE === 'tele' ? ' active' : '') + '" title="' + tr('传送机：只显示底图与由电线连接的传送机对', 'Teleporters: basemap and wire-connected teleporter pairs') + '">' + tr('传送机', 'Teleporters') + '</button>' +
      '<button type="button" data-mode="flow" class="vm-btn' + (VIEW_MODE === 'flow' ? ' active' : '') + '" title="' + tr('战斗：探索分区、首领与其他遭遇与地名', 'Combat: areas, bosses, other encounters and place names') + '">' + tr('战斗', 'Combat') + '</button>' +
    '</div>' +
    '<div class="vm-note" id="viewModeNote"></div>';
  layerDefs.forEach(function (g) {
    var rows = g.rows.filter(function (r) { return layerRowVisible(r.key, VIEW_MODE); });
    if (!rows.length) return;
    html += '<div class="ly-group">' + esc(g.title) + '</div>';
    rows.forEach(function (r) { html += layerRowHtml(r); });
  });
  body.innerHTML = html;
  renderZoneOptions();
  syncLayerUI();
}
function buildLayerPanel() {
  var body = $('layersBody');
  renderLayerPanel();
  body.addEventListener('click', function (e) {
    if(e.target.closest('#bossOnly')){
      layers.onlyBoss=!layers.onlyBoss;
      if(state.selected&&state.selected.kind==='boss'&&!pinVisible(state.selected.ref))clearSelection();
      saveLayers();syncLayerUI();dirty=true;ensureFrame();return;
    }
    var btn = e.target.closest('button[data-mode]');
    if (!btn) return;
    var m = btn.dataset.mode;
    if (m === VIEW_MODE) return;
    var prevMode = VIEW_MODE;
    VIEW_MODE = m; saveViewMode();
    if (m === 'tele' || prevMode === 'tele' || m === 'flow' || prevMode === 'flow') clearSelection();
    else if (state.selected && state.selected.kind !== 'chest') clearSelection();
    else if (state.selected) updateDetails();
    hideTip(); renderLayerPanel(); dirty = true; ensureFrame();
  });
  function onLayerCheck(e) {
    var cb = e.target.closest('input[type=checkbox]');
    if (!cb) return;
    var key = cb.dataset.key;
    layers[key] = cb.checked;
    if(state.selected&&((state.selected.kind==='boss'&&!pinVisible(state.selected.ref))||(state.selected.kind==='region'&&!layers.regions)))clearSelection();
    saveLayers(); syncLayerUI(); dirty = true; ensureFrame();
    if (cb.checked) layerHint(key);
  }
  function onLayerInput(e) {
    if (!e.target || e.target.id !== 'placeAlpha') return;
    placeAlpha = clamp(parseInt(e.target.value, 10) / 100, PLACE_ALPHA_MIN, PLACE_ALPHA_MAX);
    savePlaceAlpha();
    var pav = $('placeAlphaVal');
    if (pav) pav.textContent = Math.round(placeAlpha * 100) + '%';
    dirty = true; ensureFrame();
  }
  body.addEventListener('change', onLayerCheck);
  body.addEventListener('input', onLayerInput);
  var zoneOpts = $('zoneOptions');
  if (zoneOpts) {
    zoneOpts.addEventListener('change', onLayerCheck);
    zoneOpts.addEventListener('input', onLayerInput);
  }
}
function syncLayerUI() {
  var matMode = isMatView(), teleMode = isTeleView(), flowMode = isFlowView();
  var vmBtns = document.querySelectorAll('#viewMode button[data-mode]');
  for (var vb = 0; vb < vmBtns.length; vb++) {
    vmBtns[vb].classList.toggle('active', vmBtns[vb].dataset.mode === VIEW_MODE);
  }
  var vnote = $('viewModeNote');
  if (vnote && IS_EN) vnote.textContent = teleMode ? RT.pairs.length + ' visible pairs. Line colors match the wires.'
    : matMode ? matChestCount() + (matChestCount() === 1 ? ' material chest.' : ' material chests.') + ' Zoom to 55% for names.'
    : flowMode ? 'Names appear at 34% zoom. Select a marker for details.' : 'Chests at 28% zoom. Starred gear at 42%.';
  else if (vnote) vnote.textContent = teleMode ? '共 '+RT.pairs.length+' 组传送机，连线颜色对应电线。'
      : matMode ? '共 '+matChestCount()+' 个材料宝箱。放大到 55% 可见材料名称。'
      : flowMode ? '放大到 34% 显示名称，点标记查看详情。'
      : '放大到 28% 显示宝箱，42% 显示星标装备。';
  syncZones();
  updateExploreUI();
  var paEl = $('placeAlpha'), pavEl = $('placeAlphaVal');
  if (paEl) paEl.value = String(Math.round(placeAlpha * 100));
  if (pavEl) pavEl.textContent = Math.round(placeAlpha * 100) + '%';
  var cbs = document.querySelectorAll('#layersBody input[type=checkbox], #zoneOptions input[type=checkbox]');
  for (var i = 0; i < cbs.length; i++) {
    var cb = cbs[i], key = cb.dataset.key;
    cb.checked = !!layers[key];
    if (key === 'eraPre' || key === 'eraHm' || key === 'eraShm') {
      var eraDis = !layers.bosses;
      cb.disabled = eraDis;
      var erow = cb.closest('.ly-row');
      if (erow) erow.classList.toggle('disabled', eraDis);
    }
  }
}
function layerHint(key) {
  var hints = {
    stars: [42, '★ 重要宝藏标签在缩放 ≥ 42% 时显示'],
    chests: [28, '宝箱图标在缩放 ≥ 28% 时显示'],
    stands: [26, '盔甲架图标在缩放 ≥ 26% 时显示']
  };
  var h = hints[key];
  if (h && Math.round(cam.zoom * 100) < h[0]) toast('提示：' + h[1] + '（当前 ' + Math.round(cam.zoom * 100) + '%）');
}

// ------------------------------------------------------------------ camera
var cam = { x: WIDTH / 2, y: HEIGHT / 2, zoom: 0.2 };
var minZoom = 0.1, maxZoom = 10;
var viewW = 800, viewH = 600;
var dpr = Math.min(window.devicePixelRatio || 1, 3);
var dirty = true, frameReq = 0, fly = null;
// Full-map PNG export safeguards: while an export render runs, draw() uses the offscreen
// canvas/camera and EXPORT_KIND selects the combined layer sets.
var EXPORT_ACTIVE = false, EXPORT_KIND = null;
var hits = [], placed = [], placeDrawn = 0;
var pointer = { x: -1, y: -1, cx: -1, cy: -1 };
var SEARCH_SORT_KEY = 'redcloud-search-sort-v1';
var savedSearchSort = '';
try { savedSearchSort = localStorage.getItem(SEARCH_SORT_KEY) || ''; } catch (e) {}
var state = { selected: null, hover: null, clickPos: null,
  search: { q: '', rows: [], view: [], notice: '', sort: savedSearchSort === 'distance' ? 'distance' : 'relevance', active: -1 } };

function clampCam() {
  var hw = viewW / (2 * cam.zoom), hh = viewH / (2 * cam.zoom);
  if (hw * 2 >= WIDTH) cam.x = WIDTH / 2; else cam.x = clamp(cam.x, hw, WIDTH - hw);
  if (hh * 2 >= HEIGHT) cam.y = HEIGHT / 2; else cam.y = clamp(cam.y, hh, HEIGHT - hh);
}
function ensureFrame() {
  if (!frameReq) frameReq = requestAnimationFrame(frame);
}
function frame(ts) {
  frameReq = 0;
  if (fly) {
    var t = clamp((ts - fly.t0) / fly.ms, 0, 1);
    var e = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    cam.zoom = fly.sz + (fly.tz - fly.sz) * e;
    cam.x = fly.sx + (fly.tx - fly.sx) * e;
    cam.y = fly.sy + (fly.ty - fly.sy) * e;
    clampCam(); dirty = true; hideTip();
    if (t < 1) ensureFrame(); else { fly = null; scheduleHash(); }
  }
  if (dirty) draw();
}
function zoomAt(sx, sy, nz) {
  nz = clamp(nz, minZoom, maxZoom);
  var wx = cam.x + (sx - viewW / 2) / cam.zoom;
  var wy = cam.y + (sy - viewH / 2) / cam.zoom;
  cam.zoom = nz;
  cam.x = wx - (sx - viewW / 2) / nz;
  cam.y = wy - (sy - viewH / 2) / nz;
  clampCam(); hideTip(); dirty = true; ensureFrame(); scheduleHash();
}
function zoomCenter(factor) { zoomAt(viewW / 2, viewH / 2, cam.zoom * factor); }
function fitAll() { flyTo(WIDTH / 2, HEIGHT / 2, minZoom, 450); }
function flyTo(wx, wy, tz, ms) {
  ms = ms || 550;
  tz = clamp(tz, minZoom, maxZoom);
  var tx = wx, ty = wy;
  var hw = viewW / (2 * tz), hh = viewH / (2 * tz);
  if (hw * 2 < WIDTH) tx = clamp(tx, hw, WIDTH - hw); else tx = WIDTH / 2;
  if (hh * 2 < HEIGHT) ty = clamp(ty, hh, HEIGHT - hh); else ty = HEIGHT / 2;
  fly = { sx: cam.x, sy: cam.y, sz: cam.zoom, tx: tx, ty: ty, tz: tz, t0: performance.now(), ms: ms };
  ensureFrame();
}
var hashTimer = 0;
function scheduleHash() {
  clearTimeout(hashTimer);
  hashTimer = setTimeout(function () {
    // View state stays out of the URL; only strip legacy #x=&y=&z= fragments.
    if (location.hash) {
      try { history.replaceState(null, '', location.pathname + location.search); } catch (e) {}
    }
  }, 250);
}
function eventPos(e) {
  var r = canvas.getBoundingClientRect();
  return { x: e.clientX - r.left, y: e.clientY - r.top };
}
function worldAt(x, y) {
  return { x: cam.x + (x - viewW / 2) / cam.zoom, y: cam.y + (y - viewH / 2) / cam.zoom };
}

// ------------------------------------------------------------------ drawing helpers
function overlapRect(a, b, pad) {
  pad = pad || 0;
  return !(a.x1 + pad <= b.x0 || b.x1 + pad <= a.x0 || a.y1 + pad <= b.y0 || b.y1 + pad <= a.y0);
}
function roundRectPath(c, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  c.beginPath();
  c.moveTo(x + r, y);
  c.arcTo(x + w, y, x + w, y + h, r);
  c.arcTo(x + w, y + h, x, y + h, r);
  c.arcTo(x, y + h, x, y, r);
  c.arcTo(x, y, x + w, y, r);
  c.closePath();
}
function drawSkullIcon(cx, cy, s, fill, dark, rope) {
  if (rope) {
    ctx.strokeStyle = 'rgba(200,235,185,.9)';
    ctx.lineWidth = Math.max(1.2, s * 0.18);
    ctx.beginPath();
    ctx.moveTo(cx, cy - s * 1.5);
    ctx.lineTo(cx, cy - s * 0.62);
    ctx.stroke();
  }
  ctx.lineWidth = Math.max(1.1, s * 0.16);
  ctx.strokeStyle = dark;
  ctx.fillStyle = fill;
  var jw = s * 0.72, jh = s * 0.46, jy = cy + s * 0.18;
  ctx.beginPath();
  ctx.rect(cx - jw / 2, jy, jw, jh);
  ctx.fill(); ctx.stroke();
  ctx.beginPath();
  ctx.arc(cx, cy - s * 0.08, s * 0.62, 0, Math.PI * 2);
  ctx.fill(); ctx.stroke();
  ctx.fillStyle = dark;
  var er = Math.max(0.9, s * 0.15);
  ctx.beginPath(); ctx.arc(cx - s * 0.24, cy - s * 0.08, er, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.arc(cx + s * 0.24, cy - s * 0.08, er, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = dark; ctx.lineWidth = Math.max(1, s * 0.1);
  ctx.beginPath();
  ctx.moveTo(cx - s * 0.1, jy + jh * 0.25); ctx.lineTo(cx - s * 0.1, jy + jh * 0.8);
  ctx.moveTo(cx + s * 0.1, jy + jh * 0.25); ctx.lineTo(cx + s * 0.1, jy + jh * 0.8);
  ctx.stroke();
}
function drawDiamond(cx, cy, r, fill, stroke, lw) {
  ctx.beginPath();
  ctx.moveTo(cx, cy - r); ctx.lineTo(cx + r, cy); ctx.lineTo(cx, cy + r); ctx.lineTo(cx - r, cy);
  ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw || 1.4; ctx.stroke(); }
}
function drawEmberIcon(cx, cy, s, type) {
  var M = EMBER_META[type] || EMBER_META.pale;
  ctx.save();
  ctx.beginPath(); ctx.arc(cx, cy + s * 0.14, s * 1.55, 0, Math.PI * 2);
  ctx.fillStyle = M.halo; ctx.fill();
  // outer dark silhouette
  ctx.beginPath();
  ctx.moveTo(cx, cy - s * 1.12);
  ctx.bezierCurveTo(cx + s * 0.95, cy - s * 0.2, cx + s * 0.85, cy + s * 0.78, cx, cy + s * 0.86);
  ctx.bezierCurveTo(cx - s * 0.85, cy + s * 0.78, cx - s * 0.95, cy - s * 0.2, cx, cy - s * 1.12);
  ctx.closePath();
  ctx.fillStyle = 'rgba(8,6,2,.84)'; ctx.fill();
  // flame body
  ctx.beginPath();
  ctx.moveTo(cx, cy - s * 0.92);
  ctx.bezierCurveTo(cx + s * 0.74, cy - s * 0.15, cx + s * 0.66, cy + s * 0.62, cx, cy + s * 0.68);
  ctx.bezierCurveTo(cx - s * 0.66, cy + s * 0.62, cx - s * 0.74, cy - s * 0.15, cx, cy - s * 0.92);
  ctx.closePath();
  ctx.fillStyle = M.fill; ctx.fill();
  ctx.strokeStyle = M.stroke; ctx.lineWidth = Math.max(1.2, s * 0.14); ctx.stroke();
  // inner core
  ctx.beginPath();
  ctx.moveTo(cx, cy - s * 0.18);
  ctx.bezierCurveTo(cx + s * 0.34, cy + s * 0.12, cx + s * 0.3, cy + s * 0.52, cx, cy + s * 0.56);
  ctx.bezierCurveTo(cx - s * 0.3, cy + s * 0.52, cx - s * 0.34, cy + s * 0.12, cx, cy - s * 0.18);
  ctx.closePath();
  ctx.fillStyle = M.core; ctx.fill();
  ctx.restore();
}
function drawLockIcon(cx, cy, s, fill, dark) {
  // tiny padlock badge
  ctx.save();
  ctx.fillStyle = dark;
  roundRectPath(ctx, cx - s * 0.72, cy - s * 0.5, s * 1.44, s * 1.18, s * 0.25);
  ctx.fill();
  ctx.fillStyle = fill;
  roundRectPath(ctx, cx - s * 0.5, cy - s * 0.22, s, s * 0.8, s * 0.18);
  ctx.fill();
  ctx.strokeStyle = fill;
  ctx.lineWidth = Math.max(1.2, s * 0.22);
  ctx.beginPath();
  ctx.arc(cx, cy - s * 0.26, s * 0.32, Math.PI, 0);
  ctx.stroke();
  ctx.restore();
}
// Post-Plantera locked biome chests: distinct palette + glow/sparkle effect per biome.
var LOCKED_BIOME = {
  locked_jungle: { fill: '#63c23c', stroke: '#e4ffcd', latch: '#143307', lid: 'rgba(8,40,0,.42)', lock: '#f0ffdc', lockStroke: '#103005', glow: 'rgba(112,236,76,.95)', spark: '#e6ffd2', text: [231, 255, 208], textStroke: [9, 32, 4], note: tr('击败苍翠君王后，用丛林钥匙打开。', 'Defeat the Verdurous Monarch, then use the Jungle Key.') },
  locked_corruption: { fill: '#9b6bff', stroke: '#efe2ff', latch: '#231047', lid: 'rgba(22,6,52,.46)', lock: '#f2e8ff', lockStroke: '#1a0838', glow: 'rgba(170,116,255,.95)', spark: '#f1e4ff', text: [239, 225, 255], textStroke: [22, 8, 48], note: tr('击败苍翠君王后，用腐化钥匙打开。', 'Defeat the Verdurous Monarch, then use the Corruption Key.') },
  locked_crimson: { fill: '#ff5b6e', stroke: '#ffe0e3', latch: '#4c0a12', lid: 'rgba(60,0,8,.44)', lock: '#ffe6e9', lockStroke: '#3c050b', glow: 'rgba(255,92,112,.95)', spark: '#ffe1e5', text: [255, 224, 228], textStroke: [56, 4, 10], note: tr('击败苍翠君王后，用猩红钥匙打开。', 'Defeat the Verdurous Monarch, then use the Crimson Key.') },
  locked_hallowed: { fill: '#ff92da', stroke: '#fff0fb', latch: '#52103d', lid: 'rgba(70,8,50,.4)', lock: '#fff1fb', lockStroke: '#430a32', glow: 'rgba(255,146,218,.95)', spark: '#fff0fa', text: [255, 228, 248], textStroke: [54, 8, 40], note: tr('击败苍翠君王后，用神圣钥匙打开。', 'Defeat the Verdurous Monarch, then use the Hallowed Key.') },
  locked_frozen: { fill: '#7fd8ff', stroke: '#e8fbff', latch: '#0a3a55', lid: 'rgba(0,40,62,.42)', lock: '#f0fdff', lockStroke: '#08344c', glow: 'rgba(114,214,255,.95)', spark: '#e6faff', text: [225, 247, 255], textStroke: [4, 36, 54], note: tr('击败苍翠君王后，用冰冻钥匙打开。', 'Defeat the Verdurous Monarch, then use the Frozen Key.') },
  locked_desert: { fill: '#f0a83a', stroke: '#fff0cf', latch: '#4f2c00', lid: 'rgba(64,34,0,.42)', lock: '#fff3d8', lockStroke: '#422400', glow: 'rgba(255,190,86,.95)', spark: '#fff1d2', text: [255, 240, 210], textStroke: [48, 26, 2], note: tr('击败苍翠君王后，用沙漠钥匙打开。', 'Defeat the Verdurous Monarch, then use the Desert Key.') }
};
function drawSparkle(cx, cy, s, color) {
  if (s < 1.2) return;
  ctx.save();
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.moveTo(cx, cy - s);
  ctx.quadraticCurveTo(cx + s * 0.16, cy - s * 0.16, cx + s, cy);
  ctx.quadraticCurveTo(cx + s * 0.16, cy + s * 0.16, cx, cy + s);
  ctx.quadraticCurveTo(cx - s * 0.16, cy + s * 0.16, cx - s, cy);
  ctx.quadraticCurveTo(cx - s * 0.16, cy - s * 0.16, cx, cy - s);
  ctx.fill();
  ctx.restore();
}
function drawChestIcon(cx, cy, w, ct, starred) {
  var h = w * 0.8;
  var x = cx - w / 2, y = cy - h / 2;
  var bm = ct && LOCKED_BIOME[ct] ? LOCKED_BIOME[ct] : null;
  var fill, stroke, latch, lid;
  if (bm) { fill = bm.fill; stroke = bm.stroke; latch = bm.latch; lid = bm.lid; }
  else if (ct === 'locked_gold') { fill = '#ffd24a'; stroke = '#fff0b0'; latch = '#5a3200'; lid = 'rgba(100,55,0,.35)'; }
  else if (ct === 'locked_shadow') { fill = '#4b2a8e'; stroke = '#e2c8ff'; latch = '#f4e8ff'; lid = 'rgba(10,0,35,.48)'; }
  else if (starred) { fill = '#ffd166'; stroke = '#3a2200'; latch = '#4a2a00'; lid = 'rgba(90,50,0,.35)'; }
  else { fill = 'rgba(196,158,96,.88)'; stroke = 'rgba(16,9,2,.92)'; latch = '#2a1800'; lid = 'rgba(60,35,5,.35)'; }
  // locked biome chests: coloured aura + pulsing-looking double ring + four sparkles
  if (bm) {
    ctx.save();
    ctx.shadowColor = bm.glow;
    ctx.shadowBlur = Math.max(7, w * 0.9);
    roundRectPath(ctx, x - 2.4, y - 2.4, w + 4.8, h + 4.8, w * 0.26);
    ctx.fillStyle = 'rgba(255,255,255,.26)';
    ctx.fill();
    ctx.restore();
    ctx.save();
    ctx.strokeStyle = bm.glow;
    ctx.lineWidth = Math.max(1.2, w * 0.1);
    ctx.globalAlpha = 0.9;
    ctx.beginPath();
    ctx.arc(cx, cy, w * 0.86, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
    drawSparkle(cx - w * 0.74, cy - h * 0.74, w * 0.27, bm.spark);
    drawSparkle(cx + w * 0.76, cy - h * 0.52, w * 0.2, bm.spark);
    drawSparkle(cx + w * 0.62, cy + h * 0.78, w * 0.24, bm.spark);
    drawSparkle(cx - w * 0.68, cy + h * 0.68, w * 0.18, bm.spark);
  }
  // dark halo for separation from terrain
  roundRectPath(ctx, x - 1.6, y - 1.6, w + 3.2, h + 3.2, w * 0.22);
  ctx.fillStyle = 'rgba(0,0,0,.62)';
  ctx.fill();
  roundRectPath(ctx, x, y, w, h, w * 0.16);
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.lineWidth = bm ? Math.max(1.5, w * 0.16) : 1.2;
  ctx.strokeStyle = stroke;
  ctx.stroke();
  // lid band
  ctx.fillStyle = lid;
  ctx.fillRect(x + 1, y + 1, w - 2, h * 0.36);
  // latch
  ctx.fillStyle = latch;
  ctx.fillRect(cx - w * 0.09, y + h * 0.3, w * 0.18, h * 0.3);
  if (bm) {
    ctx.save();
    ctx.shadowColor = bm.glow;
    ctx.shadowBlur = Math.max(4, w * 0.45);
    drawLockIcon(cx + w * 0.34, y - h * 0.16, w * 0.42, bm.lock, bm.lockStroke);
    ctx.restore();
  } else if (ct === 'locked_gold' || ct === 'locked_shadow') {
    drawLockIcon(cx + w * 0.34, y - h * 0.16, w * 0.36, ct === 'locked_gold' ? '#fff3c4' : '#ead9ff', ct === 'locked_gold' ? '#3a2000' : '#150a2c');
  }
}
function drawStandIcon(cx, cy, s) {
  var fill = '#8fe8ff', dark = '#06202c';
  ctx.save();
  ctx.lineWidth = Math.max(1.2, s * 0.16);
  ctx.strokeStyle = dark;
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.arc(cx, cy - s * 0.62, s * 0.26, 0, Math.PI * 2);
  ctx.fill(); ctx.stroke();
  roundRectPath(ctx, cx - s * 0.36, cy - s * 0.3, s * 0.72, s * 0.52, s * 0.14);
  ctx.fill(); ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(cx, cy + s * 0.22); ctx.lineTo(cx, cy + s * 0.82);
  ctx.moveTo(cx - s * 0.34, cy + s * 0.82); ctx.lineTo(cx + s * 0.34, cy + s * 0.82);
  ctx.stroke();
  ctx.restore();
}
function collides(r, pad) {
  for (var i = 0; i < placed.length; i++) {
    if (overlapRect(r, placed[i], pad == null ? 1 : pad)) return true;
  }
  return false;
}
// A label must fit completely inside the visible stage so text never spills past the map edge.
function inView(r) {
  return !(r.x0 < 0 || r.x1 > viewW || r.y0 < 0 || r.y1 > viewH);
}
function overlapArea(a, b) {
  var w = Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0);
  var h = Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0);
  return (w > 0 && h > 0) ? w * h : 0;
}
// like placeLabel, but when every candidate collides it picks the one with the least
// overlap instead of dropping the label (used for treasure labels that must stay visible)
function placeLabelBest(cands, w, h) {
  var best = null, bestScore = Infinity;
  for (var i = 0; i < cands.length; i++) {
    var c = cands[i];
    var r = { x0: c.x, y0: c.y, x1: c.x + w, y1: c.y + h };
    if (!inView(r)) continue;
    var score = c.pen || 0;
    for (var j = 0; j < placed.length; j++) score += overlapArea(r, placed[j]);
    if (score === (c.pen || 0)) return { x: c.x, y: c.y, rect: r };
    if (score < bestScore) { bestScore = score; best = { x: c.x, y: c.y, rect: r }; }
  }
  return best;
}
// returns {x,y,rect} for best candidate position, or null when no slot fits
function placeLabel(cands, w, h) {
  var i, r, c;
  for (i = 0; i < cands.length; i++) {
    c = cands[i];
    r = { x0: c.x, y0: c.y, x1: c.x + w, y1: c.y + h };
    if (!inView(r) || collides(r, 1)) continue;
    return { x: c.x, y: c.y, rect: r };
  }
  return null;
}

// ---- place-name watermark layout (flow view)
// Resolved once in WORLD coordinates: labels get shifted to nearby free slots so none of
// them overlap each other (same result at every zoom), and every label is clamped fully
// inside the map rectangle [0..WIDTH] x [0..HEIGHT].
var PLACE_WORLD_FS = 45; // world tiles per line; screen font px = zoom * this
function placeWorldFs() { return fog.full ? (IS_EN ? 30 : PLACE_WORLD_FS) : (IS_EN ? 21 : 29); }
// Labels must stay on visible terrain, even when just one room has been revealed.
function insideFogWindow(cx, cy, w, h) {
  if (fog.full) return true;
  for (var i = -1; i <= 1; i++) {
    if (!fog.visible(cx + i * w/2, cy - h/2) || !fog.visible(cx + i * w/2, cy + h/2)) return false;
  }
  return true;
}
var placeLayout = null;
function buildPlaceLayout() {
  var pls = (PL && PL.places) ? PL.places : [];
  var FS = placeWorldFs(), PADX = 6, PADY = 3;
  var items = [];
  ctx.save();
  ctx.font = '900 ' + FS + 'px ' + FONT;
  for (var i = 0; i < pls.length; i++) {
    var pl = pls[i];
    var offsetY = !fog.full && pl.x === 4919 && pl.y === 1073 ? -48 : 0;
    items.push({
      i: i, pl: pl, ox: pl.x, oy: pl.y + offsetY, x: pl.x, y: pl.y,
      w: Math.ceil(ctx.measureText(annotated(pl,pl.zh)).width), h: Math.ceil(FS * 1.04), hidden: false
    });
  }
  ctx.restore();
  // Prefer keeping isolated labels exactly on their spot; crowded labels move around them.
  for (var a = 0; a < items.length; a++) {
    var gap = Infinity;
    for (var b = 0; b < items.length; b++) {
      if (a === b) continue;
      var g = Math.max(
        Math.abs(items[a].ox - items[b].ox) - (items[a].w + items[b].w) / 2,
        Math.abs(items[a].oy - items[b].oy) - (items[a].h + items[b].h) / 2
      );
      if (g < gap) gap = g;
    }
    items[a].gap = gap;
  }
  var order = items.slice().sort(function (p, q) { return (q.gap - p.gap) || (p.i - q.i); });
  var placedRects = [];
  for (var oi = 0; oi < order.length; oi++) {
    var it = order[oi];
    var limX = Math.min(WIDTH, it.w) / 2, limY = Math.min(HEIGHT, it.h) / 2;
    var stepY = it.h * 1.06, stepX = it.w * 0.28;
    var cands = [[0, 0]];
    for (var k = 1; k <= 4; k++) {
      cands.push([0, -stepY * k], [0, stepY * k]);
      if (k <= 2) cands.push([-stepX, -stepY * k], [stepX, -stepY * k], [-stepX, stepY * k], [stepX, stepY * k]);
      cands.push([-stepX, 0], [stepX, 0]);
    }
    var bestX = it.ox, bestY = it.oy, bestOv = Infinity;
    for (var ci = 0; ci < cands.length; ci++) {
      var cx = clamp(it.ox + cands[ci][0], limX, WIDTH - limX);
      var cy = clamp(it.oy + cands[ci][1], limY, HEIGHT - limY);
      if (!insideFogWindow(cx, cy, it.w, it.h)) continue;
      var r = { x0: cx - it.w / 2, y0: cy - it.h / 2, x1: cx + it.w / 2, y1: cy + it.h / 2 };
      var ov = 0;
      for (var pi = 0; pi < placedRects.length; pi++) {
        var pr = placedRects[pi];
        var ow = Math.min(r.x1, pr.x1) - Math.max(r.x0, pr.x0);
        var oh = Math.min(r.y1, pr.y1) - Math.max(r.y0, pr.y0);
        if (ow > 0 && oh > 0) ov += ow * oh;
      }
      if (ov < bestOv) { bestOv = ov; bestX = cx; bestY = cy; if (ov === 0) break; }
    }
    it.x = bestX; it.y = bestY; it.ov = bestOv;
    it.shifted = (bestX !== it.ox || bestY !== it.oy);
    if (bestOv > (it.w + PADX * 2) * (it.h + PADY * 2) * 0.30) { it.hidden = true; continue; }
    placedRects.push({ x0: bestX - it.w / 2 - PADX, y0: bestY - it.h / 2 - PADY, x1: bestX + it.w / 2 + PADX, y1: bestY + it.h / 2 + PADY });
  }
  placeLayout = { items: order, byIndex: items.slice().sort(function (p, q) { return p.i - q.i; }) };
  return placeLayout;
}

// ------------------------------------------------------------------ draw
var basemap = new Image();
basemap.onload = function () { dirty = true; ensureFrame(); };
basemap.src = W.basemap;

function drawRouteOverlay(z, ox, oy, cw, ch) {
  var tele = RT.tele || [], pairs = RT.pairs || [], meta = RT.wireMeta || {};
  // 1) straight connectors in wire colour (dark outline first so they stay readable over terrain)
  var lw = clamp(1.2 + z * 1.8, 1.6, 3.4);
  for (var i = 0; i < pairs.length; i++) {
    var p = pairs[i];
    var a = tele[p.a], b = tele[p.b];
    if (!a || !b) continue;
    var ax = a[0] * z + ox, ay = a[1] * z + oy;
    var bx = b[0] * z + ox, by = b[1] * z + oy;
    if (Math.max(ax, bx) < -40 || Math.min(ax, bx) > cw + 40 || Math.max(ay, by) < -40 || Math.min(ay, by) > ch + 40) continue;
    var col = (meta[p.w] && meta[p.w].color) || [255, 255, 255];
    ctx.save();
    ctx.lineCap = 'round';
    ctx.globalAlpha = 0.92;
    ctx.strokeStyle = 'rgba(0,0,0,.62)';
    ctx.lineWidth = lw + 2.6;
    ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
    ctx.strokeStyle = rgb(col);
    ctx.lineWidth = lw;
    ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
    ctx.restore();
  }
  // 2) circles around every paired teleporter
  var rad = clamp(7 + z * 5, 8, 16);
  for (var t = 0; t < tele.length; t++) {
    var tt = tele[t];
    var tx = tt[0] * z + ox, ty = tt[1] * z + oy;
    if (tx < -30 || tx > cw + 30 || ty < -30 || ty > ch + 30) continue;
    var cols = [];
    for (var k = 0; k < pairs.length; k++) {
      var pp = pairs[k];
      if (pp.a !== t && pp.b !== t) continue;
      var c = (meta[pp.w] && meta[pp.w].color) || [255, 255, 255];
      if (cols.indexOf(c) < 0) cols.push(c);
    }
    if (!cols.length) continue;
    ctx.save();
    ctx.beginPath(); ctx.arc(tx, ty, rad, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(8,11,17,.5)';
    ctx.fill();
    ctx.lineWidth = 4.8;
    ctx.strokeStyle = 'rgba(0,0,0,.78)';
    ctx.stroke();
    if (cols.length === 1) {
      ctx.lineWidth = 2.3;
      ctx.strokeStyle = rgb(cols[0]);
      ctx.stroke();
    } else {
      for (var ci = 0; ci < cols.length; ci++) {
        ctx.beginPath();
        ctx.arc(tx, ty, rad, Math.PI * ci + 0.3, Math.PI * (ci + 1) - 0.3);
        ctx.lineWidth = 2.5;
        ctx.strokeStyle = rgb(cols[ci]);
        ctx.stroke();
      }
    }
    ctx.restore();
  }
}

function draw() {
  dirty = false;
  var z = cam.zoom, cw = viewW, ch = viewH, pct = Math.round(z * 100);
  var expKind = EXPORT_KIND;
  var comboMode = expKind === 'combo';
  var matMode = isMatView();
  var teleMode = isTeleView() || expKind === 'flowtele';
  var flowMode = isFlowView();
  var treasureMode = isTreasureView() || comboMode;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cw, ch);
  if(EXPORT_ACTIVE){ctx.fillStyle='#080d16';ctx.fillRect(0,0,cw,ch);}
  var ox = cw / 2 - cam.x * z, oy = ch / 2 - cam.y * z;
  hits = []; placed = []; placeDrawn = 0;
  ctx.lineJoin = 'round';
  ctx.save();
  if (!fog.full) {
    ctx.fillStyle = '#030507';
    ctx.fillRect(0, 0, cw, ch);
    fog.clip(ctx, ox, oy, z);
  }

  if (basemap.complete && basemap.naturalWidth) {
    ctx.imageSmoothingEnabled = z < 1;
    ctx.drawImage(basemap, ox, oy, WIDTH * z, HEIGHT * z);
    if(!EXPORT_ACTIVE&&oy>1){ctx.strokeStyle='#536782';ctx.lineWidth=1;ctx.strokeRect(ox-.5,oy-.5,WIDTH*z+1,HEIGHT*z+1);}
  }
  if (teleMode) drawRouteOverlay(z, ox, oy, cw, ch);

  if(!EXPORT_ACTIVE){
    $('zoneFoot').classList.toggle('space',oy>91&&ch-(oy+HEIGHT*z)>93);
    stageEl.classList.toggle('overview',oy>125);
  }
  if(flowMode&&!EXPORT_ACTIVE){
    var sRect=stageEl.getBoundingClientRect();
    [$('areaDock'),$('exploreDock')].forEach(function(ui){
      if(!ui||ui.classList.contains('hidden'))return;
      var ur=ui.getBoundingClientRect();
      placed.push({x0:ur.left-sRect.left-4,x1:ur.right-sRect.left+4,y0:ur.top-sRect.top-2,y1:ur.bottom-sRect.top+3});
    });
    if(window.innerWidth<=820)placed.push({x0:cw-126,y0:ch-50,x1:cw,y1:ch});
  }
  if(flowMode&&layers.regions)drawZones(z,ox,oy,cw,ch);
  ctx.restore();

  // ---- place names (flow view: watermark text at a fixed world-space size; world-space
  // positions are pre-resolved in buildPlaceLayout so labels never overlap each other and
  // never spill past the map edge)
  if (flowMode && layers.places && PL && PL.places && PL.places.length) {
    var fsP = Math.min(IS_EN ? 31 : 44, z * placeWorldFs());
    if (fsP >= 0.4) {
      var plLayout = placeLayout || buildPlaceLayout();
      ctx.save();
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.font = '900 ' + fsP + 'px ' + FONT;
      ctx.lineWidth = Math.max(0.6, fsP * 0.05);
      ctx.strokeStyle = 'rgba(0,0,0,' + Math.min(0.6, placeAlpha * 0.45).toFixed(3) + ')';
      ctx.fillStyle = 'rgba(255,238,205,' + placeAlpha.toFixed(3) + ')';
      for (var pli = 0; pli < plLayout.items.length; pli++) {
        var pitem = plLayout.items[pli];
        if (pitem.hidden) continue;
        var plx = pitem.x * z + ox, ply = pitem.y * z + oy;
        var halfW = pitem.w * z / 2, halfH = pitem.h * z / 2;
        if (plx + halfW < 0 || plx - halfW > cw || ply + halfH < 0 || ply - halfH > ch) continue;
        var placeTitle = annotated(pitem.pl, pitem.pl.zh);
        ctx.strokeText(placeTitle, plx, ply);
        ctx.fillText(placeTitle, plx, ply);
        placeDrawn++;
      }
      ctx.restore();
    }
  }

  ctx.save();
  if (!fog.full) fog.clip(ctx, ox, oy, z);

  // Keep NPC markers in the original event layer.
  var bossLabels=flowMode?drawEncounterPins(z,ox,oy,cw,ch,pct):[];

  // ---- chests (chest-shaped icons)
  if ((treasureMode || matMode) && layers.chests && pct >= 28) {
    var cs = clamp(2.6 + z * 4.6, 5, 11.5);
    for (var ci = 0; ci < chests.length; ci++) {
      var c = chests[ci];
      if (matMode && !hasMaterialContent(c)) continue;
      var csx = c.x * z + ox, csy = c.y * z + oy;
      if (csx < -16 || csx > cw + 16 || csy < -16 || csy > ch + 16) continue;
      var cst = matMode ? hasMaterialContent(c) : !!(c.sl && c.sl.length);
      var cw2 = cs * (c.ct ? 1.24 : (cst ? 1.12 : 0.9));
      if (layers.chestHi) {
        var hh2 = cw2 * 0.8;
        ctx.save();
        roundRectPath(ctx, csx - cw2 / 2 - 4, csy - hh2 / 2 - 4, cw2 + 8, hh2 + 8, 5);
        ctx.fillStyle = 'rgba(255,232,140,.22)'; ctx.fill();
        ctx.strokeStyle = 'rgba(255,246,196,.92)'; ctx.lineWidth = Math.max(1.2, cw2 * 0.12); ctx.stroke();
        ctx.restore();
      }
      drawChestIcon(csx, csy, cw2, c.ct, cst);
      hits.push({ kind: 'chest', ref: c, type: 'circle', cx: csx, cy: csy, r: Math.max(9, cw2 * 0.72) });
    }
  }

  // ---- armor stands
  if (treasureMode && layers.stands && pct >= 26) {
    var sts = clamp(3.6 + z * 4.2, 5.5, 12.5);
    for (var si2 = 0; si2 < stands.length; si2++) {
      var st = stands[si2];
      var stx = st.x * z + ox, sty = st.y * z + oy;
      if (stx < -18 || stx > cw + 18 || sty < -22 || sty > ch + 22) continue;
      drawStandIcon(stx, sty, sts);
      hits.push({ kind: 'stand', ref: st, type: 'circle', cx: stx, cy: sty, r: Math.max(10, sts * 0.95) });
    }
  }

  // ---- secrets
  var emberLabels = [];
  var sSk = clamp(6 + z * 4, 7, 13);
  for (var mi = 0; mi < (treasureMode ? secretMarkers.length : 0); mi++) {
    var m = secretMarkers[mi];
    if (m.kind === 'soul') {
      if (!layers.soul) continue;
      var ssx = m.s.x * z + ox, ssy = m.s.y * z + oy;
      if (ssx < -24 || ssx > cw + 24 || ssy < -24 || ssy > ch + 24) continue;
      drawSkullIcon(ssx, ssy, sSk, '#57e85b', '#07360d', false);
      hits.push({ kind: 'secret', ref: m, type: 'circle', cx: ssx, cy: ssy, r: Math.max(11, sSk * 1.5) });
    } else if (m.kind === 'hang') {
      if (!layers.hanging) continue;
      var hsx = m.s.x * z + ox, hsy = m.s.y * z + oy;
      if (hsx < -24 || hsx > cw + 24 || hsy < -28 || hsy > ch + 28) continue;
      drawSkullIcon(hsx, hsy + sSk * 0.25, sSk, '#8ef58a', '#0b3a12', true);
      hits.push({ kind: 'secret', ref: m, type: 'circle', cx: hsx, cy: hsy, r: Math.max(12, sSk * 1.6) });
    } else if (m.kind === 'ember') {
      if (m.type === 'pale' ? !layers.emberPale : m.type === 'radiant' ? !layers.emberRadiant : !layers.emberAstral) continue;
      var esx = m.x * z + ox, esy = m.y * z + oy;
      if (esx < -26 || esx > cw + 26 || esy < -32 || esy > ch + 30) continue;
      var eso = clamp(7 + z * 4.5, 8.5, 15);
      drawEmberIcon(esx, esy, eso, m.type);
      hits.push({ kind: 'ember', ref: m, type: 'circle', cx: esx, cy: esy, r: Math.max(12, eso * 1.5) });
      placed.push({ x0: esx - eso - 3, y0: esy - eso - 6, x1: esx + eso + 3, y1: esy + eso + 4 });
      if (pct >= 40) emberLabels.push({ m: m, sx: esx, sy: esy, s: eso });
    }
  }

  ctx.restore();

  // ================= labels (collision-avoiding, priority order) =================

  // ---- armor stand labels
  if (treasureMode && layers.stands && pct >= 36) {
    var fsT = clamp(6 + 8 * z, 10.5, 14.5);
    ctx.font = '700 ' + fsT + 'px ' + FONT;
    ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    for (var sti = 0; sti < stands.length; sti++) {
      var st2 = stands[sti];
      var sx2 = st2.x * z + ox, sy2 = st2.y * z + oy;
      if (sx2 < -280 || sx2 > cw + 20 || sy2 < -60 || sy2 > ch + 30) continue;
      var txtT = st2.l;
      var twT = ctx.measureText(txtT).width, thT = fsT + 3;
      var candT = [
        { x: sx2 + 9, y: sy2 - thT - 3 },
        { x: sx2 + 9, y: sy2 + 4 },
        { x: sx2 - twT - 9, y: sy2 - thT - 3 },
        { x: sx2 - twT - 9, y: sy2 + 4 }
      ];
      var plT = placeLabel(candT, twT, thT);
      if (!plT) continue;
      roundRectPath(ctx, plT.x - 3, plT.y - 1, twT + 6, thT + 2, 4);
      ctx.fillStyle = 'rgba(4,20,30,.78)'; ctx.fill();
      ctx.strokeStyle = 'rgba(140,230,255,.45)'; ctx.lineWidth = 1; ctx.stroke();
      ctx.lineWidth = 2.8; ctx.strokeStyle = '#03202c';
      ctx.strokeText(txtT, plT.x, plT.y + 1);
      ctx.fillStyle = '#d9f5ff';
      ctx.fillText(txtT, plT.x, plT.y + 1);
      placed.push({ x0: plT.x - 4, y0: plT.y - 2, x1: plT.x + twT + 4, y1: plT.y + thT + 2 });
      hits.push({ kind: 'stand', ref: st2, type: 'rect', x0: plT.x - 4, y0: plT.y - 2, x1: plT.x + twT + 4, y1: plT.y + thT + 2 });
    }
  }

  // ---- skull weapon / accessory labels (automatic, placed before chest labels so they always show)
  if (treasureMode && pct >= 36 && (layers.soul || layers.hanging)) {
    var fsL0 = clamp(6 + 7 * z, 10, 13);
    ctx.font = '700 ' + fsL0 + 'px ' + FONT;
    ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    for (var gi = 0; gi < secretMarkers.length; gi++) {
      var gmk = secretMarkers[gi];
      if (gmk.kind === 'soul') { if (!layers.soul) continue; }
      else if (gmk.kind === 'hang') { if (!layers.hanging) continue; }
      else continue;
      var grw = skullGearRewards(gmk);
      if (!grw.length) continue;
      var gparts = [];
      for (var gk = 0; gk < grw.length; gk++) gparts.push(grw[gk].zh + (grw[gk].n > 1 ? '×' + grw[gk].n : ''));
      var gtxt = gparts.join('、');
      var gsx = gmk.s.x * z + ox, gsy = gmk.s.y * z + oy;
      if (gsx < -300 || gsx > cw + 40 || gsy < -60 || gsy > ch + 40) continue;
      var gtw = ctx.measureText(gtxt).width, gth = fsL0 + 3;
      var gcand = [
        { x: gsx + 14, y: gsy - gth / 2, pen: 0 },
        { x: gsx - gtw - 14, y: gsy - gth / 2, pen: 8 },
        { x: gsx - gtw / 2, y: gsy + 15, pen: 14 },
        { x: gsx - gtw / 2, y: gsy - gth - 15, pen: 20 },
        { x: gsx + 14, y: gsy - gth - 11, pen: 28 },
        { x: gsx + 14, y: gsy + 11, pen: 32 },
        { x: gsx - gtw - 14, y: gsy - gth - 11, pen: 36 },
        { x: gsx - gtw - 14, y: gsy + 11, pen: 40 }
      ];
      var gpos = placeLabelBest(gcand, gtw, gth);
      if (!gpos) continue;
      roundRectPath(ctx, gpos.x - 3, gpos.y - 1, gtw + 6, gth + 2, 4);
      ctx.fillStyle = 'rgba(4,26,9,.82)'; ctx.fill();
      ctx.strokeStyle = 'rgba(110,240,130,.55)'; ctx.lineWidth = 1; ctx.stroke();
      ctx.lineWidth = 2.6; ctx.strokeStyle = '#03220a';
      ctx.strokeText(gtxt, gpos.x, gpos.y + 1);
      ctx.fillStyle = '#eaffec';
      ctx.fillText(gtxt, gpos.x, gpos.y + 1);
      placed.push({ x0: gpos.x - 5, y0: gpos.y - 3, x1: gpos.x + gtw + 5, y1: gpos.y + gth + 3 });
      hits.push({ kind: 'secret', ref: gmk, type: 'rect', x0: gpos.x - 4, y0: gpos.y - 2, x1: gpos.x + gtw + 4, y1: gpos.y + gth + 2 });
    }
  }

  // ---- chest treasure / bar labels
  var showStars = treasureMode && layers.stars && pct >= 42;
  var showBars = (treasureMode || matMode) && layers.chests && pct >= 55;
  if (matMode ? showBars : (treasureMode && (showStars || showBars))) {
    var fsS = clamp(7 + 9 * z, 11, 16);
    var lineH = Math.round(fsS * 1.32);
    ctx.font = '700 ' + fsS + 'px ' + FONT;
    ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    var vis = [];
    for (var si = 0; si < chests.length; si++) {
      var cs2 = chests[si];
      var hasStars = showStars && chestStarLabels(cs2).length > 0;
      var hasGem = !matMode && showBars && !!(cs2.bg && cs2.bg.length);
      var hasMat = (matMode || comboMode) && showBars && hasMaterialContent(cs2);
      if (!hasStars && !hasGem && !hasMat) continue;
      var lsx = cs2.x * z + ox, lsy = cs2.y * z + oy;
      // Never collect labels for chests that are off-screen or hugging the screen edge: their labels
      // would otherwise pile up along the left/top edge of the viewport.
      if (!EXPORT_ACTIVE && (lsx < 24 || lsx > cw - 24 || lsy < 24 || lsy > ch - 24)) continue;
      var prM;
      if (matMode) {
        var bc = 0;
        if (cs2.bars) for (var bi2 = 0; bi2 < cs2.bars.length; bi2++) bc += cs2.bars[bi2][1];
        prM = 500 + (cs2.ct ? 100 : 0) + bc + (soulList(cs2).length ? 40 : 0);
      } else {
        prM = (cs2.ct ? 500 : 0) + ((cs2.ss && cs2.ss[0]) || 0) + (hasStars ? 100 : 0) + (hasGem ? 20 : 0);
        if (comboMode) {
          var bcm = 0;
          if (cs2.bars) for (var bmi = 0; bmi < cs2.bars.length; bmi++) bcm += cs2.bars[bmi][1];
          prM += Math.min(200, bcm) + (soulList(cs2).length ? 40 : 0);
        }
      }
      vis.push({ c: cs2, sx: lsx, sy: lsy, hasStars: hasStars, hasGem: hasGem, hasMat: hasMat, pr: prM });
    }
    vis.sort(function (a2, b2) { return b2.pr - a2.pr; });
    for (var vi = 0; vi < vis.length; vi++) {
      var v = vis[vi], cl = v.c;
      var lines = [];
      // treasure lines (★ equipment labels + big gems); hidden in the materials-only view
      if (!matMode && v.hasStars) {
        var starL = chestStarLabels(cl);
        for (var l0 = 0; l0 < starL.length; l0++) lines.push({ txt: '★ ' + starL[l0], star: true });
      }
      if (!matMode && v.hasGem && cl.bg && cl.bg.length) {
        var gparts = [];
        for (var g0 = 0; g0 < cl.bg.length; g0++) {
          gparts.push(itemInfo(cl.bg[g0][0]).zh + '×' + cl.bg[g0][1]);
        }
        lines.push({ txt: gparts.join(' '), bar: true });
      }
      // material lines (bars / ordinary gems / shards + souls); also merged in the combo export
      if (matMode || comboMode) {
        if (cl.bars && cl.bars.length) {
          var bparts = [];
          for (var b0 = 0; b0 < cl.bars.length; b0++) {
            bparts.push(itemInfo(cl.bars[b0][0]).zh + '×' + cl.bars[b0][1]);
          }
          lines.push({ txt: bparts.join(' '), bar: true });
        }
        var soulsL = soulList(cl);
        if (soulsL.length) {
          var sparts = [];
          for (var s3 = 0; s3 < soulsL.length; s3++) sparts.push(itemInfo(soulsL[s3][0]).zh);
          lines.push({ txt: sparts.join(' '), bar: true });
        }
      }
      var nL = lines.length, blockH = nL * lineH;
      var maxW = 0;
      for (var li = 0; li < nL; li++) maxW = Math.max(maxW, ctx.measureText(lines[li].txt).width);
      var special = cl.ct || '';
      // Candidate slots stay adjacent to the marker: the text block is first vertically centred on the
      // chest, then slides up/down in single-line steps (at most 3 lines) on the right or left side;
      // above/below centred slots are tried after those. A distance penalty keeps labels from drifting.
      var cands = [];
      var stepY = Math.max(10, Math.round(lineH * 1.05));
      var yMid = v.sy - blockH / 2;
      var offs = [0, -1, 1, -2, 2, -3, 3];
      for (var oi = 0; oi < offs.length; oi++) {
        var oy = yMid + offs[oi] * stepY;
        var pen = Math.abs(offs[oi]) * 34;
        cands.push({ x: v.sx + 10, y: oy, pen: pen });
        cands.push({ x: v.sx - maxW - 10, y: oy, pen: pen });
      }
      for (var oj = 0; oj < 3; oj++) {
        cands.push({ x: v.sx - maxW / 2, y: v.sy - blockH - 8 - oj * stepY, pen: 70 + oj * 34 });
        cands.push({ x: v.sx - maxW / 2, y: v.sy + 8 + oj * stepY, pen: 70 + oj * 34 });
      }
      var pos = placeLabelBest(cands, maxW, blockH);
      if (!pos) continue;
      var bxx = pos.x, byy = pos.y;
      var fillCol = cl.lc || [255, 255, 255], strokeCol = cl.sc || [0, 0, 0];
      // locked chests get special text (theme colour + glow, no box around the text)
      var glowCol = null, glowBlur = 0;
      if (special === 'locked_gold') { fillCol = [255, 226, 140]; strokeCol = [40, 18, 0]; glowCol = 'rgba(255,196,70,.95)'; glowBlur = 7; }
      else if (special === 'locked_shadow') { fillCol = [234, 214, 255]; strokeCol = [16, 6, 36]; glowCol = 'rgba(172,120,255,.95)'; glowBlur = 8; }
      else if (special && LOCKED_BIOME[special]) { var bmL = LOCKED_BIOME[special]; fillCol = bmL.text; strokeCol = bmL.textStroke; glowCol = bmL.glow; glowBlur = 9; }
      ctx.save();
      if (glowCol) { ctx.shadowColor = glowCol; ctx.shadowBlur = glowBlur; }
      ctx.lineWidth = 3; ctx.strokeStyle = rgb(strokeCol);
      for (var lk = 0; lk < nL; lk++) {
        var ltxt = lines[lk].txt, lty = byy + lk * lineH;
        ctx.strokeText(ltxt, bxx, lty);
        ctx.fillStyle = rgb(fillCol);
        ctx.fillText(ltxt, bxx, lty);
      }
      ctx.restore();
      var rectL = { x0: bxx - 2, y0: byy - 1, x1: bxx + maxW + 2, y1: byy + blockH + 1 };
      placed.push(rectL);
      hits.push({ kind: 'chest', ref: cl, type: 'rect', x0: rectL.x0, y0: rectL.y0, x1: rectL.x1, y1: rectL.y1 });
    }
  }

  // ---- skull loot labels
  if (treasureMode && pct >= 36 && (layers.soul || layers.hanging)) {
    var fsL = clamp(6 + 7 * z, 10, 13);
    ctx.font = '700 ' + fsL + 'px ' + FONT;
    ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    for (var mi2 = 0; mi2 < secretMarkers.length; mi2++) {
      var mk = secretMarkers[mi2];
      if (mk.kind === 'soul') { if (!layers.soul) continue; }
      else if (mk.kind === 'hang') { if (!layers.hanging) continue; }
      else continue;
      if (skullGearRewards(mk).length) continue; // already auto-labelled above
      var rw = mk.s.r || [];
      if (!rw.length) continue;
      var parts2 = [];
      for (var r0 = 0; r0 < rw.length; r0++) parts2.push(rw[r0].zh + (rw[r0].n > 1 ? '×' + rw[r0].n : ''));
      var txtL = parts2.join('、');
      var scx = mk.s.x * z + ox, scy = mk.s.y * z + oy;
      if (scx < -300 || scx > cw + 40 || scy < -60 || scy > ch + 40) continue;
      var twL = ctx.measureText(txtL).width, thL = fsL + 3;
      var candL = [
        { x: scx + 14, y: scy - thL / 2 },
        { x: scx - twL / 2, y: scy + 15 },
        { x: scx - twL / 2, y: scy - thL - 15 },
        { x: scx - 14 - twL, y: scy - thL / 2 }
      ];
      var plL = placeLabel(candL, twL, thL);
      if (!plL) continue;
      roundRectPath(ctx, plL.x - 3, plL.y - 1, twL + 6, thL + 2, 4);
      ctx.fillStyle = 'rgba(4,26,9,.78)'; ctx.fill();
      ctx.strokeStyle = 'rgba(110,240,130,.4)'; ctx.lineWidth = 1; ctx.stroke();
      ctx.lineWidth = 2.6; ctx.strokeStyle = '#03220a';
      ctx.strokeText(txtL, plL.x, plL.y + 1);
      ctx.fillStyle = '#eaffec';
      ctx.fillText(txtL, plL.x, plL.y + 1);
      placed.push({ x0: plL.x - 4, y0: plL.y - 2, x1: plL.x + twL + 4, y1: plL.y + thL + 2 });
      hits.push({ kind: 'secret', ref: mk, type: 'rect', x0: plL.x - 4, y0: plL.y - 2, x1: plL.x + twL + 4, y1: plL.y + thL + 2 });
    }
  }

  // ---- ember name labels
  if (emberLabels.length) {
    var fsE = clamp(7 + 6 * z, 10, 13);
    ctx.font = '700 ' + fsE + 'px ' + FONT;
    ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    for (var ei2 = 0; ei2 < emberLabels.length; ei2++) {
      var ELb = emberLabels[ei2];
      var M2 = EMBER_META[ELb.m.type];
      var txtE = M2.zh;
      var twE = ctx.measureText(txtE).width, thE = fsE + 3;
      var candE = [
        { x: ELb.sx + ELb.s + 4, y: ELb.sy - thE / 2 },
        { x: ELb.sx - ELb.s - 4 - twE, y: ELb.sy - thE / 2 },
        { x: ELb.sx - twE / 2, y: ELb.sy + ELb.s + 2 },
        { x: ELb.sx - twE / 2, y: ELb.sy - ELb.s - thE - 4 }
      ];
      var plE = placeLabel(candE, twE, thE);
      if (!plE) continue;
      // ember names are plain glowing-edge text without any box/frame
      ctx.lineWidth = 2.8; ctx.strokeStyle = '#0b0714';
      ctx.strokeText(txtE, plE.x, plE.y + 1);
      ctx.fillStyle = M2.fill;
      ctx.fillText(txtE, plE.x, plE.y + 1);
      placed.push({ x0: plE.x - 2, y0: plE.y - 1, x1: plE.x + twE + 2, y1: plE.y + thE + 1 });
      hits.push({ kind: 'ember', ref: ELb.m, type: 'rect', x0: plE.x - 2, y0: plE.y - 1, x1: plE.x + twE + 2, y1: plE.y + thE + 1 });
    }
  }

  if(flowMode){
    drawEncounterLabels(bossLabels,z,pct);
  }

  // ---- selection highlight + click coordinate pin
  if (state.selected) drawSelection(state.selected);
  if (state.clickPos) drawClickPos();

  if (EXPORT_ACTIVE) return;
  $('zoomPct').textContent = Math.round(cam.zoom * 100) + '%';
  drawMinimap();
}

function drawClickPos() {
  var z = cam.zoom, ox = viewW / 2 - cam.x * z, oy = viewH / 2 - cam.y * z;
  var px = state.clickPos.x * z + ox, py = state.clickPos.y * z + oy;
  ctx.save();
  ctx.strokeStyle = '#ffffff';
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(px - 9, py); ctx.lineTo(px - 3, py);
  ctx.moveTo(px + 3, py); ctx.lineTo(px + 9, py);
  ctx.moveTo(px, py - 9); ctx.lineTo(px, py - 3);
  ctx.moveTo(px, py + 3); ctx.lineTo(px, py + 9);
  ctx.stroke();
  ctx.beginPath(); ctx.arc(px, py, 3, 0, Math.PI * 2); ctx.stroke();
  var txt = '(' + state.clickPos.x + ', ' + state.clickPos.y + ')';
  ctx.font = '700 11.5px ' + FONT;
  ctx.textAlign = 'left'; ctx.textBaseline = 'top';
  var tw = ctx.measureText(txt).width;
  var bx = px + 12, by = py + 10;
  if (bx + tw + 12 > viewW) bx = px - tw - 16;
  if (by + 22 > viewH) by = py - 26;
  roundRectPath(ctx, bx, by, tw + 12, 20, 5);
  ctx.fillStyle = 'rgba(8,11,17,.92)'; ctx.fill();
  ctx.strokeStyle = 'rgba(255,255,255,.4)'; ctx.lineWidth = 1; ctx.stroke();
  ctx.fillStyle = '#f4f8ff';
  ctx.fillText(txt, bx + 6, by + 3);
  ctx.restore();
}

function drawSelection(sel) {
  var z = cam.zoom, ox = viewW / 2 - cam.x * z, oy = viewH / 2 - cam.y * z;
  ctx.save();
  ctx.lineWidth = 2.2;
  ctx.strokeStyle = '#ffffff';
  ctx.shadowColor = 'rgba(255,207,102,.9)';
  ctx.shadowBlur = 8;
  if (sel.kind === 'chest') {
    var c = sel.ref;
    var sx = c.x * z + ox, sy = c.y * z + oy;
    var rr = Math.max(15, 7 + 4 * z);
    ctx.beginPath(); ctx.arc(sx, sy, rr, 0, Math.PI * 2); ctx.stroke();
  } else if (sel.kind === 'stand') {
    var s = sel.ref;
    ctx.beginPath(); ctx.arc(s.x * z + ox, s.y * z + oy, Math.max(16, 7 + 4 * z), 0, Math.PI * 2); ctx.stroke();
  } else if (sel.kind === 'boss') {
    var b = sel.ref;
    var bx = b.x * z + ox, by = b.y * z + oy, sr = Math.max(b.r * z,7) + 4;
    ctx.beginPath();
    if (b.sh === 'square') ctx.rect(bx - sr, by - sr, sr * 2, sr * 2);
    else if (b.sh === 'triangle') { ctx.moveTo(bx, by - sr); ctx.lineTo(bx - sr * 0.87, by + sr * 0.5); ctx.lineTo(bx + sr * 0.87, by + sr * 0.5); ctx.closePath(); }
    else ctx.arc(bx, by, Math.max(sr, 6), 0, Math.PI * 2);
    ctx.stroke();
  } else if (sel.kind === 'dropnote') {
    var dn = sel.ref;
    if (dn.x != null && dn.y != null) { ctx.beginPath(); ctx.arc(dn.x * z + ox, dn.y * z + oy, 16, 0, Math.PI * 2); ctx.stroke(); }
  } else if (sel.kind === 'secret' || sel.kind === 'ember') {
    var m = sel.ref;
    ctx.beginPath(); ctx.arc(m.x * z + ox, m.y * z + oy, 19, 0, Math.PI * 2); ctx.stroke();
  } else if (sel.kind === 'region') {
    if(zoneVisible(sel.ref)){zonePath(sel.ref,z,ox,oy);ctx.stroke();}
  }
  ctx.restore();
}

// ------------------------------------------------------------------ hit testing & tooltip
function secretTitle(m) {
  if (m.kind === 'soul') return '绿色骷髅头' + (m.s.rewardSkull ? '（灵魂奖励骷髅）' : '');
  if (m.kind === 'hang') return '绿色悬挂骷髅';
  if (m.kind === 'ember') return IS_EN ? EMBER_META[m.type].en : EMBER_META[m.type].zh + '（' + EMBER_META[m.type].en + '）';
  return '';
}
function rewardText(rw) {
  var out = [];
  for (var i = 0; i < rw.length; i++) out.push(rw[i].zh + (rw[i].n > 1 ? ' ×' + rw[i].n : ''));
  return out.join('、');
}
function secretSub(m) {
  if (m.kind === 'ember') return '(' + Math.round(m.x) + ', ' + Math.round(m.y) + ') · 2×2 世界拾取';
  var s = m.s;
  var rw = rewardText(s.r || []);
  return '(' + s.x + ', ' + s.y + ')' + (rw ? ' · 战利品: ' + rw : '');
}
function matsText(c) {
  var out = [], i;
  if (isMatView()) {
    for (i = 0; i < ((c.bars) || []).length; i++) out.push(itemInfo(c.bars[i][0]).zh + '×' + c.bars[i][1]);
    var sl = soulList(c);
    for (i = 0; i < sl.length; i++) out.push(itemInfo(sl[i][0]).zh);
  } else {
    for (i = 0; i < ((c.bg) || []).length; i++) out.push(itemInfo(c.bg[i][0]).zh + '×' + c.bg[i][1]);
  }
  return out.join(' ');
}
function barsText(c) { return matsText(c); }
function bossDropSummary(b) {
  var ds = (b && b.drops) || [];
  var agg = {}, order = [];
  for (var i = 0; i < ds.length; i++) {
    var d = ds[i], key = d.item || '';
    if (!key) continue;
    if (!agg[key]) { agg[key] = { item: key, n: 0 }; order.push(key); }
    agg[key].n += d.n || 1;
  }
  var out = [];
  for (var k = 0; k < order.length; k++) {
    var a = agg[order[k]];
    out.push((IS_EN ? T(a.item) : a.item) + (a.n > 1 ? ' ×' + a.n : ''));
  }
  return out.join('、');
}
function bossDropBriefSources(b) {
  var ds = (b && b.drops) || [], seen = {}, out = [];
  for (var i = 0; i < ds.length; i++) {
    var s = ds[i].src || '';
    if (!s || s === b.n || seen[s]) continue;
    seen[s] = 1; out.push(s);
  }
  return out.join('、');
}
var FD_VIA = {
  bag_content: '宝藏袋内', bag_extra: '宝藏袋附加', direct: '直接掉落',
  on_kill: '首杀发放', event_extra: '事件额外', dialogue: '剧情奖励'
};
var FD_CAT = { boss: 'Boss', elite: '精英', invader: '入侵者', special: '剧情/特殊' };
function fdQty(q) {
  if (!q || !q.length) return '';
  var a = q[0] || 1, b = q.length > 1 ? q[1] : a;
  if (a === b) return '×' + a;
  return '×' + a + '–' + b;
}
function fdQtyShort(q) {
  if (!q || !q.length) return '';
  var a = q[0] || 1, b = q.length > 1 ? q[1] : a;
  if (a === 1 && b === 1) return '';
  return a === b ? ('×' + a) : ('×' + a + '–' + b);
}
function fullDropStats(groups) {
  var n = 0, seen = {}, items = 0;
  groups = groups || [];
  for (var gi = 0; gi < groups.length; gi++) {
    var ds = groups[gi].drops || [];
    for (var di = 0; di < ds.length; di++) {
      n++;
      var key = ds[di].name || ds[di].item || '';
      if (key && !seen[key]) { seen[key] = 1; items++; }
    }
  }
  return { n: n, items: items, groups: groups.length };
}
// Compact "另有" line (flow view): only notable equipment / permanent upgrades.
// Potions (except the 3 permanent ones), consumables, coins/soul coins, souls,
// vanity items, mounts/pets, trophies/lore and common materials stay in the full table only.
var FD_EXTRA_PERM = {
  EstusFlaskShard: 1, HerosCrestItem: 1, PermanentNightOwlPotion: 1, PermanentShinePotion: 1,
  PermanentSoulSiphonPotion: 1, SoulVessel: 1, StaminaVessel: 1, SublimeBoneDust: 1, WorldRune: 1
};
var FD_EXTRA_SETS = {
  LordGwynHelm: '初晓套装', LordGwynArmor: '初晓套装', LordGwynLeggings: '初晓套装',
  StuddedLeatherHelmet: '铆钉皮套装', StuddedLeatherArmor: '铆钉皮套装', StuddedLeatherGreaves: '铆钉皮套装',
  RedClothHat: '红布套装', RedClothTunic: '红布套装', RedClothPants: '红布套装',
  Eyebrella: '眼球伞'
};
var FD_EXTRA_WEAPON = {
  AbyssalFang: 1, AncientFireAxe: 1, ArcherSpiritBell: 1, BarrowBlade: 1, BloomShards: 1,
  BrokenDualBladedAxe: 1, Caltrop: 1, DarkTridentItem: 1, DarkrootHalberd: 1, DiamondCrusherItem: 1,
  DivineSpark: 1, DragonLanceItem: 1, ElfinBow: 1, FarronDart: 1, FireFlask: 1, ForgottenGaiaSword: 1,
  ForgottenRisingSun: 1, HeartOfWinter: 1, HiRyuuSpearItem: 1, Laevateinn: 1, LionheartGunbladeItem: 1,
  MoonlightGreatsword: 1, NullSpriteStaffItem: 1, OldHalberdItem: 1, OssricsGreatsword: 1, PhoenixEgg: 1,
  PyroclasticFlow: 1, RadiantStrand: 1, RoyalGreatsword: 1, SeveringDusk: 1, ShatteredMoonlight: 1,
  ShatteredReflection: 1, SunderedMoon: 1, SunsetQuasar: 1, SwordOfLordGwyn: 1, TaintedBow: 1,
  UhlansSiegebowItem: 1, WandOfFire2: 1, WingedSpearItem: 1, WitchkingMace: 1, WitchkingsSword: 1,
  WrathOfGold: 1, YellowTail: 1,
  Katana: 1, PossessedHatchet: 1, GolemFist: 1, HeatRay: 1, StaffofEarth: 1, Stynger: 1,
  PewMaticHorn: 1, WeatherPain: 1, HoundiusShootius: 1, LucyTheAxe: 1
};
var FD_EXTRA_ACC = {
  AuraOfDecay: 1, AuraOfIlluminance: 1, BandOfCosmicPower: 1, BarrierRing: 1, BloodbaneRing: 1,
  BlueTearstoneRing: 1, BootsOfHaste: 1, BurningAura: 1, BurningStone: 1, ChloranthyRing: 1,
  CovenantOfArtoriasItem: 1, CrackedDragonStone: 1, DragonCharm: 1, DragonCrestShield: 1, DragonStone: 1,
  DragoonHorn: 1, DuskCrownRingItem: 1, EyeOfTheHunt: 1, EstusRing: 1, GemBox: 1, GoldenHairpin: 1,
  IonicFury: 1, IronShield: 1, MorgulBlade: 1, OwlRing: 1, PhoenixSkull: 1, ReflectionShift: 1,
  RingOfFavorAndProtection: 1, RingOfPower: 1, RingofArtorias: 1, SilverSerpentRingItem: 1,
  WingsOfSeath: 1, WolfRingItem: 1, MaskOfTheChild: 1, MaskOfTheMother: 1, MaskOfTheFather: 1,
  AngelWings: 1, BoneHelm: 1, CloudinaBalloon: 1, DemonWings: 1, EoCShield: 1, EyeoftheGolem: 1,
  HarpyWings: 1, HermesBoots: 1, ShinyStone: 1, SpectreGoggles: 1, SunStone: 1, WaterWalkingBoots: 1
};
var FD_EXTRA_TOOL = {
  DraxEX: 1, GreatMagicShieldScroll: 1, HeavenPiercer: 1, LampTome: 1, MagicBarrierScroll: 1,
  AdamantiteDrill: 1, CobaltDrill: 1, Drax: 1, MoltenPickaxe: 1, RodOfHarmony: 1
};
function bossFullDropExtra(b) {
  var groups = (b && b.fullDrops) || [];
  if (!groups.length) return null;
  var core = {}, ds = (b && b.drops) || [];
  for (var i = 0; i < ds.length; i++) core[ds[i].item || ''] = 1;
  var pool = [], seen = {}, ord = 0, gi, di;
  for (gi = 0; gi < groups.length; gi++) {
    var gd = groups[gi].drops || [];
    for (di = 0; di < gd.length; di++) {
      var d = gd[di], nm = d.name || d.nameEn || '';
      if (!nm || core[nm]) continue;
      var raw = d.item || '';
      var internal = raw.indexOf(':') >= 0 ? raw.slice(raw.indexOf(':') + 1) : raw;
      var r = -1, show = (IS_EN && d.nameEn) || nm;
      if (FD_EXTRA_PERM[internal]) r = 0;
      else if (FD_EXTRA_WEAPON[internal]) r = 1;
      else if (FD_EXTRA_SETS[internal]) { r = 2; show = FD_EXTRA_SETS[internal]; }
      else if (FD_EXTRA_ACC[internal]) r = 3;
      else if (FD_EXTRA_TOOL[internal]) r = 4;
      if (r < 0 || seen[show]) continue;
      seen[show] = 1;
      pool.push({ r: r, name: show, ord: ord++ });
    }
  }
  if (!pool.length) return null;
  pool.sort(function (a, b2) { return (a.r - b2.r) || (a.ord - b2.ord); });
  var names = [];
  for (i = 0; i < pool.length; i++) names.push(pool[i].name);
  return { names: names, text: '另有：' + names.slice(0, 3).join('、') + (names.length > 3 ? ' 等 ' + names.length + ' 项' : '') };
}
function fullDropsTableHtml(groups, heading) {
  groups = groups || [];
  if (!groups.length) return '';
  var st = fullDropStats(groups);
  var h = '<div class="dt-sec fd-sec"><div class="dt-sec-title">' + esc(heading || '全部掉落物（完整总表 · 专家 + 失火者/受诅咒）') + '</div>' +
    '<div class="fd-sum">共 ' + st.n + ' 条掉落 · ' + st.items + ' 种物品' + (groups.length > 1 ? ' · ' + groups.length + ' 个来源' : '') + '</div>';
  for (var gi = 0; gi < groups.length; gi++) {
    var g = groups[gi];
    var gName = (IS_EN && g.en) || T(g.zh || g.id);
    var gEn = g.en || '';
    h += '<div class="fd-group"><div class="fd-head"><span class="fd-name">' + esc(gName) + '</span>' +
      (gEn && gEn !== gName ? '<span class="fd-en-inline">' + esc(gEn) + '</span>' : '') +
      (g.cat ? '<span class="chip fd-cat">' + esc(FD_CAT[g.cat] || g.cat) + '</span>' : '') +
      (g.era ? '<span class="chip era-' + esc(g.era) + '">' + esc((eras[g.era] || {}).zh || g.era) + '</span>' : '') + '</div>';
    var ds = g.drops || [];
    for (var di = 0; di < ds.length; di++) {
      var d = ds[di];
      var nm = IS_EN ? (d.nameEn || T(d.name || d.item || '')) : (d.name || d.nameEn || d.item || '');
      var en = d.nameEn || '';
      var raw = d.item || '';
      var internal = raw.indexOf(':') >= 0 ? raw.slice(raw.indexOf(':') + 1) : raw;
      var viaL = FD_VIA[d.via] || d.via || '';
      var sub = [];
      if (!IS_EN && en && en !== nm) sub.push(en);
      if (internal) sub.push(internal);
      if (d.chance === '100%') sub.push('100%');
      h += '<div class="fd-row"' + (d.src ? ' title="来源：' + esc(d.src) + (d.ck ? ' · ' + esc(d.ck) : '') + '"' : '') + '>' +
        '<div class="fd-line"><span class="fd-item">' + esc(nm) + '</span><span class="fd-num">' + esc(fdQty(d.qty)) + '</span>' +
        (d.chance && d.chance !== '100%' ? '<span class="fd-ch">' + esc(d.chance) + '</span>' : '') +
        (viaL ? '<span class="fd-via via-' + esc(d.via) + '">' + esc(viaL) + '</span>' : '') + '</div>' +
        (sub.length ? '<div class="fd-sub">' + esc(sub.join(' · ')) + '</div>' : '') +
        (d.cond ? '<div class="fd-cond">' + esc(d.cond) + '</div>' : '') + '</div>';
    }
    var notes = g.notes || [];
    for (var ni = 0; ni < notes.length; ni++) h += '<div class="fd-note">' + esc(notes[ni]) + '</div>';
    h += '</div>';
  }
  return h + '</div>';
}
function bossDropTableHtml(b, heading) {
  var ds = (b && b.drops) || [];
  if (!ds.length) return '';
  var h = '<div class="dt-sec"><div class="dt-sec-title">' + esc(heading || 'Boss 掉落物（专家 + 失火者/受诅咒）') + '</div><table class="inv"><tr><td class="n">掉落物 / 来源</td><td class="c">类别</td></tr>';
  for (var i = 0; i < ds.length; i++) {
    var d = ds[i];
    var src = d.src || '';
    if (IS_EN) src = T(d.srcEn || src);
    else if (d.srcEn && d.srcEn !== src) src += '（' + d.srcEn + '）';
    var itemTxt = IS_EN ? (d.itemEn || T(d.item || '')) : d.item;
    h += '<tr><td class="n"><span class="drop-item">' + esc(itemTxt) + (d.n > 1 ? ' ×' + d.n : '') + '</span>' +
      (src ? '<span class="en">' + esc(src) + '</span>' : '') + '</td>' +
      '<td class="c">' + esc(d.how || '') + '</td></tr>';
  }
  h += '</table></div>';
  return h;
}
function dropSourceDetailsHtml(d) {
  var era = eras[d.era] || { zh: d.era || '未知' };
  var chips = '';
  if (d.era) chips += '<span class="chip era-' + esc(d.era) + '">' + esc(era.zh) + '</span>';
  if (d.how) chips += '<span class="chip">' + esc(d.how) + '</span>';
  chips += '<span class="chip">' + (d.x != null && d.y != null ? '额外来源' : '无地图事件圈') + '</span>';
  var body = '';
  if (d.x != null && d.y != null) body += coordBlock(d.x, d.y, 0.8);
  body += bossDropTableHtml(d, '掉落物（专家 + 失火者/受诅咒）');
  body += fullDropsTableHtml(d.fullDrops);
  if (d.note) body += '<div class="dt-note">' + esc(d.note) + '</div>';
  return detailsShell(esc(d.zh), chips, body);
}
function tipHtml(h) {
  if(h.kind==='boss')return bossTip(h.ref);
  if (h.kind === 'chest') {
    var c = h.ref;
    var t = '<b>' + esc(c.cn || '宝箱') + ' (' + c.x + ', ' + c.y + ')</b>';
    var subs = [];
    if (!isMatView()) {
      var starL = chestStarLabels(c);
      if (starL.length) subs.push('★ ' + starL.join(' / '));
    }
    var bt = matsText(c);
    if (bt) subs.push(bt);
    if (!subs.length) subs.push(isMatView() ? '无矿锭/普通宝石/水晶碎块/灵魂' : tr('无 ★ 物品（矿锭/宝石/灵魂见「材料」）', 'No ★ items (bars, gems and souls are in Materials)'));
    return t + '<div class="tt-sub">' + esc(subs.join(' ｜ ')) + '</div>';
  }
  if (h.kind === 'stand') {
    var s = h.ref;
    var names = [];
    for (var i = 0; i < s.it.length; i++) names.push(itemLabel(s.it[i][0], s.it[i][1]));
    return '<b>盔甲架 · ' + esc(s.l) + '</b><div class="tt-sub">(' + s.x + ', ' + s.y + ') · ' + esc(names.join('、')) + '</div>';
  }
  if (h.kind === 'secret') {
    var m = h.ref;
    return '<b>' + esc(secretTitle(m)) + '</b><div class="tt-sub">' + esc(secretSub(m)) + '</div>';
  }
  if (h.kind === 'ember') {
    var m2 = h.ref;
    return '<b>' + esc(secretTitle(m2)) + '</b><div class="tt-sub">' + esc(secretSub(m2)) + '</div>';
  }
  if(h.kind==='region')return regionTip(h.ref);
  return '';
}
function showTip(html, x, y) {
  var el = $('tooltip');
  el.innerHTML = html;
  el.classList.remove('hidden');
  var w = el.offsetWidth, h = el.offsetHeight;
  var lx = x + 16, ly = y + 18;
  if (lx + w > window.innerWidth - 8) lx = x - w - 14;
  if (ly + h > window.innerHeight - 8) ly = y - h - 12;
  el.style.left = Math.max(4, lx) + 'px';
  el.style.top = Math.max(4, ly) + 'px';
}
function hideTip() {
  $('tooltip').classList.add('hidden');
  if (state.hover) { state.hover = null; canvas.style.cursor = ''; }
}
function updateCoords(px, py) {
  var w = worldAt(px, py);
  $('coords').textContent = 'x ' + Math.round(w.x) + ' · y ' + Math.round(w.y);
}
function updateHover() {
  if (pointer.x < 0) { hideTip(); return; }
  updateCoords(pointer.x, pointer.y);
  var hit = hitAt(pointer.x, pointer.y);
  if (!hit) { hideTip(); state.hover = null; canvas.style.cursor = ''; return; }
  state.hover = hit;
  canvas.style.cursor = 'pointer';
  showTip(tipHtml(hit), pointer.cx, pointer.cy);
}

// ------------------------------------------------------------------ selection & details
function selectObj(kind, ref) {
  state.selected = { kind: kind, ref: ref };
  updateDetails();
  dirty = true; ensureFrame();
}
function clearSelection() {
  state.selected = null;
  updateDetails();
  dirty = true; ensureFrame();
}
function selectHit(hit) {
  if (!hit) return;
  selectObj(hit.kind, hit.ref);
}
function detailsShell(title, chips, body) {
  return '<div class="dt-head"><div class="dt-title">' + title + '</div>' +
    '<button class="dt-close" data-act="close" title="关闭 (Esc)">✕</button></div>' +
    (chips ? '<div class="dt-chips">' + chips + '</div>' : '') + body;
}
function coordBlock(x, y, zoom) {
  return '<div class="dt-sec"><div class="dt-coord">坐标 (' + x + ', ' + y + ')</div>' +
    '<div class="dt-btns"><button class="btn" data-act="copy" data-x="' + x + '" data-y="' + y + '">复制坐标</button>' +
    '<button class="btn ghost" data-act="focus" data-x="' + x + '" data-y="' + y + '" data-zoom="' + zoom + '">聚焦</button></div></div>';
}
function rewardBlock(list, heading) {
  if (!list || !list.length) {
    return '<div class="dt-sec"><div class="dt-sec-title">' + esc(heading) + '</div><div class="dt-empty">无对应奖励记录</div></div>';
  }
  var h = '<div class="dt-sec"><div class="dt-sec-title">' + esc(heading) + '</div><div class="reward-list">';
  for (var i = 0; i < list.length; i++) {
    var r = list[i];
    var nm = (r.p ? r.p + ' ' : '') + r.zh;
    h += '<div class="reward-item"><span class="cnt">×' + r.n + '</span><span>' + esc(nm) +
      (!IS_EN && r.en && r.en !== r.zh ? ' <span class="en">' + esc(r.en) + '</span>' : '') +
      (r.g ? ' <span class="chip">' + (r.g === 'weapon' ? '武器' : '饰品') + '</span>' : '') +
      (r.v ? '' : ' <span class="chip warn">模组</span>') + '</span></div>';
  }
  return h + '</div></div>';
}
function chestDetailsHtml(c) {
  var chips = '';
  if (c.t) chips += '<span class="chip tier-' + c.t + '">★ ' + c.t + ' 级</span>';
  if (c.ct === 'locked_gold') chips += '<span class="chip chest-lock">上锁金宝箱</span>';
  else if (c.ct === 'locked_shadow') chips += '<span class="chip chest-shadow">上锁暗影宝箱</span>';
  else if (c.ct && LOCKED_BIOME[c.ct]) chips += '<span class="chip chest-biome">' + esc(c.cn || '上锁的环境宝箱') + '</span>';
  if (c.tag) chips += '<span class="chip">' + esc(c.tag) + '</span>';
  chips += '<span class="chip">非空宝箱</span>';
  if (isMatView()) chips += '<span class="chip">' + tr('材料', 'Materials') + '</span>';
  var body = coordBlock(c.x, c.y, 1.05);
  var starGroups = [];
  if (c.sl) for (var kg = 0; kg < c.sl.length; kg++) starGroups.push(c.sl[kg]);
  if (starGroups.length) {
    body += '<div class="dt-sec"><div class="dt-sec-title">★ 重要宝藏（去重 · 不显示前缀 · 稀有度≥4 的装备 + 评分≥' + (CH.threshold || 64) + '）</div><div class="star-list">';
    for (var k = 0; k < starGroups.length; k++) {
      var g = starGroups[k];
      body += '<div class="star-item' + (g.k === 'set' ? ' set-item' : '') + '"><div class="nm">' + esc(g.t) + '</div>';
      if (g.k === 'set' && g.p) {
        var pieces = [];
        for (var pi = 0; pi < g.p.length; pi++) pieces.push(itemLabel(g.p[pi][0], g.p[pi][1]));
        body += '<div class="sub">' + esc(pieces.join(' + ')) + '</div>';
      }
      body += '<div class="meta">';
      if (g.e) body += '<span class="chip">' + esc(classZh[g.e] || g.e) + '</span>';
      if (g.r) body += '<span class="chip">' + esc(rarityText(g.r)) + '</span>';
      var info0 = itemInfo(g.i[0]);
      if (info0.v > 0) body += '<span class="chip">售价 ' + fmtValue(info0.v) + '</span>';
      body += '<span class="chip">评分 ' + g.s + '</span></div></div>';
    }
    body += '</div></div>';
  } else {
    body += '<div class="dt-sec"><div class="dt-empty">此箱没有达到 ★ 条件的物品。</div></div>';
  }
  var bigGems = c.bg || [];
  if (bigGems.length) {
    body += '<div class="dt-sec"><div class="dt-sec-title">大宝石</div><div class="reward-list">';
    for (var bi = 0; bi < bigGems.length; bi++) {
      body += '<div class="reward-item"><span>' + esc(itemInfo(bigGems[bi][0]).zh) + '</span><span class="cnt">×' + bigGems[bi][1] + '</span></div>';
    }
    body += '</div></div>';
  }
  var matBars = c.bars || [];
  if (matBars.length) {
    body += '<div class="dt-sec"><div class="dt-sec-title">矿锭、普通宝石与水晶碎块（含小红玉/蓝玉/紫晶/钻石/琥珀/黄玉/翡翠；不含大宝石）</div><div class="reward-list">';
    for (var mb0 = 0; mb0 < matBars.length; mb0++) {
      body += '<div class="reward-item"><span>' + esc(itemInfo(matBars[mb0][0]).zh) + '</span><span class="cnt">×' + matBars[mb0][1] + '</span></div>';
    }
    body += '</div></div>';
  }
  var matSouls = soulList(c);
  if (matSouls.length) {
    body += '<div class="dt-sec"><div class="dt-sec-title">灵魂（XX之魂）</div><div class="reward-list">';
    for (var ms1 = 0; ms1 < matSouls.length; ms1++) {
      body += '<div class="reward-item"><span>' + esc(itemInfo(matSouls[ms1][0]).zh) + '</span>' + (matSouls[ms1][1] > 1 ? '<span class="cnt">×' + matSouls[ms1][1] + '</span>' : '') + '</div>';
    }
    body += '</div></div>';
  }
  // Full inventory: every item in the chest, identical in treasure and materials views.
  if (c.it && c.it.length) {
    var agg = new Map(), order = [];
    var sSet = new Set(c.s || []);
    for (var j = 0; j < c.it.length; j++) {
      var t = c.it[j];
      var a0 = agg.get(t[0]);
      if (!a0) { a0 = { iid: t[0], cnt: 0, star: false }; agg.set(t[0], a0); order.push(t[0]); }
      a0.cnt += t[1];
      if (sSet.has(j)) a0.star = true;
    }
    if (order.length) {
      body += '<div class="dt-sec"><div class="dt-sec-title">全部物品（去重后 ' + order.length + ' 种 / 原始 ' + c.it.length + ' 项）</div><table class="inv"><tr><td class="n">物品</td><td class="c">数量</td></tr>';
      for (var oi = 0; oi < order.length; oi++) {
        var e2 = agg.get(order[oi]);
        var inf2 = itemInfo(e2.iid);
        var showCnt = e2.cnt > 1 || inf2.mat;
        body += '<tr class="' + (e2.star ? 'starred' : '') + '"><td class="n">' + (e2.star ? '<span class="star-dot">★</span>' : '') + esc(inf2.zh) +
          (!IS_EN && inf2.en && inf2.en !== inf2.zh ? '<span class="en">' + esc(inf2.en) + '</span>' : '') +
          (inf2.mod ? ' <span class="chip warn">模组</span>' : '') + '</td>' +
          '<td class="c">' + (showCnt ? '×' + e2.cnt : '') + '</td></tr>';
      }
      body += '</table></div>';
    }
  }
  if (c.ct && LOCKED_BIOME[c.ct]) body += '<div class="dt-sec"><div class="dt-sec-title">上锁的环境宝箱</div><div class="dt-desc">' + esc(LOCKED_BIOME[c.ct].note) + '</div></div>';
  if (c.note) body += '<div class="dt-note">' + esc(c.note) + '</div>';
  return detailsShell(esc(c.cn || '宝箱'), chips, body);
}
function standDetailsHtml(s) {
  var SLOT = ['头盔', '胸甲', '护腿', '饰品 1', '饰品 2', '饰品 3', '饰品 4', '饰品 5'];
  var chips = '<span class="chip">盔甲架 DisplayDoll</span>' + (s.set ? '<span class="chip">' + esc(s.set) + '</span>' : '') +
    '<span class="chip">' + s.it.length + ' 件</span>';
  var body = coordBlock(s.x, s.y, 1.05);
  body += '<div class="dt-sec"><div class="dt-sec-title">架上的装备（游戏内可直接取走）</div><div class="reward-list">';
  for (var i = 0; i < s.it.length; i++) {
    var it = s.it[i];
    var info = itemInfo(it[0]);
    var extra = [];
    if (info.e) extra.push(classZh[info.e] || info.e);
    if (!info.mod) { var rt = rarityText(info.r); if (rt) extra.push(rt); if (info.v > 0) extra.push('售价 ' + fmtValue(info.v)); }
    body += '<div class="reward-item"><span class="slot">' + SLOT[it[2]] + '</span><span>' + esc(itemLabel(it[0], it[1])) +
      (!IS_EN && info.en && info.en !== info.zh ? '<span class="en">' + esc(info.en) + '</span>' : '') +
      (extra.length ? '<span class="en">' + esc(extra.join(' · ')) + '</span>' : '') + '</span></div>';
  }
  body += '</div></div>';
  if (s.fill) body += '<div class="dt-note">该盔甲架的空饰品槽里放有 ' + s.fill + ' 个占位方块（石块/木材），已从装备列表中略去。</div>';
  return detailsShell('盔甲架 · ' + esc(s.l), chips, body);
}
function secretDetailsHtml(m) {
  if (m.kind === 'soul') {
    var s = m.s;
    var chipsS = '<span class="chip">绿色骷髅头</span><span class="chip">2×2</span>' +
      (s.rewardSkull ? '<span class="chip warn">灵魂奖励骷髅（已合并）</span>' : '');
    return detailsShell('绿色骷髅头', chipsS, coordBlock(s.x, s.y, 1.0) + rewardBlock(s.r, '右键开启获得（SoulSkellyGeocache）'));
  }
  if (m.kind === 'hang') {
    var h = m.s;
    var chipsH = '<span class="chip">绿色悬挂骷髅</span><span class="chip">3×3</span>';
    return detailsShell('绿色悬挂骷髅', chipsH, coordBlock(h.x, h.y, 1.0) + rewardBlock(h.r, '右键开启获得（SoulSkellyGeocache）'));
  }
  return '';
}
function emberDetailsHtml(m) {
  var M = EMBER_META[m.type];
  var cnt = m.type === 'pale' ? (stats.emberPale || 0) : m.type === 'radiant' ? (stats.emberRadiant || 0) : (stats.emberAstral || 0);
  if (!fog.full) cnt = secretMarkers.filter(t => t.kind === 'ember' && t.type === m.type).length;
  var chips = '<span class="chip ember-' + m.type + '">' + esc(M.zh) + '</span><span class="chip">2×2</span><span class="chip">' + (fog.full ? tr("全图 ", "World total ") : tr("已揭开 ", "Revealed ")) + cnt + ' 处</span>';
  var desc;
  if (m.type === 'pale') desc = '武器强化低段材料：在篝火处用于把武器强化到 +1～+5。进入超级困难模式后爆破专家也会出售。';
  else if (m.type === 'radiant') desc = '武器强化中段材料：用于 +6～+8。世界上限达到 +8 后，爆破专家也会出售。';
  else desc = '武器强化顶级材料：只用于 +9、+10。主要来自卓后（Super Hardmode）Boss 首杀的保底掉落（每次 2 个），世界里的自然放置非常稀少。';
  var note = '游戏内形态：2×2 浮动的余烬（EmberVessel）。模组开档时会把世界里的 2×2 黄/粉/蓝队伍方块转换为余烬，右键拾取后变成「已认领」（不可见）。本存档尚未用新版模组开档，所以这里按原始 2×2 队伍方块定位，均视为未认领。';
  if (fog.full && m.type === 'astral') note += ' 右下角调色板/图例区的一块 10×10 蓝色方块和几枚 2×2 队伍方块样本属于地图装饰，已排除。';
  var body = coordBlock(Math.round(m.x), Math.round(m.y), 1.1) +
    '<div class="dt-sec"><div class="dt-sec-title">用途（' + esc(M.en) + '）</div><div class="dt-desc">' + esc(desc) + '</div></div>' +
    '<div class="dt-note">' + esc(note) + '</div>';
  return detailsShell(M.zh, chips, body);
}
function phaseChip(era){return '<span class="chip era-'+era+'">'+esc(phaseName(era))+'</span>';}
function coloredZone(r){return '<span class="chip era-'+r.era+'">'+esc(phaseName(r.era))+' · '+(r.estimate?'推测':'可探索')+'</span>';}
function titledPin(b) {
  return (b.epithet ? '<span class="byname">' + esc(b.epithet) + '</span>' : '') + esc(displayPin(b));
}
function linkEncounter(b){
  return '<button class="linkPin" data-act="entry" data-i="'+BOSS.bosses.indexOf(b)+'">'+badge(b)+phaseChip(b.era)+'<span>'+titledPin(b)+'</span><em>↗</em></button>';
}
function linkRegion(r){
  return '<button class="linkPin" data-act="zone" data-i="'+r.id+'">'+coloredZone(r)+'<span>'+esc(annotated(r,r.name))+'</span><em>↗</em></button>';
}
function regionDetailsHtml(r){
  var chips=coloredZone(r)+'<span class="chip">'+phaseDetails[phaseList.indexOf(r.era)]+'</span>';
  var body='<div class="dt-sec"><div class="dt-sec-title">探索路线</div><div class="dt-desc">'+esc(r.desc)+'</div>'+
   '<div class="dt-btns"><button class="btn" data-act="zone" data-i="'+r.id+'">聚焦区域</button><button class="btn ghost" data-act="directory">分区目录</button></div></div>';
  if(r.again)body+='<div class="returnNote"><b>回访提示</b>'+esc(r.again)+'</div>';
  var entries=BOSS.bosses.filter(function(b){return isBossEntry(b)&&zoneContains(r,b.x,b.y);});
  entries.sort(function(a,b){return phaseList.indexOf(a.era)-phaseList.indexOf(b.era);});
  if(entries.length)body+='<div class="dt-sec"><div class="dt-sec-title">区域内的首领 · 按遭遇阶段</div>'+entries.map(linkEncounter).join('')+'</div>';
  body+='<div class="dt-note">'+(r.estimate?'未查到明确的开门条件，本区按建议路线标注，可能提早抵达。':'按常规流程初次探索的阶段标注。')+'边界为示意，门锁、机关和传送机以游戏为准。</div>';
  return detailsShell(esc(annotated(r,r.name)),chips,body);
}
function bossDetailsHtml(b){
  var chips=badge(b)+(b.tiers?'<span class="chip">'+stageText(b)+'</span>':phaseChip(b.era))+'<span class="chip">'+esc(roleName(b))+'</span>';
  if (!IS_EN && b.star) chips += '<span class="chip provisional">* 新版暂译</span>';
  if(b.special)chips+='<span class="chip warn">'+esc(b.special)+'</span>';
  var title=titledPin(b);
  var body=(!IS_EN&&b.en?'<div class="bossEN">'+esc(b.en)+'</div>':'');
  if(b.epithet && b.epithetSource)body+='<div class="oldName">称号出自'+esc(b.epithetSource)+'</div>';
  if(b.note)body+='<div class="dt-sec"><div class="dt-sec-title">'+(b.role==='summon'?'存放位置':'遭遇提示')+'</div><div class="dt-desc">'+esc(b.note)+'</div></div>';
  body+=coordBlock(Math.round(b.x),Math.round(b.y),.93);
  var r=regionAt(b.x,b.y,false);
  if(r)body+='<div class="dt-sec"><div class="dt-sec-title">'+(b.special?'原地图参照位置':'所在区域')+'</div>'+linkRegion(r)+'</div>';
  var nearby=BOSS.bosses.filter(function(other){return other!==b&&((other.k===b.k&&other.era===b.era)||Math.hypot(other.x-b.x,other.y-b.y)<=20);});
  if(nearby.length)body+='<div class="dt-sec"><div class="dt-sec-title">重叠标记或其他遭遇点</div>'+nearby.map(linkEncounter).join('')+'</div>';
  body+=bossDropTableHtml(b,'关键掉落')+fullDropsTableHtml(b.fullDrops,'掉落记录 · 专家与魂模式');
  if((!b.fullDrops||!b.fullDrops.length)&&b.k==='PrimeGwyn')body+='<div class="dt-note">本图没有原初形态的独立掉落表。普通扎伊尔的奖励请查看西海墓穴标记。</div>';
  return detailsShell(title,chips,body);
}
function bossTip(b){
  var r=regionAt(b.x,b.y,false),g=IS_EN?'':isBossEntry(b)?'遭遇':'标记',d=bossDropSummary(b);
  return badge(b)+(b.epithet?'<span class="byname">'+esc(b.epithet)+'</span>':'')+'<b>'+esc(displayPin(b))+'</b>'+
   '<div class="tt-sub">'+esc(roleName(b))+' · '+stageText(b)+g+' · ('+b.x+', '+b.y+')</div>'+
   (b.special?'<div class="tt-sub tt-drop">仅限'+esc(b.special)+'</div>':r?'<div class="tt-sub">'+esc(annotated(r,r.name))+' · '+phaseName(r.era)+(r.estimate?'路线推测':'可探索')+'</div>':'')+
   (d?'<div class="tt-sub tt-drop">'+esc(d)+'</div>':'');
}
function regionTip(r){
  return '<b style="color:'+rgb(r.color)+'">'+phaseName(r.era)+'</b>　<b>'+esc(annotated(r,r.name))+'</b>'+
   '<div class="tt-sub">'+(r.estimate?'建议阶段 · 推测':'常规路线')+' · '+phaseDetails[phaseList.indexOf(r.era)]+'</div><div class="tt-sub">点击查看通路'+(r.again?'与回访提示':'')+'</div>';
}

function updateDetails() {
  var el = $('details');
  var sel = state.selected;
  if (!sel) { el.classList.add('hidden'); el.innerHTML = ''; resize(); return; }
  var html = '';
  if (sel.kind === 'chest') html = chestDetailsHtml(sel.ref);
  else if (sel.kind === 'stand') html = standDetailsHtml(sel.ref);
  else if (sel.kind === 'boss') html = bossDetailsHtml(sel.ref);
  else if (sel.kind === 'dropnote') html = dropSourceDetailsHtml(sel.ref);
  else if (sel.kind === 'secret') html = secretDetailsHtml(sel.ref);
  else if (sel.kind === 'ember') html = emberDetailsHtml(sel.ref);
  else if (sel.kind === 'region') html = regionDetailsHtml(sel.ref);
  el.innerHTML = html;
  el.classList.remove('hidden');
  el.scrollTop = 0;
  resize();
}
function selectedWorldPos() {
  var sel = state.selected;
  if (!sel) return null;
  if (sel.kind === 'chest') return { x: sel.ref.x, y: sel.ref.y };
  if (sel.kind === 'stand') return { x: sel.ref.x, y: sel.ref.y };
  if (sel.kind === 'boss') return { x: sel.ref.x, y: sel.ref.y };
  if (sel.kind === 'dropnote') return (sel.ref.x != null && sel.ref.y != null) ? { x: sel.ref.x, y: sel.ref.y } : null;
  if (sel.kind === 'secret' || sel.kind === 'ember') return { x: sel.ref.x, y: sel.ref.y };
  if (sel.kind === 'region') {
    var r = sel.ref;
    if (r.rect) return { x: (r.rect[0] + r.rect[2]) / 2, y: (r.rect[1] + r.rect[3]) / 2 };
    var p = r.pin || r.label;
    return p ? { x: p[0], y: p[1] } : null;
  }
  return null;
}

// ------------------------------------------------------------------ search
var searchInput = $('searchInput');
var searchBox = $('searchResults');

var _fullDropIndex = null;
function buildFullDropIndex() {
  if (_fullDropIndex) return _fullDropIndex;
  var idx = [];
  function add(o, kind) {
    var gs = (o && o.fullDrops) || [];
    for (var gi = 0; gi < gs.length; gi++) {
      var g = gs[gi], dr = g.drops || [];
      for (var di = 0; di < dr.length; di++) idx.push({ d: dr[di], g: g, o: o, kind: kind, ord: idx.length });
    }
  }
  var bs = (BOSS && BOSS.bosses) || [];
  for (var bi = 0; bi < bs.length; bi++) if (bs[bi].fullDrops) add(bs[bi], 'boss');
  var srcs = (BOSS && BOSS.dropSources) || [];
  for (var si = 0; si < srcs.length; si++) if (srcs[si].fullDrops) add(srcs[si], 'dropnote');
  _fullDropIndex = idx;
  return idx;
}
function fullDropMatchScore(d, ql) {
  if((d.aliases||[]).some(function(s){return String(s).toLowerCase().indexOf(ql)>=0;}))return 1;
  var nm = (d.name || '').toLowerCase(), en = (d.nameEn || '').toLowerCase();
  var raw = (d.item || '').toLowerCase();
  var internal = raw.indexOf(':') >= 0 ? raw.slice(raw.indexOf(':') + 1) : raw;
  if (nm === ql || en === ql) return 0;
  if (nm.indexOf(ql) === 0 || en.indexOf(ql) === 0) return 1;
  if (nm.indexOf(ql) >= 0 || en.indexOf(ql) >= 0) return 2;
  if (internal.indexOf(ql) >= 0) return 3;
  return -1;
}
function pushFullDrops(rows, ql, allMode) {
  var idx = buildFullDropIndex();
  var hits = [];
  for (var i = 0; i < idx.length; i++) {
    var sc = ql ? fullDropMatchScore(idx[i].d, ql) : 0;
    if (sc >= 0) hits.push({ it: idx[i], sc: sc });
  }
  if (!hits.length) return;
  var viaOrder = { bag_extra: 0, bag_content: 1, direct: 2, on_kill: 3, event_extra: 4, dialogue: 5 };
  var coreOrder = { StaminaVessel: 0, EstusFlaskShard: 0, SublimeBoneDust: 0, SoulVessel: 0, HerosCrestItem: 0, WorldRune: 0 };
  function itRank(h) {
    var raw = h.it.d.item || '';
    var internal = raw.indexOf(':') >= 0 ? raw.slice(raw.indexOf(':') + 1) : raw;
    var coreR = coreOrder[internal] != null ? 0 : 1;
    var vR = viaOrder[h.it.d.via] != null ? viaOrder[h.it.d.via] : 9;
    return h.sc * 1000 + (h.sc <= 2 ? (coreR * 100 + vR * 10) : 0);
  }
  hits.sort(function (a, b) {
    var ra = itRank(a), rb = itRank(b);
    if (ra !== rb) return ra - rb;
    var ya = (a.it.o.y != null ? a.it.o.y : 99999), yb = (b.it.o.y != null ? b.it.o.y : 99999);
    if (ya !== yb) return ya - yb;
    return a.it.ord - b.it.ord;
  });
  var cap = allMode ? 80 : 40;
  var added = 0;
  var grp = allMode ? 'Boss 掉落物（完整总表 · 全部）' : 'Boss 掉落物（完整总表）';
  for (var hi = 0; hi < hits.length && added < cap; hi++) {
    var it2 = hits[hi].it, d = it2.d, g = it2.g, o = it2.o;
    var nm = (IS_EN && d.nameEn) || d.name || d.nameEn || d.item || '';
    var qs = fdQtyShort(d.qty);
    var viaL = FD_VIA[d.via] || d.via || '';
    var catL = FD_CAT[g.cat] || g.cat || '';
    var parts = [];
    parts.push(((IS_EN && g.en) || g.zh || g.id) + '（' + catL + (viaL ? ' · ' + viaL : '') + (d.bag ? ' · ' + d.bag : '') + '）');
    if (d.chance && d.chance !== '100%') parts.push('概率 ' + d.chance);
    if (d.cond) parts.push(d.cond);
    if (o.x != null && o.y != null) parts.push('(' + Math.round(o.x) + ', ' + Math.round(o.y) + ')');
    else parts.push('无地图事件圈，仅资料');
    rows.push({
      group: grp, ico: '◈', title: nm + (qs ? ' ' + qs : ''),
      sub: parts.join(' · ').replace(/\s+/g, ' '), kind: it2.kind, ref: o
    });
    added++;
  }
  if (hits.length > added) {
    rows.push({ group: grp, ico: '…', title: '还有 ' + (hits.length - added) + ' 条匹配，请输入更精确的物品名', sub: '支持中文名 / 英文名 / 内部名', kind: 'none' });
  }
}
function doSearch(raw) {
  var q = raw.trim().replace(/[＊*]$/, '');
  var S = state.search;
  S.q = q; S.active = -1;
  var rows = [];
  if (!q) { S.rows = rows; renderResults(); return; }
  var ql = q.toLowerCase().replace(/embers$/, 'ember');
  var special=specialSearch(ql);if(special){S.rows=special;renderResults();return;}
  var dm = /^(?:boss\s*掉落|boss掉落|掉落|drop)\s*[:：]\s*(.*)$/i.exec(q);
  if (dm) {
    pushFullDrops(rows, dm[1].trim().toLowerCase(), true);
    S.rows = rows.slice(0, 90);
    renderResults();
    return;
  }

  var cm = q.match(/^(-?\d{1,5})\s*[,，:：\s]\s*(-?\d{1,5})$/);
  if (cm) {
    var gx = +cm[1], gy = +cm[2];
    if (gx >= 0 && gx < WIDTH && gy >= 0 && gy < HEIGHT) {
      rows.push({ group: '坐标', ico: '⌖', title: '前往坐标 (' + gx + ', ' + gy + ')', sub: '把地图中心移动到该位置', kind: 'goto', x: gx, y: gy });
    }
  }
  if (/^c\d+_\d+$/i.test(q)) {
    var cc = chestById.get(ql);
    if (cc) { var ccl = isMatView() ? [] : chestStarLabels(cc); var cbt = barsText(cc); rows.push({ group: '宝箱', ico: '▣', title: (cc.cn || '宝箱') + ' ' + cc.id, sub: '(' + cc.x + ', ' + cc.y + ')' + (ccl.length ? ' · ★ ' + ccl.join(' / ') : '') + (cbt ? ' · ' + cbt : ''), kind: 'chest', cid: cc.id }); }
  }

  var matched = [];
  for (var si = 0; si < searchableItems.length; si++) {
    var it = searchableItems[si];
    if (!it.zh && !it.en) continue;
    var zh = (it.zh || '').toLowerCase(), en = (it.en || '').toLowerCase();
    var rank = -1;
    if (zh === ql || en === ql) rank = 0;
    else if (zh.indexOf(ql) === 0 || en.indexOf(ql) === 0) rank = 1;
    else if (zh.indexOf(ql) >= 0 || en.indexOf(ql) >= 0) rank = 2;
    if (rank >= 0 && (itemChests.has(it.id) || itemStands.has(it.id))) matched.push({ it: it, rank: rank });
  }
  matched.sort(function (a, b) { return (a.rank - b.rank) || ((b.it.f || 0) - (a.it.f || 0)); });
  // Exact-name searches (e.g. "狩猎药水", "叶绿锭") list every chest/stand that holds the item,
  // with no per-item cap. Partial multi-item queries keep a bounded list but show the real totals.
  var exact = [];
  for (var exi = 0; exi < matched.length; exi++) if (matched[exi].rank === 0) exact.push(matched[exi]);
  var exactMode = exact.length > 0;
  var activeItems = exactMode ? exact : matched;
  var itemRowCount = 0;
  var ITEM_CHEST_CAP = exactMode ? Infinity : 24, ITEM_ROWS_CAP = exactMode ? Infinity : 120;
  var itemLimit = exactMode ? 80 : 10;
  var totalItemBoxes = 0, totalItemStands = 0;
  for (var ci = 0; ci < matched.length; ci++) {
    totalItemBoxes += (itemChests.get(matched[ci].it.id) || []).length;
    totalItemStands += (itemStands.get(matched[ci].it.id) || []).length;
  }
  if (exactMode) {
    rows.push({
      group: '搜索范围', ico: '⌕',
      title: '精确匹配「' + q + '」：完整列出每一处宝箱与盔甲架',
      sub: '共 ' + exact.length + ' 个物品 · ' + totalItemBoxes + ' 个宝箱' + (totalItemStands ? ' · ' + totalItemStands + ' 个盔甲架' : '') + '；仅部分匹配的其它物品未列出',
      kind: 'none'
    });
  } else if (matched.length > 1) {
    rows.push({
      group: '搜索范围', ico: '⌕',
      title: '匹配 ' + matched.length + ' 个物品，共 ' + totalItemBoxes + ' 个宝箱' + (totalItemStands ? ' · ' + totalItemStands + ' 个盔甲架' : ''),
      sub: '下面列出前 ' + Math.min(matched.length, itemLimit) + ' 个物品（每项最多 ' + ITEM_CHEST_CAP + ' 箱）；输入完整物品名可列出该物品的全部位置',
      kind: 'none'
    });
  }
  for (var mi = 0; mi < activeItems.length && mi < itemLimit && itemRowCount < ITEM_ROWS_CAP; mi++) {
    var sIt = activeItems[mi].it;
    var list = (itemChests.get(sIt.id) || []).slice();
    list.sort(function (a, b) {
      var sa = (a.sl && a.sl.length) ? 1 : 0, sb = (b.sl && b.sl.length) ? 1 : 0;
      if (sa !== sb) return sb - sa;
      return ((b.ss && b.ss[0]) || 0) - ((a.ss && a.ss[0]) || 0);
    });
    var shownChests = 0;
    for (var li = 0; li < list.length && li < ITEM_CHEST_CAP && itemRowCount < ITEM_ROWS_CAP; li++) {
      var c = list[li];
      var es = [];
      for (var k = 0; k < c.it.length; k++) if (c.it[k][0] === sIt.id) es.push(k);
      var cnt = 0;
      for (var k2 = 0; k2 < es.length; k2++) cnt += c.it[es[k2]][1];
      var starred = !!(c.s && c.s.indexOf(es[0]) >= 0);
      rows.push({
        group: '物品 → 宝箱', ico: starred ? '★' : '▢',
        title: itemLabel(sIt.id, cnt),
        sub: sIt.zh + ' · ' + (c.cn || '宝箱') + ' (' + c.x + ', ' + c.y + ')' +
          ' · 共 ' + list.length + ' 箱' + (c.t ? ' · ★ ' + c.t : ''),
        kind: 'chest', cid: c.id
      });
      itemRowCount++; shownChests++;
    }
    if (list.length > shownChests) {
      rows.push({ group: '物品 → 宝箱', ico: '…', title: sIt.zh + ' 还有 ' + (list.length - shownChests) + ' 箱未列出', sub: '输入完整物品名（如「' + sIt.zh + '」）可列出全部位置', kind: 'none' });
    }
    var slist = itemStands.get(sIt.id) || [];
    var standCap = exactMode ? Infinity : 24;
    for (var sli = 0; sli < slist.length && sli < standCap && itemRowCount < ITEM_ROWS_CAP; sli++) {
      var st = slist[sli];
      var scnt = 0, sn = 0;
      for (var sk = 0; sk < st.it.length; sk++) if (st.it[sk][0] === sIt.id) { scnt += st.it[sk][1]; sn++; }
      rows.push({
        group: '物品 → 盔甲架', ico: '⛨',
        title: itemLabel(sIt.id, scnt),
        sub: sIt.zh + ' · ' + st.l + ' · 盔甲架 (' + st.x + ', ' + st.y + ')',
        kind: 'stand', ref: st
      });
      itemRowCount++;
    }
  }
  if (!exactMode && matched.length > itemLimit) {
    rows.push({
      group: '物品 → 宝箱', ico: '…',
      title: '还有 ' + (matched.length - itemLimit) + ' 个匹配物品未列出',
      sub: '请输入更完整的物品名；输入完整物品名会列出该物品的全部宝箱',
      kind: 'none'
    });
  }

  // every grappling hook chest (hooks are always ★-marked, including low-rarity ones)
  if (/钩爪|钩子|吊索|抓钩|grappling|hook/i.test(ql)) {
    var hookRows = 0;
    for (var hi = 0; hi < chests.length && hookRows < 90; hi++) {
      var hc = chests[hi];
      if (!hc.sl || !hc.sl.length) continue;
      var hookNames = [];
      for (var hg = 0; hg < hc.sl.length; hg++) if (hc.sl[hg].e === 'grappling hook') hookNames.push(hc.sl[hg].t);
      if (!hookNames.length) continue;
      rows.push({
        group: '钩爪（全部）', ico: '★', title: hookNames.join(' / '),
        sub: '钩爪 · ' + (hc.cn || '宝箱') + ' (' + hc.x + ', ' + hc.y + ')' + (hc.t ? ' · ★ ' + hc.t : ''),
        kind: 'chest', cid: hc.id
      });
      hookRows++;
    }
  }

  // armor stands by label/set name
  if (ql.length >= 2 && /盔甲架|套装|mannequin|armor|stand/.test(ql)) {
    for (var st2i = 0; st2i < stands.length && st2i < 60; st2i++) {
      var st2 = stands[st2i];
      rows.push({ group: '盔甲架 / 套装', ico: '⛨', title: st2.l, sub: '(' + st2.x + ', ' + st2.y + ') · ' + st2.it.length + ' 件装备', kind: 'stand', ref: st2 });
    }
  }

  pushFullDrops(rows, ql, false);

  var bHits = [];
  for (var bi = 0; bi < (BOSS.bosses || []).length; bi++) {
    var b = BOSS.bosses[bi];
    var bhay = ((b.n || '') + ' ' + (b.k || '')).toLowerCase();
    var bfd = b.fullDrops || [];
    for (var bfi = 0; bfi < bfd.length; bfi++) {
      bhay += ' ' + ((bfd[bfi].id || '') + ' ' + (bfd[bfi].zh || '') + ' ' + (bfd[bfi].en || '') + ' ' + (bfd[bfi].aliases || []).join(' ')).toLowerCase();
    }
    var bds = b.drops || [];
    for (var bdi = 0; bdi < bds.length; bdi++) {
      var bd = bds[bdi];
      bhay += ' ' + ((bd.src || '') + ' ' + (bd.srcEn || '') + ' ' + (bd.item || '') + ' ' + (bd.itemEn || '') + ' ' + (bd.how || '')).toLowerCase();
    }
    if(nameRank(b,ql)<50||bhay.indexOf(ql)>=0)bHits.push(b);
  }
  bHits.sort(function(a,b){return nameRank(a,ql)-nameRank(b,ql)||Number(!!b.special)-Number(!!a.special)||a.y-b.y;});
  var pinRows=[];
  for (var bh = 0; bh < bHits.length && bh < 40; bh++) {
    var bb=bHits[bh];var row=pinSearchRow(bb);
    if(nameRank(bb,ql)<50)pinRows.push(row);else rows.push(row);
  }

  if (BOSS.dropSources) {
    for (var dsi = 0; dsi < BOSS.dropSources.length; dsi++) {
      var ds = BOSS.dropSources[dsi];
      if (ds.search === false) continue;
      var dshay = ((ds.zh || '') + ' ' + (ds.zhEn || '') + ' ' + (ds.en || '') + ' ' + (ds.note || '') + ' ' + (ds.how || '')).toLowerCase();
      var dsd = ds.drops || [];
      for (var dd2 = 0; dd2 < dsd.length; dd2++) dshay += ' ' + ((dsd[dd2].item || '') + ' ' + (dsd[dd2].itemEn || '')).toLowerCase();
      var dsFd = ds.fullDrops || [];
      for (var dfi = 0; dfi < dsFd.length; dfi++) {
        var dfd = dsFd[dfi].drops || [];
        for (var dfj = 0; dfj < dfd.length; dfj++) dshay += ' ' + ((dfd[dfj].name || '') + ' ' + (dfd[dfj].nameEn || '') + ' ' + (dfd[dfj].item || '')).toLowerCase();
      }
      if (dshay.indexOf(ql) >= 0) {
        var dsSum = bossDropSummary(ds);
        var dsEra = (eras[ds.era] || {}).zh || ds.era || '';
        var dsSub = (dsEra ? dsEra + ' · ' : '') + (ds.how || '') + (ds.x != null ? ' · (' + ds.x + ', ' + ds.y + ')' : ' · 不存在于此地图') + ' · 掉落：' + dsSum;
        rows.push({ group: 'Boss 掉落物（无事件圈 / 额外来源）', ico: '◈', title: ds.zh, sub: dsSub, kind: 'dropnote', ref: ds });
      }
    }
  }

  var secRows = [];
  var emberRows = { pale: [], radiant: [], astral: [] };
  if (ql.length >= 2) {
    for (var sm = 0; sm < secretMarkers.length; sm++) {
      var mk = secretMarkers[sm];
      if (mk.kind === 'ember') {
        var Mq = EMBER_META[mk.type];
        if (('余火 余烬 ' + Mq.zh + ' ' + Mq.en + ' ember').toLowerCase().indexOf(ql) >= 0) emberRows[mk.type].push(mk);
        continue;
      }
      var s = mk.s;
      var kw = mk.kind === 'soul' ? '绿色骷髅头 骷髅 灵魂 soul skull' : '绿色悬挂骷髅 悬挂 骷髅 hang skull';
      var hit = kw.toLowerCase().indexOf(ql) >= 0;
      if (!hit && s.r) {
        for (var rj = 0; rj < s.r.length; rj++) {
          var rr = s.r[rj];
          if (((rr.zh || '') + ' ' + (rr.en || '') + ' ' + (rr.p || '')).toLowerCase().indexOf(ql) >= 0) { hit = true; break; }
        }
      }
      if (hit) secRows.push(mk);
    }
  }
  // interleave the three ember kinds so a generic query shows all three at the top
  for (var eki = 0; eki < 40 && (emberRows.pale.length || emberRows.radiant.length || emberRows.astral.length); eki++) {
    if (emberRows.pale.length) secRows.push(emberRows.pale.shift());
    if (emberRows.radiant.length) secRows.push(emberRows.radiant.shift());
    if (emberRows.astral.length) secRows.push(emberRows.astral.shift());
  }
  var emberQuery = /^(?:余烬|余火|苍白余烬|辉光余烬|星界余烬|(?:pale |radiant |astral )?embers?)$/i.test(ql);
  if (emberQuery) { rows = []; pinRows = []; }
  for (var sr = 0; sr < secRows.length; sr++) {
    var mk2 = secRows[sr];
    var isEm2 = mk2.kind === 'ember';
    rows.push({ group: isEm2 ? '余烬（Ember）' : '隐藏要素', ico: isEm2 ? '✦' : '☠', title: secretTitle(mk2), sub: secretSub(mk2), kind: isEm2 ? 'ember' : 'secret', ref: mk2 });
  }

  if (emberQuery) { S.rows=rows; renderResults(); return; }
  if (!fog.full && !pinRows.length && lookupKey(q).length >= 2) {
    var matches = atlas.encounters(spoilers).filter(b => !fog.visible(b.x,b.y) && nameRank(b,q) <= 1);
    // Hide the new name, coordinates and all loot until the player chooses to uncover it.
    matches.forEach(function (b, i) {
      var zone = atlas.ordered.find(r => zoneContains(r,b.x,b.y));
      if (zone) pinRows.push({
        kind: 'revealPin', ico: '◇', group: tr('未揭开的区域','Unexplored areas'),
        title: tr('揭开该标记所在区域','Reveal the matching area') + (matches.length>1 ? ' ' + (i+1) : ''),
        sub: tr('将显示这一个地区的地图和标记','Show the map and markers for this area only'),
        zoneId: zone.id, marker: { x: b.x, y: b.y, k: b.k }
      });
    });
  }
  rows=pinRows.concat(rows);
  if (REG && REG.regions) {
    for (var rgi = 0; rgi < REG.regions.length; rgi++) {
      var rg = REG.regions[rgi];
      var hay=[rg.name,rg.keys,rg.short,rg.desc,rg.again,rg.en].join(' ').toLowerCase();
      if(hay.indexOf(ql)>=0)rows.push(areaRow(rg));
    }
  }
  if (PL && PL.places) {
    for (var pli2 = 0; pli2 < PL.places.length; pli2++) {
      var pl2 = PL.places[pli2];
      var hay3 = [pl2.zh,pl2.en,(pl2.aliases||[]).join(' ')].join(' ').toLowerCase();
      if (hay3.indexOf(ql) >= 0) rows.push({ group: '地名', ico: '文', title: annotated(pl2,pl2.zh), sub: (IS_EN ? '' : pl2.en + ' · ') + '(' + pl2.x + ', ' + pl2.y + ')', kind: 'place', x: pl2.x, y: pl2.y });
    }
  }

  S.rows = rows.slice(0, exactMode ? 1200 : 220);
  renderResults();
}
function renderResults() {
  var S = state.search;
  $('searchClear').classList.toggle('hidden', !S.q);
  if (!S.q) { S.view = []; S.notice = ''; searchBox.classList.add('hidden'); searchBox.innerHTML = ''; return; }
  var view = buildSearchView(S);
  S.view = view.rows;
  S.notice = view.notice || '';
  var rows = S.view || [];
  var noticeHtml = S.notice ? '<div class="sr-notice">' + esc(S.notice) + '</div>' : '';
  if (!rows.length) {
    searchBox.classList.remove('hidden');
    searchBox.innerHTML = noticeHtml + '<div class="sr-empty">' + (fog.full ? tr('没有匹配的结果','No results') :
      tr('已揭开的范围内没有结果。可先在地区目录中揭图。','No matches in revealed areas. Open a location in the area list first.')) + '</div>';
    return;
  }
  var html = noticeHtml, lastGroup = null;
  for (var i = 0; i < rows.length; i++) {
    var r = rows[i];
    if (r.group !== lastGroup) { html += '<div class="sr-group">' + esc(r.group) + '</div>'; lastGroup = r.group; }
    html += '<div class="sr-item' + (i === S.active ? ' active' : '') + '" data-idx="' + i + '">' +
      '<span class="sr-ico">' + esc(r.ico || '•') + '</span><div class="sr-main">' +
      '<div class="sr-title">' + esc(r.title) + '</div>' +
      (r.sub ? '<div class="sr-sub">' + esc(r.sub) + '</div>' : '') + '</div></div>';
  }
  searchBox.innerHTML = html;
  searchBox.classList.remove('hidden');
  var act = searchBox.querySelector('.sr-item.active');
  if (act && act.scrollIntoView) act.scrollIntoView({ block: 'nearest' });
}
function closeResults() { searchBox.classList.add('hidden'); }
function clearSearch() {
  searchInput.value = '';
  state.search.q = ''; state.search.rows = []; state.search.view = []; state.search.notice = ''; state.search.active = -1;
  renderResults();
}
function activateEntry(en) {
  closeResults();
  if (!en) return;
  hideTip();document.body.classList.remove('side-open');
  if(document.activeElement===searchInput)searchInput.blur();
  if(['chest','stand','secret','ember'].indexOf(en.kind)>=0){
    var targetChest=en.kind==='chest'?chestById.get(en.cid):null;
    var allowMats=targetChest&&isMatView()&&hasMaterialContent(targetChest);
    if(!isTreasureView()&&!allowMats){VIEW_MODE='treasure';saveViewMode();renderLayerPanel();}
    if(en.kind==='chest')layers.chests=true;else if(en.kind==='stand')layers.stands=true;
    else if(en.kind==='secret')layers[en.ref.kind==='soul'?'soul':'hanging']=true;
    else if(en.kind==='ember'){layers.emberPale=true;layers.emberAstral=true;layers.emberRadiant=true;}
    syncLayerUI();
  }
  if (en.kind === 'revealPin') {
    setPainting(false);
    fog.reveal(en.zoneId);
    refreshMap();
    var match = BOSS.bosses.find(b => b.x === en.marker.x && b.y === en.marker.y && b.k === en.marker.k);
    if (match) activateEntry({ kind:'boss', ref:match });
    return;
  }
  if (en.kind === 'goto') {
    clearSelection();
    flyTo(en.x, en.y, Math.max(cam.zoom, 0.9), 650);
  } else if (en.kind === 'chest') {
    var c = chestById.get(en.cid);
    if (!c) return;
    selectObj('chest', c);
    flyTo(c.x, c.y, Math.max(cam.zoom, 1.05), 650);
  } else if (en.kind === 'stand') {
    selectObj('stand', en.ref);
    flyTo(en.ref.x, en.ref.y, Math.max(cam.zoom, 1.05), 650);
  } else if (en.kind === 'boss') {
    if (VIEW_MODE !== 'flow') { VIEW_MODE = 'flow'; saveViewMode(); clearSelection(); renderLayerPanel(); }
    layers.bosses=true;ensurePhase(en.ref.era);
    if(!isBossEntry(en.ref))layers.onlyBoss=false;
    saveLayers();syncLayerUI();
    selectObj('boss', en.ref);
    flyTo(en.ref.x, en.ref.y, Math.max(cam.zoom, 0.8), 650);
  } else if (en.kind === 'dropnote') {
    if (VIEW_MODE !== 'flow') { VIEW_MODE = 'flow'; saveViewMode(); clearSelection(); renderLayerPanel(); }
    selectObj('dropnote', en.ref);
    if (en.ref.x != null && en.ref.y != null) flyTo(en.ref.x, en.ref.y, Math.max(cam.zoom, 0.75), 650);
  } else if (en.kind === 'secret' || en.kind === 'ember') {
    selectObj(en.kind, en.ref);
    flyTo(en.ref.x, en.ref.y, Math.max(cam.zoom, 1.0), 650);
  } else if (en.kind === 'region') {
    openZone(en.ref);
  } else if (en.kind === 'place') {
    if (VIEW_MODE !== 'flow') { VIEW_MODE = 'flow'; saveViewMode(); clearSelection(); renderLayerPanel(); }
    clearSelection();layers.places=true;syncLayerUI();flyTo(en.x, en.y, Math.max(cam.zoom, 0.5), 650);
  }
}

// ------------------------------------------------------------------ search distance sorting
function searchOrigin() {
  if (state.clickPos) return { x: state.clickPos.x, y: state.clickPos.y, from: 'click' };
  var sp = selectedWorldPos();
  if (sp) return { x: Math.round(sp.x), y: Math.round(sp.y), from: 'selected' };
  return null;
}
function searchRowPos(r) {
  if (!r) return null;
  if (r.kind === 'chest') {
    var c = chestById.get(r.cid);
    return c ? { x: c.x, y: c.y } : null;
  }
  if (r.kind === 'stand' || r.kind === 'secret' || r.kind === 'ember' || r.kind === 'boss' || r.kind === 'dropnote') {
    var o = r.ref;
    return (o && o.x != null && o.y != null) ? { x: o.x, y: o.y } : null;
  }
  if (r.kind === 'goto' || r.kind === 'place') {
    return (r.x != null && r.y != null) ? { x: r.x, y: r.y } : null;
  }
  if (r.kind === 'revealPin') {
    return r.marker ? { x: r.marker.x, y: r.marker.y } : null;
  }
  if (r.kind === 'region') {
    var g = r.ref;
    if (!g) return null;
    var p = g.pin || g.label;
    if (p) return { x: p[0], y: p[1] };
    if (g.rect) return { x: (g.rect[0] + g.rect[2]) / 2, y: (g.rect[1] + g.rect[3]) / 2 };
  }
  return null;
}
function searchDistText(d) {
  return (d < 100 ? d.toFixed(1) : String(Math.round(d))) + (IS_EN ? ' tiles' : ' 格');
}
function buildSearchView(S) {
  var rows = S.rows || [];
  if (S.sort !== 'distance') return { rows: rows, notice: '' };
  var o = searchOrigin();
  if (!o) {
    return {
      rows: rows,
      notice: tr('尚未设置当前坐标：先在地图上单击一点（或选中一个标记），再按距离排序。',
        'No current position yet: click a point on the map (or select a marker), then sort by distance.')
    };
  }
  var withPos = [], noPos = [];
  for (var i = 0; i < rows.length; i++) {
    var r = rows[i];
    var pos = r.kind === 'none' ? null : searchRowPos(r);
    if (!pos) { noPos.push(r); continue; }
    var dx = pos.x - o.x, dy = pos.y - o.y;
    var copy = {}, k;
    for (k in r) copy[k] = r[k];
    copy._dist = Math.sqrt(dx * dx + dy * dy);
    withPos.push(copy);
  }
  withPos.sort(function (a, b) { return a._dist - b._dist; });
  var grp = tr('按与当前坐标 (' + o.x + ', ' + o.y + ') 的距离由近到远排序',
    'Sorted by distance from (' + o.x + ', ' + o.y + ')');
  var out = [];
  for (var j = 0; j < withPos.length; j++) {
    var rw = withPos[j];
    var oldSub = rw.sub || '';
    rw.group = grp;
    rw.sub = IS_EN
      ? (searchDistText(rw._dist) + ' away' + (oldSub ? ' · ' + oldSub : ''))
      : ('距 ' + searchDistText(rw._dist) + (oldSub ? ' · ' + oldSub : ''));
    out.push(rw);
  }
  if (noPos.length) {
    var noteGrp = tr('说明（无坐标，不参与排序）', 'Notes (no position, unsorted)');
    for (var m = 0; m < noPos.length; m++) {
      var rn = {}, k2;
      for (k2 in noPos[m]) rn[k2] = noPos[m][k2];
      rn.group = noteGrp;
      out.push(rn);
    }
  }
  return { rows: out, notice: '' };
}
function updateSearchSortUI() {
  var btn = $('searchSort');
  if (!btn) return;
  var on = state.search.sort === 'distance';
  btn.setAttribute('aria-pressed', String(on));
  btn.classList.toggle('active', on);
}

// ------------------------------------------------------------------ minimap
var miniDrag = false;
function sizeMini() {
  var mw = mini.clientWidth || 232, mh = mini.clientHeight || 72;
  mini.width = Math.round(mw * dpr); mini.height = Math.round(mh * dpr);
  mini._w = mw; mini._h = mh;
}
function miniTransform() {
  var mw = mini._w || 232, mh = mini._h || 72;
  var s = Math.min(mw / WIDTH, mh / HEIGHT);
  var dw = WIDTH * s, dh = HEIGHT * s;
  return { s: s, ox: (mw - dw) / 2, oy: (mh - dh) / 2, dw: dw, dh: dh };
}
function drawMinimap() {
  if (!mini._w) return;
  var T = miniTransform();
  mctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  mctx.clearRect(0, 0, mini._w, mini._h);
  mctx.fillStyle = '#0a0d12'; mctx.fillRect(0, 0, mini._w, mini._h);
  if (basemap.complete && basemap.naturalWidth) {
    mctx.save();
    fog.clip(mctx, T.ox, T.oy, T.s);
    mctx.imageSmoothingEnabled = true;
    mctx.drawImage(basemap, T.ox, T.oy, T.dw, T.dh);
    mctx.fillStyle = 'rgba(0,0,0,.2)';
    mctx.fillRect(T.ox, T.oy, T.dw, T.dh);
    mctx.restore();
  }
  var vw = viewW / cam.zoom, vh = viewH / cam.zoom;
  var rx = T.ox + (cam.x - vw / 2) * T.s, ry = T.oy + (cam.y - vh / 2) * T.s;
  var rw = Math.max(2, Math.min(T.dw, vw * T.s)), rh = Math.max(2, Math.min(T.dh, vh * T.s));
  rx = clamp(rx, T.ox, T.ox + T.dw - rw); ry = clamp(ry, T.oy, T.oy + T.dh - rh);
  mctx.strokeStyle = '#ffcf66'; mctx.lineWidth = 1.5;
  mctx.strokeRect(rx + 0.5, ry + 0.5, rw - 1, rh - 1);
  var sp = selectedWorldPos();
  if (sp) {
    mctx.fillStyle = '#ffffff';
    mctx.beginPath(); mctx.arc(T.ox + sp.x * T.s, T.oy + sp.y * T.s, 2.6, 0, Math.PI * 2); mctx.fill();
  }
  if (state.clickPos) {
    mctx.strokeStyle = 'rgba(255,255,255,.8)'; mctx.lineWidth = 1;
    var cx0 = T.ox + state.clickPos.x * T.s, cy0 = T.oy + state.clickPos.y * T.s;
    mctx.beginPath(); mctx.moveTo(cx0 - 3, cy0); mctx.lineTo(cx0 + 3, cy0); mctx.moveTo(cx0, cy0 - 3); mctx.lineTo(cx0, cy0 + 3); mctx.stroke();
  }
}
function miniJump(e) {
  var rect = mini.getBoundingClientRect();
  var T = miniTransform();
  var mx = e.clientX - rect.left - T.ox, my = e.clientY - rect.top - T.oy;
  cam.x = mx / T.s; cam.y = my / T.s;
  fly = null; clampCam(); dirty = true; ensureFrame(); scheduleHash();
}

// ------------------------------------------------------------------ misc UI
var toastTimer = 0;
function toast(msg, ms) {
  var el = $('toast');
  el.textContent = msg;
  el.classList.remove('hidden');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(function () { el.classList.add('hidden'); }, ms || 2200);
}
function fallbackCopy(txt, done) {
  var ta = document.createElement('textarea');
  ta.value = txt; ta.style.position = 'fixed'; ta.style.top = '-100px'; ta.style.opacity = '0';
  document.body.appendChild(ta); ta.select();
  var ok = false;
  try { ok = document.execCommand('copy'); } catch (e) {}
  document.body.removeChild(ta);
  if (ok) done(); else toast('复制失败，请手动记录：' + txt);
}
function copyText(txt) {
  var done = function () { toast('已复制 ' + txt); };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(txt).then(done, function () { fallbackCopy(txt, done); });
  } else fallbackCopy(txt, done);
}

function bindEvents() {
  $('details').addEventListener('click', function (e) {
    var btn = e.target.closest('[data-act]');
    if (!btn) return;
    var act = btn.dataset.act;
    if (act === 'close') { clearSelection(); }
    else if(act==='entry'){activateEntry({kind:'boss',ref:BOSS.bosses[+btn.dataset.i]});}
    else if(act==='zone'){openZone(regions[+btn.dataset.i]);}
    else if(act==='directory'){$('zoneDirectory').showModal();}
    else if (act === 'copy') { copyText('(' + btn.dataset.x + ', ' + btn.dataset.y + ')'); }
    else if (act === 'focus') {
      var fx = +btn.dataset.x, fy = +btn.dataset.y, fz = +btn.dataset.zoom || 1;
      flyTo(fx, fy, Math.max(cam.zoom, fz), 600);
    }
  });

  $('layersToggle').addEventListener('click', function () {
    var p = $('layers'); p.classList.toggle('collapsed');
    this.setAttribute('aria-expanded',String(!p.classList.contains('collapsed')));
    $('layersToggle').textContent = p.classList.contains('collapsed') ? '▸' : '▾';
    dirty = true; ensureFrame();
  });

  if ($('shotClose')) $('shotClose').addEventListener('click', closeShotModal);
  if ($('shotModal')) $('shotModal').addEventListener('click', function (e) { if (e.target === $('shotModal')) closeShotModal(); });
  if ($('shotFlow')) $('shotFlow').addEventListener('click', function () { exportMapPng('flow'); });
  if ($('shotFlowTele')) $('shotFlowTele').addEventListener('click', function () { exportMapPng('flowtele'); });
  if ($('shotCombo')) $('shotCombo').addEventListener('click', function () { exportMapPng('combo'); });
  $('zoomIn').addEventListener('click', function () { zoomCenter(1.4); });
  $('zoomOut').addEventListener('click', function () { zoomCenter(1 / 1.4); });
  $('zoomFit').addEventListener('click', fitAll);
  function setSide(open) { document.body.classList.toggle('side-open', !!open); }
  $('menuBtn').addEventListener('click', function (e) { e.stopPropagation(); setSide(!document.body.classList.contains('side-open')); });
  $('sideMask').addEventListener('click', function () { setSide(false); });
  $('sideClose').addEventListener('click', function () { setSide(false); });

  bindAtlas();bindExploration();updateSearchSortUI();

  mini.addEventListener('pointerdown', function (e) {
    miniDrag = true;
    try { mini.setPointerCapture(e.pointerId); } catch (err) {}
    miniJump(e);
  });
  mini.addEventListener('pointermove', function (e) { if (miniDrag) miniJump(e); });
  mini.addEventListener('pointerup', function (e) { miniDrag = false; try { mini.releasePointerCapture(e.pointerId); } catch (err) {} });
  mini.addEventListener('pointercancel', function () { miniDrag = false; });

  searchInput.addEventListener('input', function () {
    clearTimeout(searchInput._t);
    searchInput._t = setTimeout(function () { doSearch(searchInput.value); }, 90);
  });
  searchInput.addEventListener('focus', function () {
    if (state.search.q) renderResults();
    else searchBox.classList.add('hidden');
  });
  $('searchClear').addEventListener('click', function () { clearSearch(); searchInput.focus(); });
  $('searchSort').addEventListener('click', function () {
    state.search.sort = state.search.sort === 'distance' ? 'relevance' : 'distance';
    state.search.active = -1;
    try { localStorage.setItem(SEARCH_SORT_KEY, state.search.sort); } catch (e) {}
    updateSearchSortUI();
    if (state.search.q) renderResults();
    if (state.search.sort === 'distance' && !searchOrigin()) {
      toast(tr('先在地图上单击一点（或选中一个标记）设置当前坐标，再按距离排序。',
        'Click a point on the map (or select a marker) to set the current position first.'), 3600);
    }
  });
  searchBox.addEventListener('click', function (e) {
    var item = e.target.closest('.sr-item');
    if (!item) return;
    var idx = +item.dataset.idx;
    activateEntry((state.search.view || state.search.rows || [])[idx]);
  });
  searchInput.addEventListener('keydown', function (e) {
    var rows = state.search.view || state.search.rows || [];
    if (e.key === 'ArrowDown') {
      if (rows.length) { state.search.active = (state.search.active + 1) % rows.length; renderResults(); }
      e.preventDefault();
    } else if (e.key === 'ArrowUp') {
      if (rows.length) { state.search.active = (state.search.active - 1 + rows.length) % rows.length; renderResults(); }
      e.preventDefault();
    } else if (e.key === 'Enter') {
      if(e.isComposing)return;
      if(state.search.q!==searchInput.value.trim()){clearTimeout(searchInput._t);doSearch(searchInput.value);rows=state.search.view||state.search.rows||[];}
      var idx = state.search.active >= 0 ? state.search.active : 0;
      if (rows[idx]) activateEntry(rows[idx]);
      e.preventDefault();
    } else if (e.key === 'Escape') {
      if (!searchBox.classList.contains('hidden')) { closeResults(); }
      else if (state.selected) { clearSelection(); }
      else if (state.search.q) { clearSearch(); searchInput.blur(); }
      else { searchInput.blur(); }
      e.preventDefault();
    }
  });
  document.addEventListener('pointerdown', function (e) {
    if (!e.target.closest || (!e.target.closest('#searchWrap') && !e.target.closest('#searchResults'))) closeResults();
  }, true);

  var drag = null;
  var ptrs = new Map();
  var pinch = null;
  function pinchInfo() {
    var a = [];
    ptrs.forEach(function (v) { a.push(v); });
    var r = canvas.getBoundingClientRect();
    return {
      d: Math.max(12, Math.sqrt(Math.pow(a[1].x - a[0].x, 2) + Math.pow(a[1].y - a[0].y, 2))),
      x: (a[0].x + a[1].x) / 2 - r.left,
      y: (a[0].y + a[1].y) / 2 - r.top
    };
  }
  canvas.addEventListener('pointerdown', function (e) {
    // While painting, the middle mouse button pans without changing the fog.
    if (e.pointerType === 'mouse' && e.button !== 0 && !(painting && e.button === 1)) return;
    if (painting && e.button === 1) e.preventDefault();
    ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (ptrs.size === 2) {
      var pm = pinchInfo();
      pinch = { d0: pm.d, z0: cam.zoom, wx: cam.x + (pm.x - viewW / 2) / cam.zoom, wy: cam.y + (pm.y - viewH / 2) / cam.zoom };
      drag = null; fly = null; canvas.classList.remove('dragging'); hideTip();
      try { canvas.setPointerCapture(e.pointerId); } catch (err) {}
      return;
    }
    if (ptrs.size > 2) return;
    drag = { id: e.pointerId, btn: e.button, x: e.clientX, y: e.clientY, camX: cam.x, camY: cam.y, moved: false };
    fly = null;
    try { canvas.setPointerCapture(e.pointerId); } catch (err) {}
  });
  canvas.addEventListener('pointermove', function (e) {
    if (ptrs.has(e.pointerId)) ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pinch && ptrs.size >= 2) {
      var pi = pinchInfo();
      var nz = clamp(pinch.z0 * pi.d / pinch.d0, minZoom, maxZoom);
      cam.zoom = nz;
      cam.x = pinch.wx - (pi.x - viewW / 2) / nz;
      cam.y = pinch.wy - (pi.y - viewH / 2) / nz;
      clampCam(); hideTip(); dirty = true; ensureFrame();
      return;
    }
    var p = eventPos(e);
    pointer.x = p.x; pointer.y = p.y; pointer.cx = e.clientX; pointer.cy = e.clientY;
    if (drag && drag.id === e.pointerId) {
      var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (!drag.moved && Math.sqrt(dx * dx + dy * dy) > 4) {
        drag.moved = true;
        canvas.classList.add('dragging');
        hideTip();
      }
      if (drag.moved) {
        cam.x = drag.camX - dx / cam.zoom;
        cam.y = drag.camY - dy / cam.zoom;
        clampCam(); dirty = true; ensureFrame();
        updateCoords(p.x, p.y);
      } else {
        updateHover();
      }
    } else {
      updateHover();
    }
  });
  canvas.addEventListener('pointerup', function (e) {
    ptrs.delete(e.pointerId);
    if (pinch) {
      if (ptrs.size < 2) { pinch = null; scheduleHash(); }
      try { canvas.releasePointerCapture(e.pointerId); } catch (err) {}
      return;
    }
    if (!drag || drag.id !== e.pointerId) return;
    var moved = drag.moved, dragBtn = drag.btn;
    drag = null;
    canvas.classList.remove('dragging');
    try { canvas.releasePointerCapture(e.pointerId); } catch (err) {}
    if (!moved && dragBtn !== 0) return;
    if (!moved) {
      var p = eventPos(e);
      var w = worldAt(p.x, p.y);
      state.clickPos = { x: Math.round(w.x), y: Math.round(w.y) };
      updateCoords(p.x, p.y);
      var hit = hitAt(p.x, p.y);
      if (hit) selectHit(hit); else clearSelection();
      if(hit&&hit.kind==='region'&&cam.zoom<.25)openZone(hit.ref);
      if(hit&&hit.kind==='boss'&&cam.zoom<.34)flyTo(hit.ref.x,hit.ref.y,.8,450);
      dirty = true; ensureFrame();
    } else {
      scheduleHash();
    }
  });
  canvas.addEventListener('pointercancel', function (e) {
    if (e && e.pointerId != null) ptrs.delete(e.pointerId);
    if (ptrs.size < 2) pinch = null;
    drag = null; canvas.classList.remove('dragging');
  });
  canvas.addEventListener('pointerleave', function () {
    if (!drag) { pointer.x = -1; pointer.y = -1; hideTip(); }
  });
  canvas.addEventListener('mousedown', function (e) { if (painting && e.button === 1) e.preventDefault(); });
  canvas.addEventListener('contextmenu', function (e) { if (painting) e.preventDefault(); });
  canvas.addEventListener('wheel', function (e) {
    e.preventDefault();
    var dy = e.deltaY;
    if (e.deltaMode === 1) dy *= 32;
    var factor = Math.exp(-dy * 0.0012);
    factor = clamp(factor, 0.5, 2);
    fly = null;
    var p = eventPos(e);
    zoomAt(p.x, p.y, cam.zoom * factor);
  }, { passive: false });
  canvas.addEventListener('dblclick', function (e) {
    fly = null;
    var p = eventPos(e);
    zoomAt(p.x, p.y, cam.zoom * 1.8);
  });

  window.addEventListener('keydown', function (e) {
    if($('zoneDirectory').open)return;
    var tgt = e.target;
    if (tgt && (tgt.tagName === 'INPUT' || tgt.tagName === 'TEXTAREA')) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === 'Escape' && $('shotModal') && !$('shotModal').classList.contains('hidden')) {
      closeShotModal(); e.preventDefault(); return;
    }
    if (e.key === '/' || (e.key === 'f' && e.shiftKey)) {
      searchInput.focus(); searchInput.select(); e.preventDefault();
    } else if (e.key === 'Escape') {
      if (!searchBox.classList.contains('hidden')) { closeResults(); }
      else if (state.selected) { clearSelection(); state.clickPos = null; dirty = true; ensureFrame(); }
      else if (state.clickPos) { state.clickPos = null; dirty = true; ensureFrame(); }
    } else if (e.key === '+' || e.key === '=') {
      zoomCenter(1.35); e.preventDefault();
    } else if (e.key === '-' || e.key === '_') {
      zoomCenter(1 / 1.35); e.preventDefault();
    } else if (e.key === '0') {
      fitAll(); e.preventDefault();
    } else if (e.key === 'ArrowLeft') {
      cam.x -= 90 / cam.zoom; fly = null; clampCam(); dirty = true; ensureFrame(); scheduleHash(); e.preventDefault();
    } else if (e.key === 'ArrowRight') {
      cam.x += 90 / cam.zoom; fly = null; clampCam(); dirty = true; ensureFrame(); scheduleHash(); e.preventDefault();
    } else if (e.key === 'ArrowUp') {
      cam.y -= 90 / cam.zoom; fly = null; clampCam(); dirty = true; ensureFrame(); scheduleHash(); e.preventDefault();
    } else if (e.key === 'ArrowDown') {
      cam.y += 90 / cam.zoom; fly = null; clampCam(); dirty = true; ensureFrame(); scheduleHash(); e.preventDefault();
    }
  });

  window.addEventListener('resize', function () { resize(); });
  if (window.ResizeObserver) {
    try { new ResizeObserver(function () { resize(); }).observe(stageEl); } catch (e) {}
  }
}

function syncStageToolsBottom() {
  var tools = $('stageTools');
  if (!tools || !stageEl) return;
  var sr = stageEl.getBoundingClientRect(), tr = tools.getBoundingClientRect();
  if (!tr.height) return;
  stageEl.style.setProperty('--tools-bottom', Math.max(0, Math.round(tr.bottom - sr.top)) + 'px');
}
function resize() {
  syncStageToolsBottom();
  var nw = Math.max(50, stageEl.clientWidth || window.innerWidth);
  var nh = Math.max(50, stageEl.clientHeight || window.innerHeight);
  if (nw === viewW && nh === viewH && canvas.width === Math.round(nw * dpr)) return;
  var wasFit=Math.abs(cam.zoom-minZoom)<.0002;
  viewW = nw;
  viewH = nh;
  canvas.width = Math.round(viewW * dpr);
  canvas.height = Math.round(viewH * dpr);
  minZoom = Math.min(viewW / WIDTH, viewH / HEIGHT);
  if (cam.zoom < minZoom||wasFit) cam.zoom = minZoom;
  clampCam();
  sizeMini();
  dirty = true; ensureFrame();
}

function applyHashOrFit() {
  var h = location.hash || '';
  var params = new URLSearchParams(h.charAt(0) === '#' ? h.slice(1) : h);
  var hx = parseFloat(params.get('x')), hy = parseFloat(params.get('y')), hz = parseFloat(params.get('z'));
  if (isFinite(hx) && isFinite(hy) && isFinite(hz) && (fog.visible(hx, hy) || fog.empty)) {
    cam.x = hx; cam.y = hy; cam.zoom = clamp(hz, minZoom, maxZoom);
    clampCam();
  } else {
    if (!fog.full && fog.count) { focusArea(fog.last, false); return; }
    cam.x = WIDTH / 2; cam.y = HEIGHT / 2; cam.zoom = minZoom;
    clampCam();
  }
}

// ------------------------------------------------------------------ full-map PNG export
// Renders the entire world (WIDTH x HEIGHT, 1 px per tile) offscreen through the normal
// draw() pipeline and downloads it as PNG.
//   kind = 'flow'     : flow view (bosses, other encounters, places and teleporters)
//   kind = 'flowtele' : flow view + teleporter view combined
//   kind = 'combo'    : treasure view content + material labels combined
function stampNow() {
  var d = new Date(), pad = function (n) { return (n < 10 ? '0' : '') + n; };
  return d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) + '-' + pad(d.getHours()) + pad(d.getMinutes()) + pad(d.getSeconds());
}
function renderExportCanvas(kind) {
  if (EXPORT_ACTIVE) return null;
  EXPORT_ACTIVE = true; EXPORT_KIND = kind;
  var sCtx = ctx, sCam = cam, sViewW = viewW, sViewH = viewH, sDpr = dpr;
  var sMode = VIEW_MODE, sLayers = {}, k;
  for (k in layers) sLayers[k] = layers[k];
  var sSel = state.selected, sClick = state.clickPos;
  var off = document.createElement('canvas');
  off.width = WIDTH; off.height = HEIGHT;
  var octx = off.getContext('2d');
  var summary = null, failed = false;
  try {
    if (kind === 'flow' || kind === 'flowtele') {
      VIEW_MODE = 'flow';
      layers.bosses = true; layers.eraPre = true; layers.eraHm = true; layers.eraShm = true;
      layers.places = true;
    } else {
      VIEW_MODE = 'treasure';
      layers.stars = true; layers.chests = true; layers.chestHi = true; layers.stands = true;
      layers.soul = true; layers.hanging = true;
      layers.emberPale = true; layers.emberRadiant = true; layers.emberAstral = true;
      layers.bosses = false; layers.places = false; layers.regions = false;
    }
    state.selected = null; state.clickPos = null;
    ctx = octx;
    cam = { x: WIDTH / 2, y: HEIGHT / 2, zoom: 1 };
    viewW = WIDTH; viewH = HEIGHT; dpr = 1;
    draw();
    var cnt = {};
    for (var hi = 0; hi < hits.length; hi++) {
      var hk = hits[hi].kind + ':' + hits[hi].type;
      cnt[hk] = (cnt[hk] || 0) + 1;
    }
    summary = {
      kind: kind, width: off.width, height: off.height, zoomPct: Math.round(cam.zoom * 100),
      hitTotal: hits.length, hits: cnt, placeLabels: placeDrawn
    };
  } catch (err) {
    failed = true;
    summary = { kind: kind, error: String(err && err.message || err) };
    if (window.console && console.error) console.error('export failed:', err);
  } finally {
    ctx = sCtx; cam = sCam; viewW = sViewW; viewH = sViewH; dpr = sDpr;
    VIEW_MODE = sMode; Object.assign(layers,sLayers);
    state.selected = sSel; state.clickPos = sClick;
    EXPORT_ACTIVE = false; EXPORT_KIND = null;
    placed = []; hits = []; placeDrawn = 0; dirty = true; ensureFrame();
  }
  if (failed) return { canvas: null, summary: summary };
  return { canvas: off, summary: summary };
}
var exportBusy = false, exportUrl = null, exportTimer = 0;
function shotStopTimer() { if (exportTimer) { clearInterval(exportTimer); exportTimer = 0; } }
function shotSetStage(text, pct, indeterminate) {
  var st = $('shotStage'), bar = $('shotBar'), fill = $('shotBarFill');
  if (st) st.textContent = text || '';
  if (!bar) return;
  bar.classList.toggle('indeterminate', !!indeterminate);
  if (fill && pct != null) fill.style.width = Math.max(0, Math.min(100, pct)) + '%';
}
function closeShotModal() {
  var m = $('shotModal');
  if (m) m.classList.add('hidden');
  if (exportUrl) { try { URL.revokeObjectURL(exportUrl); } catch (e) {} exportUrl = null; }
  shotStopTimer();
  exportBusy = false;
  ['shotFlow', 'shotFlowTele', 'shotCombo'].forEach(function (id) { var b = $(id); if (b) b.disabled = false; });
}
function exportFail(err) {
  shotStopTimer();
  var e = $('shotErr');
  var msg = String(err && err.message || err || '未知错误');
  if (e) { e.textContent = '导出失败：' + msg; e.classList.remove('hidden'); }
  shotSetStage('导出失败', 0, false);
  exportBusy = false;
  if (window.console && console.error) console.error('export failed:', err);
}
function exportMapPng(kind) {
  if (EXPORT_ACTIVE || exportBusy) return;
  exportBusy = true;
  var isFlow = kind === 'flow', isTele = kind === 'flowtele';
  var title = isFlow ? tr('导出整图 PNG：战斗', 'Export full PNG: Combat view') : (isTele ? tr('导出整图 PNG：战斗 + 传送机', 'Export full PNG: Combat + Teleporters') : tr('导出整图 PNG：宝藏 + 材料', 'Export full PNG: Treasure + Materials'));
  var base = isFlow ? 'redcloud-flow' : (isTele ? 'redcloud-flow-tele' : 'redcloud-treasure-mats');
  ['shotFlow', 'shotFlowTele', 'shotCombo'].forEach(function (id) { var b = $(id); if (b) b.disabled = true; });
  var modal = $('shotModal');
  if (modal) modal.classList.remove('hidden');
  if ($('shotTitle')) $('shotTitle').textContent = title;
  if ($('shotMeta')) $('shotMeta').textContent = '';
  if ($('shotResult')) $('shotResult').classList.add('hidden');
  if ($('shotErr')) $('shotErr').classList.add('hidden');
  shotSetStage('① 准备离屏画布（' + WIDTH + '×' + HEIGHT + '）…', 6, false);
  var tStart = Date.now(), off = null, summary = null, encBase = '';
  function finish(blob, url) {
    shotStopTimer();
    try {
      if (!url && blob) { try { url = URL.createObjectURL(blob); } catch (e) {} }
      if (!url) { exportFail('无法编码 PNG'); return; }
      if (!$('shotModal') || $('shotModal').classList.contains('hidden')) {
        try { if (blob) URL.revokeObjectURL(url); } catch (e) {}
        exportBusy = false; return;
      }
      exportUrl = url;
      var fname = base + '-' + stampNow() + '.png';
      var sizeTxt = blob && blob.size ? (blob.size / 1048576).toFixed(2) + ' MB' : '未知大小';
      var secs = ((Date.now() - tStart) / 1000).toFixed(1) + ' 秒';
      var hits = summary && summary.hits || {};
      var parts = [];
      if (hits['boss:circle']) parts.push('遭遇标记 ' + hits['boss:circle'] + ' 处');
      if(hits['region:rect'])parts.push('分区标签 '+hits['region:rect']+' 处');
      if (summary && summary.placeLabels) parts.push('地名 ' + summary.placeLabels + ' 处');
      if (kind === 'flowtele') parts.push('传送机对 ' + ((RT && RT.pairs) ? RT.pairs.length : 0) + ' 组');
      if (hits['chest:circle']) parts.push('宝箱 ' + hits['chest:circle'] + ' 个（文字标注 ' + (hits['chest:rect'] || 0) + ' 处）');
      if (hits['stand:circle']) parts.push('盔甲架 ' + hits['stand:circle'] + ' 个');
      if (hits['secret:circle']) parts.push('隐藏要素 ' + hits['secret:circle'] + ' 处');
      if (hits['ember:circle']) parts.push('余烬 ' + hits['ember:circle'] + ' 个');
      if ($('shotSave')) { $('shotSave').href = url; $('shotSave').setAttribute('download', fname); }
      if ($('shotOpen')) $('shotOpen').href = url;
      if ($('shotMeta')) {
        $('shotMeta').textContent = fname + '\n' + off.width + '×' + off.height + ' 像素 · ' + sizeTxt + ' · 用时 ' + secs +
          (parts.length ? ('\n已绘制：' + parts.join('、')) : '');
      }
      shotSetStage('③ 完成，请点下方「保存 PNG」开始下载', 100, false);
      if ($('shotResult')) $('shotResult').classList.remove('hidden');
      // never auto-download: only the user's own click on 「保存 PNG」 starts the save
      exportBusy = false;
    } catch (err) { exportFail(err); }
  }
  // yield to the browser between stages so the modal and progress bar actually paint
  setTimeout(function () {
    shotSetStage('② 正在绘制整图（Boss / 地名 / 宝箱等）…', 30, true);
    setTimeout(function () {
      var res;
      try { res = renderExportCanvas(kind); } catch (e) { exportFail(e); return; }
      if (!res || !res.canvas) { exportFail(res && res.summary && res.summary.error || '绘制失败'); return; }
      off = res.canvas; summary = res.summary;
      var encStart = Date.now();
      encBase = '③ 正在编码 PNG（已绘制 ' + (summary && summary.hitTotal != null ? summary.hitTotal + ' 个标记' : '整图') + '，整图约需 7–10 秒；已用 ';
      shotSetStage(encBase + '0.0 秒）…', 78, true);
      shotStopTimer();
      exportTimer = setInterval(function () {
        if (!$('shotModal') || $('shotModal').classList.contains('hidden')) { shotStopTimer(); return; }
        shotSetStage(encBase + ((Date.now() - encStart) / 1000).toFixed(1) + ' 秒）…', 78, true);
      }, 400);
      setTimeout(function () {
        if (!off.toBlob) {
          try { finish(null, off.toDataURL('image/png')); } catch (e2) { exportFail(e2); }
          return;
        }
        try {
          off.toBlob(function (blob) {
            if (!blob) { exportFail('PNG 编码失败（浏览器可能内存不足）'); return; }
            finish(blob);
          }, 'image/png');
        } catch (e) { exportFail(e); }
      }, 70);
    }, 70);
  }, 70);
}

// ------------------------------------------------------------------ debug handle (read state for local verification)
window.__guide = {
  cam: cam, state: state, layers: layers,
  getCurrentVer: function () { return CURRENT_VER; },
  getVariants: function () { return Object.keys(VARIANT_MAP); },
  getLang: function () { return LANG; },
  T: T,
  getExploration: function () { return { full: fog.full, count: fog.count, painted: fog.painted, spoilers: spoilers, pairs: RT.pairs.length, bosses: BOSS.bosses.length }; },
  isRevealed: function (x, y) { return fog.visible(x, y); },
  getImportedMap: function () { return fog.importedMap; },
  flyTo: flyTo, zoomAt: zoomAt, fitAll: fitAll,
  getHits: function () { return hits; },
  basemapReady: function () { return !!(basemap.complete && basemap.naturalWidth); },
  getChestById: function (id) { return chestById.get(id); },
  getStandById: function (id) { for (var i = 0; i < stands.length; i++) if (stands[i]._id === id) return stands[i]; return null; },
  getView: function () { return { w: viewW, h: viewH, minZoom: minZoom, stage: stageEl.getBoundingClientRect() }; },
  getPlaceLayout: function () { return placeLayout || buildPlaceLayout(); },
  getPlaceAlpha: function () { return placeAlpha; },
  getExportSummary: function (kind) { var r = renderExportCanvas(kind || 'flow'); return r ? r.summary : null; },
  _renderExportCanvas: renderExportCanvas,
  exportPreview: function (kind, w, crop) {
    var r = renderExportCanvas(kind || 'flow');
    if (!r || !r.canvas) return r ? r.summary : null;
    var c = r.canvas, sx0 = 0, sy0 = 0, cw0 = c.width, ch0 = c.height;
    if (crop && crop.length === 4) { sx0 = crop[0]; sy0 = crop[1]; cw0 = crop[2]; ch0 = crop[3]; }
    var sw = w || 560, sh = Math.max(1, Math.round(ch0 * sw / cw0));
    var t = document.createElement('canvas'); t.width = sw; t.height = sh;
    var tctx = t.getContext('2d');
    tctx.imageSmoothingEnabled = true;
    tctx.drawImage(c, sx0, sy0, cw0, ch0, 0, 0, sw, sh);
    return { summary: r.summary, preview: t.toDataURL('image/jpeg', 0.55) };
  }
};

// ------------------------------------------------------------------ version selector
function setupVersionUI() {
  var sel = $('worldVer');
  if (!sel) return;
  function verOf(title, fallback) {
    var m = /(\d+\.\d+\.\d+)/.exec(title || '');
    return m ? m[1] : fallback;
  }
  var opts = [{ v: BASE_VER, label: '地图 ' + verOf(window.GUIDE_WORLD && window.GUIDE_WORLD.title, BASE_VER) }];
  for (var k in VARIANT_MAP) {
    if (!Object.prototype.hasOwnProperty.call(VARIANT_MAP, k)) continue;
    var V = VARIANT_MAP[k];
    opts.push({ v: k, label: '地图 ' + verOf((V.world && V.world.title) || V.label, k) });
  }
  opts.sort(function (a, b) { return a.v < b.v ? -1 : a.v > b.v ? 1 : 0; });
  var html = '';
  for (var i = 0; i < opts.length; i++) {
    html += '<option value="' + esc(opts[i].v) + '">' + esc(opts[i].label) + '</option>';
  }
  sel.innerHTML = html;
  sel.value = CURRENT_VER;
  sel.addEventListener('change', function () {
    var v = sel.value;
    if (v === CURRENT_VER) return;
    var stored = false;
    try { localStorage.setItem(VER_KEY, v); stored = true; } catch (e) {}
    try {
      var u = new URL(location.href);
      if (stored) {
        if (u.searchParams.has('ver')) { u.searchParams.delete('ver'); location.href = u.toString(); return; }
      } else {
        u.searchParams.set('ver', v);
        location.href = u.toString();
        return;
      }
    } catch (e2) {}
    location.reload();
  });
}

// ------------------------------------------------------------------ language toggle
function setupLangUI() {
  var btn = $('langBtn');
  if (!btn) return;
  btn.textContent = IS_EN ? 'ZH' : 'EN';
  var tip = IS_EN ? 'Switch to Chinese (best-effort translation)' : '切换到全英文版';
  btn.title = tip;
  btn.setAttribute('aria-label', tip);
  btn.addEventListener('click', function () {
    var next = IS_EN ? 'zh' : 'en';
    var stored = false;
    try { localStorage.setItem(LANG_KEY, next); stored = true; } catch (e) {}
    try {
      var u = new URL(location.href);
      if (next === 'en' || !stored) u.searchParams.set('lang', next);
      else u.searchParams.delete('lang');
      location.href = u.toString();
      return;
    } catch (e2) {}
    location.reload();
  });
}

function localizeCompactPhaseButtons() {
  if (!IS_EN) return;
  var labels = { all: ['All', 'All'], PreHardmode: ['Pre', 'Pre-Hardmode'], Hardmode: ['Hard', 'Hardmode'], SuperHardmode: ['Super', 'Super Hardmode'] };
  document.querySelectorAll('#phaseBtns [data-phase]').forEach(function (b) {
    var pair = labels[b.dataset.phase];
    if (!pair) return;
    for (var n = b.childNodes.length - 1; n >= 0; n--) {
      if (b.childNodes[n].nodeType === 3 && b.childNodes[n].nodeValue.trim()) {
        b.childNodes[n].nodeValue = pair[0];
        break;
      }
    }
    b.setAttribute('aria-label', pair[1]);
  });
}

// ------------------------------------------------------------------ init
refreshVisibleData();
translateStaticDom();
localizeCompactPhaseButtons();
setupLangUI();
$('worldTitle').textContent = tr('红云物语', 'The Story of Red Cloud');
$('worldSub').textContent = tr('测试版攻略地图', 'Adventure guide') + '  ·  ' + CURRENT_VER;
document.title = T((W.title || 'The Story of Red Cloud') + ' · 攻略地图');
setupVersionUI();
sizeMini();
buildLayerPanel();
bindEvents();
resize();
applyHashOrFit();
if (location.hash) { try { history.replaceState(null, '', location.pathname + location.search); } catch (e) {} }
if (!fog.full) showSpoilerHint();
dirty = true;
ensureFrame();

})();
