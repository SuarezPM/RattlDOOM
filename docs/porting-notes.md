# Porting notes

## Frame pixels (RL-T008, from oracle/palette_map.json)

The oracle BMP pixel for palette index `i` is `(B, G, R) = (gammatable[0][b] & ~3, gammatable[0][g] & ~3, gammatable[0][r] & ~3)` where
`(r, g, b) = PLAYPAL[p][i]` and `p` is the palette active for that frame (Chocolate Doom `src/i_video.c:849-851`, `usegamma = 0`).
All 9,824 (frame, index) pairs of the 70 oracle frames are explained; the map is a function. The port must reproduce
`I_SetPalette`'s `& ~3`, not plain PLAYPAL.

## Frame ↔ tic alignment

Trace frame record *k* (k = 1..70) is BMP *k* and is drawn after gametic *k + 1* (oracle/alignment.json).
