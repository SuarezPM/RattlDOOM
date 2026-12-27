// node check.mjs OUT RATTLIVE WAD: plays the four demos of the WAD with the page's program and with the native one, and compares every byte that they write.
import { readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { brotliDecompressSync, gunzipSync } from 'node:zlib';
import { resolve } from 'node:path';
const [out, live, wadpath] = process.argv.slice(2).map((p) => resolve(p)), { open } = await import(`${out}/engine.js`);
const packed = (name) => { const a = brotliDecompressSync(readFileSync(`${out}/packed/${name}.br`)); if (!a.equals(gunzipSync(readFileSync(`${out}/packed/${name}.gz`)))) throw new Error(`two different ${name}`); return a; };
const wad = readFileSync(wadpath), about = JSON.parse(readFileSync(`${out}/game.json`)), game = new WebAssembly.Module(packed('game.wasm'));
if (!wad.equals(packed('freedoom1.wad'))) throw new Error("the page's WAD is another one");
let bad = 0;
for (let n = wad.readUInt32LE(4), at = wad.readUInt32LE(8); n--; at += 16) {
  const name = wad.toString('latin1', at + 8, at + 16).replace(/\0.*/, '');
  if (!/^DEMO\d$/.test(name)) continue;
  const demo = wad.subarray(wad.readUInt32LE(at), wad.readUInt32LE(at) + wad.readUInt32LE(at + 4)), hash = createHash('sha256'); let from = 0, bytes = 0;
  const it = open(game, about, { args: ['rattlive', 'freedoom1.wad'], store: new Map([['freedoom1.wad', new Uint8Array(wad)]]),
    read(most) { const part = demo.subarray(from, from + most); from += part.length; return part; }, write(stream, part) { if (stream === 1) { hash.update(part); bytes += part.length; } } });
  while (it.run()) await new Promise((r) => setTimeout(r, 1));
  const native = spawnSync(live, [wadpath], { input: demo, maxBuffer: 2 ** 30 }).stdout, same = native.length === bytes && createHash('sha256').update(native).digest('hex') === hash.digest('hex');
  bad += !same;
  console.log(`${name}: ${bytes / 64768} frames, ${same ? 'the same bytes' : 'DIFFERENT'}`);
}
process.exit(bad ? 1 : 0);
