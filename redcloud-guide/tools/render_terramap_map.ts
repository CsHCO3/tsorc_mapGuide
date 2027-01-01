import './terramap_shim.mjs';
import fs from 'node:fs';
import zlib from 'node:zlib';
import os from 'node:os';
import path from 'node:path';
import { DataStream } from './terramap/DataStream.ts';
import { readWorldFile } from './terramap/WorldLoader.ts';
import { getTileColorRaw } from './terramap/lib/mapRenderer.ts';

const LOGPATH = path.join(os.tmpdir(), 'redcloud-render_log.txt');
function log(m) {
  fs.appendFileSync(LOGPATH, String(m) + '\n');
}
try { fs.unlinkSync(LOGPATH); } catch (e) {}

const wldPath = process.argv[2];
const outPath = process.argv[3];
log('start ' + wldPath);

const buf = fs.readFileSync(wldPath);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const ds = new DataStream(ab);
ds.endianness = DataStream.LITTLE_ENDIAN;
const world = {};
readWorldFile(ds, world);
log('world: ' + world.name + ' ' + world.width + 'x' + world.height + ' version ' + world.version + ' remixWorld ' + world.remixWorld);
log('layers: surfaceY ' + world.worldSurfaceY + ' rockLayerY ' + world.rockLayerY + ' hellLayerY ' + world.hellLayerY);
log('chests ' + (world.chests || []).length + ' npcs ' + (world.npcs || []).length + ' signs ' + (world.signs || []).length);

const msg = (globalThis.__msgs || []).find((m) => m && m.tileData);
if (!msg) { log('ERROR: no tileData message'); process.exit(2); }
const td = msg.tileData;
world.rawTypes = new Uint16Array(td.types);
world.rawWallTypes = new Uint16Array(td.wallTypes);
world.rawTextureU = new Int16Array(td.textureU);
world.rawTextureV = new Int16Array(td.textureV);
world.rawTileColors = new Uint8Array(td.tileColors);
world.rawWallColors = new Uint8Array(td.wallColors);
world.rawLiquidAmounts = new Uint8Array(td.liquidAmounts);
world.rawFlags1 = new Uint8Array(td.flags1);
world.rawFlags2 = new Uint8Array(td.flags2);
world.rawFlags3 = new Uint8Array(td.flags3);
log('tileData attached: ' + td.count + ' cells; solid ' + td.solidCount);
const W = world.width, H = world.height;
const out = Buffer.alloc(W * H * 3);
const t0 = Date.now();
for (let x = 0; x < W; x++) {
  for (let y = 0; y < H; y++) {
    const c = getTileColorRaw(y, x * H + y, world);
    const q = (y * W + x) * 3;
    out[q] = c.r; out[q + 1] = c.g; out[q + 2] = c.b;
  }
  if (x % 1000 === 0) log('  x=' + x + ' ' + ((Date.now() - t0) / 1000).toFixed(1) + 's');
}
log('pixels done in ' + ((Date.now() - t0) / 1000).toFixed(1) + 's');

function crc32(buf) {
  let table = crc32.table;
  if (!table) {
    table = crc32.table = new Int32Array(256);
    for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1); table[n] = c; }
  }
  let crc = -1;
  for (let i = 0; i < buf.length; i++) crc = (crc >>> 8) ^ table[(crc ^ buf[i]) & 0xFF];
  return (crc ^ -1) >>> 0;
}
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type, 'ascii'), data]);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td));
  return Buffer.concat([len, td, crc]);
}
const stride = W * 3 + 1;
const raw = Buffer.alloc(H * stride);
for (let y = 0; y < H; y++) {
  out.copy(raw, y * stride + 1, y * W * 3, (y + 1) * W * 3);
}
const ihdr = Buffer.alloc(13);
ihdr.writeUInt32BE(W, 0); ihdr.writeUInt32BE(H, 4);
ihdr[8] = 8; ihdr[9] = 2;
const png = Buffer.concat([
  Buffer.from([0x89,0x50,0x4E,0x47,0x0D,0x0A,0x1A,0x0A]),
  chunk('IHDR', ihdr),
  chunk('IDAT', zlib.deflateSync(raw, { level: 9 })),
  chunk('IEND', Buffer.alloc(0)),
]);
fs.writeFileSync(outPath, png);
log('saved ' + outPath + ' ' + png.length + ' bytes');