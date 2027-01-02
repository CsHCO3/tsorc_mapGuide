// Exploration for the 1.7.11 map. Coordinates are in world tiles. A single mask
// covers the map, minimap, exports, hit tests and game data made available to search.
(function () {
'use strict';

function translateAtlas(atlas, source, places, english) {
  const key = p => p.k + '/' + p.x + '/' + p.y;
  const overrides = new Map(atlas.encounters.map(e => [key(e), e]));
  const lookup = new Map(source.map(e => [key(e), e]));
  const label = e => english ? e.en : e.zh;
  function decorate(base, override) {
    if (!override) return base;
    const b = Object.assign({}, base, override);
    if (b.keyOverride) b.k = b.keyOverride;
    b.n = label(b);
    b.nEn = b.en;
    if (english) {
      b.note = b.noteEn || '';
      b.special = b.special ? 'Primeval World' : '';
      // Shared story titles have their own English text. Chinese community
      // nicknames and their search aliases belong only to the Chinese UI.
      b.epithet = b.epithetEn || '';
      b.epithetSource = '';
    } else if (b.epithetAliases) {
      b.aliases = b.aliases.concat(b.epithetAliases);
    }
    if (b.drops) b.drops = b.drops.map(d => Object.assign({}, d, {
      src: b.fullDrops && b.fullDrops.length === 1 ? b.n : d.src,
      srcEn: b.fullDrops && b.fullDrops.length === 1 ? b.en : d.srcEn
    }));
    b.fullDrops = (b.fullDrops || []).map(group => {
      const g = Object.assign({}, group);
      g.drops = (group.drops || []).map(d => {
        const replacement = atlas.items[d.item];
        if (!replacement) return d;
        return Object.assign({}, d, replacement, {
          aliases: (d.aliases || []).concat(replacement.aliases)
        });
      });
      if (b.fullDrops.length === 1 && b.role !== 'summon') {
        g.zh = b.zh;
        g.en = b.en;
        g.cat = b.route ? 'boss' : b.role;
        if (g.bags) g.bags = g.bags.map(bag => Object.assign({}, bag, {
          zh: '宝藏袋（' + b.zh + '）', en: 'Treasure Bag (' + b.en + ')'
        }));
      }
      // Keep vanilla item names, such as Plantera Mask, as shown by the game.
      if (b.k === 'Plantera' && g.notes) {
        g.notes = g.notes.map(n => n.includes('CrestOfLife') ? (english
          ? 'BossBagEdits.cs replaces the vanilla bag contents. The Verdurous Monarch is optional, so this bag has no CrestOfLife.'
          : 'BossBagEdits.cs 重写了原版宝藏袋。苍翠君王是可选首领，袋内没有 CrestOfLife。') : n);
      }
      if (b.k === 'Death' || b.k === 'TrueDeath') {
        // A single shared bag, but the two forms have different conditions and eras.
        g.id = b.k;
        g.era = b.era;
        g.bags = group.bags;
        g.notes = [];
        g.aliases = (g.aliases || []).filter(a => !/true|absolute|绝对/i.test(a));
      }
      return g;
    });
    return b;
  }
  const pins = source.map(b => decorate(b, overrides.get(key(b))));
  atlas.encounters.filter(e => !lookup.has(key(e)) && e.sh).forEach(e => {
    const base = e.copyFrom ? lookup.get(key(Object.assign({ k: e.k }, e.copyFrom))) : {};
    pins.push(decorate(base, e));
  });
  const locations = places.concat(atlas.places.filter(p => p.extra)).map(p => {
    const replacement = atlas.places.find(a => a.x === p.x && a.y === p.y);
    const t = Object.assign({}, p, replacement);
    t.aliases = [p.zh, p.en, t.zh, t.en, t.legacy || ''];
    // The original layout measures and draws the zh field.
    if (english) t.zh = t.en;
    return t;
  });
  const regions = atlas.regions.map(r => Object.assign({}, r, {
    keys: [r.keys, r.name, r.en].join(' '),
    name: english ? r.en : r.name, short: english ? r.en.split(' & ')[0] : r.short,
    desc: english ? r.tipEn : r.desc, again: english ? '' : r.again
  }));
  // Don't expose the golem's second encounter through aliases, notes, or drop tables.
  function encounters(spoilers) {
    return pins.filter(b => spoilers || !b.secret).map(b => {
      if (!spoilers && b.cover) {
        const { k, x, y, r, c, s, sh, era, role, route } = b;
        return Object.assign({ k, x, y, r, c, s, sh, era, role, route,
          n: label(b.cover), nEn: b.cover.en, star: b.star }, b.cover);
      }
      return b;
    });
  }
  return { regions, locations, encounters, ordered: atlas.order.map(id => regions[id]) };
}

function mapError(code, extra) {
  const err = new Error(code);
  err.code = code;
  if (extra) Object.assign(err, extra);
  return err;
}

function makeMaskBits(meta) {
  const bits = new Uint8Array(Math.ceil(meta.cols * meta.rows / 8));
  for (let i = 0; i < meta.runs.length; i++) {
    const run = meta.runs[i], base = run[0] * meta.cols + run[1];
    for (let j = 0; j < run[2]; j++) {
      const idx = base + j;
      bits[idx >> 3] |= 1 << (idx & 7);
    }
  }
  return bits;
}

function maskHas(mask, x, y) {
  const gx = Math.floor(x / mask.cell), gy = Math.floor(y / mask.cell);
  if (gx < 0 || gy < 0 || gx >= mask.cols || gy >= mask.rows) return false;
  const idx = gy * mask.cols + gx;
  return !!(mask.bits[idx >> 3] & (1 << (idx & 7)));
}

function prepareMask(meta) {
  const cols = Math.ceil(meta.width / meta.cell), rows = Math.ceil(meta.height / meta.cell);
  const out = {
    fileName: meta.fileName || '',
    worldName: meta.worldName || '',
    worldId: meta.worldId || 0,
    width: meta.width, height: meta.height,
    cell: meta.cell, cols, rows,
    runs: meta.runs,
    revealedTiles: meta.revealedTiles || 0,
    totalTiles: meta.totalTiles || accessibleArea(meta.width, meta.height).total
  };
  out.percent = out.totalTiles ? Math.round(out.revealedTiles * 10000 / out.totalTiles) / 100 : 0;
  out.bits = makeMaskBits(out);
  return out;
}

function buildMaskRuns(revealed, width, height) {
  const LIMIT = 6000;
  for (const cell of [1, 2, 4, 8, 16]) {
    const cols = Math.ceil(width / cell), rows = Math.ceil(height / cell);
    const runs = [];
    let overflow = false;
    for (let cy = 0; cy < rows && !overflow; cy++) {
      const y0 = cy * cell, y1 = Math.min(height, y0 + cell);
      let start = -1;
      for (let cx = 0; cx < cols; cx++) {
        const x0 = cx * cell, x1 = Math.min(width, x0 + cell);
        let on = false;
        if (cell === 1) on = revealed[y0 * width + cx] !== 0;
        else {
          for (let y = y0; y < y1 && !on; y++) {
            const row = y * width;
            for (let x = x0; x < x1; x++) if (revealed[row + x]) { on = true; break; }
          }
        }
        if (on) { if (start < 0) start = cx; }
        else if (start >= 0) {
          runs.push([cy, start, cx - start]);
          start = -1;
          if (runs.length > LIMIT) { overflow = true; break; }
        }
      }
      if (!overflow && start >= 0) {
        runs.push([cy, start, cols - start]);
        if (runs.length > LIMIT) overflow = true;
      }
    }
    if (!overflow) return { cell, runs };
    if (cell === 16) throw mapError('too_complex');
  }
  throw mapError('too_complex');
}

function read7BitInt(bytes, pos) {
  let value = 0, shift = 0, b;
  do {
    if (pos >= bytes.length || shift > 28) throw mapError('truncated');
    b = bytes[pos++];
    value |= (b & 127) << shift;
    shift += 7;
  } while (b & 128);
  return { value, pos };
}

function countSetBits(bytes, offset, bits) {
  let n = 0;
  for (let i = 0; i < bits; i++) {
    if (bytes[offset + (i >> 3)] & (1 << (i & 7))) n++;
  }
  return n;
}

// Terraria worlds have a fixed 40-tile unreachable border on every side between the
// visible world border and the true world edge. Coverage percentages only count the
// accessible inner area (e.g. 8320 x 2320 for a large world), not that outer ring.
const MAP_BORDER = 40;
function accessibleArea(width, height) {
  const bx = Math.min(MAP_BORDER, Math.floor(width / 4));
  const by = Math.min(MAP_BORDER, Math.floor(height / 4));
  const x0 = bx, y0 = by, x1 = width - bx, y1 = height - by;
  return { x0, y0, x1, y1, total: Math.max(0, x1 - x0) * Math.max(0, y1 - y0) };
}
function countAccessibleRevealed(revealed, width, height) {
  const area = accessibleArea(width, height);
  let n = 0;
  for (let y = area.y0; y < area.y1; y++) {
    const row = y * width;
    for (let x = area.x0; x < area.x1; x++) if (revealed[row + x]) n++;
  }
  return n;
}
function countRunsAccessible(runs, cell, width, height) {
  const area = accessibleArea(width, height);
  let n = 0;
  for (let i = 0; i < runs.length; i++) {
    const run = runs[i];
    const y0 = Math.max(area.y0, run[0] * cell), y1 = Math.min(area.y1, (run[0] + 1) * cell);
    if (y1 <= y0) continue;
    const x0 = Math.max(area.x0, run[1] * cell), x1 = Math.min(area.x1, (run[1] + run[2]) * cell);
    if (x1 > x0) n += (x1 - x0) * (y1 - y0);
  }
  return n;
}

async function parseTerrariaMap(buffer, expectedWidth, expectedHeight) {
  const bytes = new Uint8Array(buffer);
  const view = new DataView(buffer);
  if (bytes.length < 32) throw mapError('truncated');
  if (bytes[4] !== 0x72 || bytes[5] !== 0x65 || bytes[6] !== 0x6c || bytes[7] !== 0x6f ||
      bytes[8] !== 0x67 || bytes[9] !== 0x69 || bytes[10] !== 0x63) throw mapError('magic');
  if (bytes[11] !== 1) throw mapError('kind');
  let pos = 24;
  const nameField = read7BitInt(bytes, pos);
  pos = nameField.pos;
  const nameLen = nameField.value;
  if (nameLen < 0 || pos + nameLen + 12 > bytes.length) throw mapError('truncated');
  const worldName = new TextDecoder('utf-8').decode(bytes.subarray(pos, pos + nameLen));
  pos += nameLen;
  const worldId = view.getInt32(pos, true); pos += 4;
  const dimA = view.getInt32(pos, true); pos += 4;
  const dimB = view.getInt32(pos, true); pos += 4;
  let width, height;
  if (dimA === expectedWidth && dimB === expectedHeight) { width = dimA; height = dimB; }
  else if (dimA === expectedHeight && dimB === expectedWidth) { width = dimB; height = dimA; }
  else throw mapError('size', { width: dimB, height: dimA });
  if (pos + 12 > bytes.length) throw mapError('truncated');
  const tileCount = view.getInt16(pos, true); pos += 2;
  const wallCount = view.getInt16(pos, true); pos += 2;
  pos += 8; // liquids, sky, dirt and rock shade counts
  if (tileCount <= 0 || wallCount <= 0 || tileCount > 4096 || wallCount > 4096) throw mapError('format');
  const tileBytes = Math.ceil(tileCount / 8), wallBytes = Math.ceil(wallCount / 8);
  if (pos + tileBytes + wallBytes > bytes.length) throw mapError('truncated');
  const tileMulti = countSetBits(bytes, pos, tileCount);
  pos += tileBytes;
  const wallMulti = countSetBits(bytes, pos, wallCount);
  pos += wallBytes;
  pos += tileMulti + wallMulti;
  if (pos >= bytes.length) throw mapError('truncated');
  if (typeof DecompressionStream !== 'function') throw mapError('inflate');
  let out;
  try {
    const stream = new Blob([bytes.subarray(pos)]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
    out = new Uint8Array(await new Response(stream).arrayBuffer());
  } catch (e) { throw mapError('inflate'); }
  const total = width * height;
  const revealed = new Uint8Array(total);
  let ip = 0, at = 0, known = 0;
  while (at < total) {
    if (ip >= out.length) throw mapError('truncated');
    const flags = out[ip++];
    const cls = (flags >> 1) & 7;
    if (flags & 1) ip++;
    if (cls === 1 || cls === 2 || cls === 7) ip += (flags & 16) ? 2 : 1;
    if (flags & 32) ip++;
    let rle = 1;
    if (flags & 128) {
      if (ip + 1 >= out.length) throw mapError('truncated');
      rle = (out[ip] | (out[ip + 1] << 8)) + 1; ip += 2;
    } else if (flags & 64) {
      if (ip >= out.length) throw mapError('truncated');
      rle = out[ip++] + 1;
    }
    if (rle > 1 && (flags & 32) && cls !== 0) ip += rle - 1;
    if (ip > out.length) throw mapError('truncated');
    if (at + rle > total) throw mapError('tiles');
    if (cls !== 0) {
      revealed.fill(1, at, at + rle);
      known += rle;
    }
    at += rle;
  }
  if (!known) throw mapError('empty');
  const grid = buildMaskRuns(revealed, width, height);
  const area = accessibleArea(width, height);
  return prepareMask({
    fileName: '', worldName, worldId, width, height,
    cell: grid.cell, runs: grid.runs,
    revealedTiles: countAccessibleRevealed(revealed, width, height),
    totalTiles: area.total
  });
}

function loadSavedMask(m, width, height) {
  if (!m || !Array.isArray(m.runs)) return null;
  const cell = m.cell | 0, w = m.width | 0, h = m.height | 0;
  if (w !== width || h !== height || [1, 2, 4, 8, 16].indexOf(cell) < 0) return null;
  const cols = Math.ceil(w / cell), rows = Math.ceil(h / cell);
  if (!m.runs.length || m.runs.length > 200000) return null;
  const runs = [];
  for (let i = 0; i < m.runs.length; i++) {
    const r = m.runs[i];
    if (!Array.isArray(r) || r.length !== 3) return null;
    const y = r[0], x = r[1], len = r[2];
    if (!Number.isInteger(y) || !Number.isInteger(x) || !Number.isInteger(len) ||
        y < 0 || y >= rows || x < 0 || x >= cols || len < 1 || x + len > cols) return null;
    runs.push([y, x, len]);
  }
  const area = accessibleArea(w, h);
  let revealedTiles = Math.max(0, m.revealedTiles | 0);
  let totalTiles = Math.max(0, m.totalTiles | 0);
  if (totalTiles !== area.total) {
    // Older saves stored the whole world (including the unreachable 40-tile border)
    // as the denominator; recompute their accessible coverage from the stored runs.
    revealedTiles = countRunsAccessible(runs, cell, w, h);
    totalTiles = area.total;
  }
  revealedTiles = Math.min(revealedTiles, totalTiles);
  return prepareMask({
    fileName: typeof m.fileName === 'string' ? m.fileName : '',
    worldName: typeof m.worldName === 'string' ? m.worldName : '',
    worldId: m.worldId | 0, width: w, height: h, cell, runs,
    revealedTiles, totalTiles
  });
}

function createExploration(regions, version, worldSize) {
  const storageKey = 'redcloud-exploration-v1-' + version;
  const test = document.createElement('canvas').getContext('2d');
  const worldWidth = (worldSize && worldSize.w) || 8400;
  const worldHeight = (worldSize && worldSize.h) || 2400;
  const history = [];
  let ids = new Set([0]), strokes = [], full = false, path, clipPath, active = null;
  let imported = null, importedIds = new Set();
  let saved = true;
  function updateImportedIds() {
    importedIds = new Set();
    if (!imported) return;
    for (let i = 0; i < regions.length; i++) {
      const r = regions[i];
      if (maskHas(imported, r.pin[0], r.pin[1])) importedIds.add(r.id);
    }
  }
  function countRevealed() {
    let n = ids.size;
    importedIds.forEach(id => { if (!ids.has(id)) n++; });
    return n;
  }
  // The two spoiler opt-ins (full map and hidden encounters) are session-only.
  // Loading an old link or entering either mode must not overwrite player progress.
  try {
    const data = JSON.parse(localStorage.getItem(storageKey));
    if (data && Array.isArray(data.ids) && Array.isArray(data.strokes)) {
      ids = new Set(data.ids.filter(id => Number.isInteger(id) && regions[id]));
      strokes = data.strokes.filter(s => Array.isArray(s) && s.length >= 3 && s.length % 2 === 1 &&
        s[0] > 0 && s[0] <= 1000 && s.every(v => Number.isFinite(v) && Math.abs(v) < 20000));
      if (data.mask) {
        imported = loadSavedMask(data.mask, worldWidth, worldHeight);
        if (imported) updateImportedIds();
      }
    }
  } catch (_) { saved = false; }
  function save() {
    try {
      const data = { ids: Array.from(ids), strokes };
      if (imported) {
        data.mask = {
          fileName: imported.fileName, worldName: imported.worldName, worldId: imported.worldId,
          width: imported.width, height: imported.height, cell: imported.cell,
          runs: imported.runs, revealedTiles: imported.revealedTiles, totalTiles: imported.totalTiles
        };
      }
      localStorage.setItem(storageKey, JSON.stringify(data));
      saved = true;
    } catch (_) { saved = false; }
  }
  function remember() {
    history.push({ ids: new Set(ids), strokes: strokes.slice(), full, imported, importedIds: new Set(importedIds) });
    if (history.length > 50) history.shift();
  }
  function polygon(points) {
    // Clockwise subpaths give the non-zero fill rule the union even where strokes overlap.
    const area = points.reduce((sum, p, i) => {
      const q = points[(i + 1) % points.length];
      return sum + p[0] * q[1] - q[0] * p[1];
    }, 0);
    const ps = area < 0 ? points.slice().reverse() : points;
    for (let j = 0; j < ps.length; j++) {
      if (j === 0) { path.moveTo(ps[j][0], ps[j][1]); clipPath.moveTo(ps[j][0], ps[j][1]); }
      else { path.lineTo(ps[j][0], ps[j][1]); clipPath.lineTo(ps[j][0], ps[j][1]); }
    }
    path.closePath();
    clipPath.closePath();
  }
  // A capsule per segment gives a continuous line even on fast pointer movements.
  function segment(stroke, i) {
    const r = stroke[0], x = stroke[i], y = stroke[i + 1];
    if (i === 1) {
      path.moveTo(x + r, y);
      path.arc(x, y, r, 0, 2 * Math.PI);
      clipPath.moveTo(x + r, y);
      clipPath.arc(x, y, r, 0, 2 * Math.PI);
    } else {
      const ax = stroke[i - 2], ay = stroke[i - 1];
      const a = Math.atan2(y - ay, x - ax) + Math.PI / 2;
      const sx = ax + r * Math.cos(a), sy = ay + r * Math.sin(a);
      path.moveTo(sx, sy);
      path.arc(ax, ay, r, a, a + Math.PI);
      path.arc(x, y, r, a + Math.PI, a + 2 * Math.PI);
      clipPath.moveTo(sx, sy);
      clipPath.arc(ax, ay, r, a, a + Math.PI);
      clipPath.arc(x, y, r, a + Math.PI, a + 2 * Math.PI);
    }
    path.closePath();
    clipPath.closePath();
  }
  function addRegion(r) {
    const rings = (r.enclaves && r.enclaves.length) ? [r.poly].concat(r.enclaves) : [r.poly];
    rings.forEach(polygon);
  }
  function rebuild() {
    path = new Path2D();
    clipPath = new Path2D();
    ids.forEach(id => addRegion(regions[id]));
    strokes.forEach(s => {
      for (let i = 1; i < s.length; i += 2) segment(s, i);
    });
    if (imported) {
      const cell = imported.cell, runs = imported.runs;
      for (let i = 0; i < runs.length; i++) {
        const run = runs[i];
        clipPath.rect(run[1] * cell, run[0] * cell, run[2] * cell, cell);
      }
    }
  }
  rebuild();
  function known(id) { return ids.has(id) || importedIds.has(id); }
  return {
    get full() { return full; },
    get count() { return countRevealed(); },
    get painted() { return strokes.length > 0; },
    get empty() { return !full && !ids.size && !strokes.length && !imported; },
    get canUndo() { return history.length > 0; },
    get saved() { return saved; },
    get drawing() { return active !== null; },
    get importedMap() {
      if (!imported) return null;
      return {
        fileName: imported.fileName, worldName: imported.worldName, worldId: imported.worldId,
        width: imported.width, height: imported.height, cell: imported.cell,
        runCount: imported.runs.length, revealedTiles: imported.revealedTiles,
        totalTiles: imported.totalTiles, percent: imported.percent,
        regions: importedIds.size
      };
    },
    get last() {
      const a = Array.from(ids);
      if (a.length && regions[a[a.length - 1]]) return regions[a[a.length - 1]];
      const b = Array.from(importedIds);
      if (b.length && regions[b[b.length - 1]]) return regions[b[b.length - 1]];
      return regions[0];
    },
    has(id) { return full || known(id); },
    visible(x, y) {
      if (full) return true;
      if (imported && maskHas(imported, x, y)) return true;
      return test.isPointInPath(path, x, y);
    },
    clip(ctx, x, y, scale) {
      if (full) return;
      const original = ctx.getTransform();
      ctx.translate(x, y);
      ctx.scale(scale, scale);
      ctx.clip(clipPath);
      ctx.setTransform(original);
    },
    reveal(id) {
      if (!regions[id] || full || known(id)) return;
      remember();
      ids.add(id);
      addRegion(regions[id]);
      save();
    },
    importMask(mask) {
      const m = mask && mask.bits && typeof mask.cell === 'number' && Array.isArray(mask.runs)
        ? mask : prepareMask(mask || {});
      if (m.width !== worldWidth || m.height !== worldHeight || [1, 2, 4, 8, 16].indexOf(m.cell) < 0) {
        throw mapError('size', { width: m.width, height: m.height });
      }
      if (!m.runs.length) throw mapError('empty');
      remember();
      full = false;
      ids = new Set();
      strokes = [];
      imported = m;
      updateImportedIds();
      rebuild();
      save();
      return { saved, count: countRevealed(), percent: m.percent, regions: importedIds.size };
    },
    toggleFull() {
      remember();
      full = !full;
    },
    reset(starter) {
      remember();
      full = false;
      ids = new Set(starter ? [0] : []);
      strokes = [];
      imported = null;
      importedIds = new Set();
      rebuild();
      save();
    },
    undo() {
      if (!history.length) return;
      const prev = history.pop();
      ids = prev.ids; strokes = prev.strokes; full = prev.full;
      imported = prev.imported; importedIds = prev.importedIds || new Set();
      rebuild();
      save();
    },
    begin(x, y, radius) {
      remember();
      active = [radius];
      this.extend(x, y);
    },
    extend(x, y) {
      if (!active) return;
      const n = active.length;
      if (n >= 3 && Math.hypot(active[n - 2] - x, active[n - 1] - y) < active[0] / 8) return;
      active.push(Math.round(x * 10) / 10, Math.round(y * 10) / 10);
      segment(active, n);
    },
    end() {
      if (!active) return;
      strokes.push(active);
      active = null;
      save();
    }
  };
}
window.RedCloudAtlas = { translateAtlas, createExploration, parseTerrariaMap };
})();
