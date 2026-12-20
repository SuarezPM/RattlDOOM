# Porting notes

## Frame pixels (RL-T008, from oracle/palette_map.json)

The oracle BMP pixel for palette index `i` is `(B, G, R) = (gammatable[0][b] & ~3, gammatable[0][g] & ~3, gammatable[0][r] & ~3)` where
`(r, g, b) = PLAYPAL[p][i]` and `p` is the palette active for that frame (Chocolate Doom `src/i_video.c:849-851`, `usegamma = 0`).
All 9,824 (frame, index) pairs of the 70 oracle frames are explained; the map is a function. The port must reproduce
`I_SetPalette`'s `& ~3`, not plain PLAYPAL.

## Frame ↔ tic alignment

Trace frame record *k* (k = 1..70) is BMP *k* and is drawn after gametic *k + 1* (oracle/alignment.json).

## DEHACKED (RL-T009 finding)

`freedoom1.wad` carries a `DEHACKED` lump (copy: oracle/freedoom1.deh) with `Frame` blocks for states 47, 48 (`Duration`
4 and 3: the super shotgun flash) and 185, 419, 685, 687, 689 (`Sprite subnumber = 32773`, full-bright frames), plus a BEX
`[STRINGS]` section (325 entries) and `Cheat`/`Sprite` blocks. Chocolate Doom applies it at start-up, so the runtime state
table differs from `info.c` in 7 states. **The port must load and apply the IWAD's DEHACKED lump** (at least `Frame`
fields and `[STRINGS]`), or the oracle hash cannot match. `tools/deh.py` is the executable specification; the test
checks `info.c` + DEHACKED = the instrumented runtime dump, state by state.
