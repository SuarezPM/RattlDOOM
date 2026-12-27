// make.mjs RATTLIVE TRANSLATOR OUT WAD_GZ_SIZE: the proved program as WebAssembly, once, so that the page doesn't have to.
import { readFileSync, writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
const [, , program, translator, out, wad] = process.argv;
const { translate } = await import(`${translator}/translate.js`), { wasm, ...about } = translate(new Uint8Array(readFileSync(program)));
writeFileSync(`${out}/game.wasm.gz`, gzipSync(wasm, { level: 9 }));
writeFileSync(`${out}/game.json`, JSON.stringify({ entry: about.entry, text: about.text, wad: +wad }));
console.log(`${about.functions} functions, ${about.instructions} instructions, ${wasm.length} bytes of WebAssembly`);
