# RattlDOOM in a browser

`tools/web/build.sh OUT` makes the page, and `python3 tools/web/serve.py OUT` serves it at http://localhost:8791. `vercel deploy` takes OUT as it is. A visit downloads about 8 MB, most of it Freedoom. The page starts at the title, as on Linux.

The game is the proved Linux program `//live:rattlive`, not built again: [openrattle-base/explorer](https://github.com/openrattle-base/explorer) translates its machine code to WebAssembly, with [`translator.patch`](translator.patch) for the older vector moves, the jumps of Rattle's quick back end, and files. **The proofs are about the Linux program. The translation is tested, not proved.**

| File | What it does |
|---|---|
| `page.js` | window, keys, touch, clock and saved games: what `tools/live/shim.c` does on Linux |
| `sound.c`, `stub/`, `worklet.js` | the sound card, `tools/live/audio.h` as it is, on the browser's audio thread |
| `vercel.json`, `serve.py` | how the page is served: the two large files go out compressed with Brotli, or gzip |
| `make.mjs` | translates once, when the page is built |
| `GPL-3.txt` | the licence of the page as a whole, since the game (GPL-2.0-or-later) goes with Apache-2.0 code |
| `check.mjs` | plays the WAD's four demos with both programs and compares every byte (a minute and a half) |

Checked on 27 December 2026: the four demos, 23 380 frames, give the bytes of the Linux program in Node 22, Chromium 159, Firefox 162 and WebKit 27.2. The sound is equal, sample by sample, to `audio.h` compiled for Linux with the same `stub/math.h`, on the first 1 400 tics of each demo. With the C library's mathematics it differs by up to 0.035 of full scale in two of the four.

Not checked: Safari itself, its sound, and any phone. X fires like Ctrl, since browsers keep Ctrl+W for themselves. Saved games stay in the browser.
