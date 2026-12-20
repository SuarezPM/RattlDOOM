# Rattloom

A port of Chocolate Doom 3.1.1 to [Rattle](https://github.com/anthropics/rattle), checked frame-for-frame against
the native build with Anthropic's own oracle (`rattle/x86-model/x86-examples/doom`): 70 frames of Freedoom's demo,
SHA-256 `fe6663a5…bcf8`, exit status 255.

**Not affiliated with or endorsed by id Software, ZeniMax, Bethesda or Microsoft. DOOM is a trademark of its owners.**
No game data is included; tests use Freedoom.

| Tier | Meaning | Status |
|---|---|---|
| 0 | Unproved O3 build reproduces the 70-frame hash natively | not yet |
| 1 | Safety verdict (no panics/UB) for the ported crates | not yet |
| 2 | Functional contracts on the core crates (fixed point, random, WAD) | not yet |
| 3 | Same hash under the x86 model (`x86-run`) | not yet |

License: GPL-2.0-or-later (see LICENSE, NOTICE).
