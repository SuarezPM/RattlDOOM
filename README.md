# RattlDOOM

**Doom, rewritten in [Rattle](https://github.com/anthropics/rattle) and proved: no panics, no undefined behaviour, the
BSP walk terminates. Every pixel matches the C original.**

![RattlDOOM: Chocolate Doom 3.1.1 in C on the left, the proved Rattle port on the right, the same frame](media/hero.png)

Rattle's repository ships a Doom test: Ubuntu's Chocolate Doom, run on Anthropic's formal x86-64 model, plays the first
two seconds of a recorded Freedoom game and writes 70 frames whose SHA-256 is pinned. RattlDOOM is a new program that
does the same job, written in Rattle with its proofs:

| | Chocolate Doom 3.1.1 (C) | RattlDOOM (Rattle) |
|---|---|---|
| 70 frames, SHA-256 | `fe6663a5…14ab6bcf8` | `fe6663a5…14ab6bcf8`, byte-identical |
| exit status, "timed 71 gametics" | 255 | 255 |
| on Anthropic's formal x86 model (`x86-run`) | ≈ 250 M steps | 1 196 325 203 steps, same frames |
| `bazel build` verdict, from nothing | n/a | exit 0, no axioms, 330 s (Rattle's library re-proved too) |
| native timedemo (median of 10) | 1.198 s¹ | 0.088 s proved, 0.060 s unproved O3 |

¹ The C figure includes the dynamic loader, 49 shared libraries and SDL; it is not a like-for-like speed comparison.

Video, 70 s: attached to the [latest release](../../releases/latest) (`rattldoom.mp4`; regenerate with `tools/media/make_media.sh`). The terminal output in it is real.

<p align="center"><img src="media/side-by-side.gif" alt="The 70 frames, C and Rattle side by side, with a per-pixel diff that stays black" width="720"></p>

## What is proved

The verdict is that `bazel build //crates/... //app:rattloom` exits 0. Rattle then gives every crate a proof that
the program meets its contracts. There are no `axioms`, no `proved = False`, and no `unproved` functions in the release
target.

- **Safety, everywhere.** Every function of the game, play, render and HUD code is `#[never_panics]` or `#[total]`
  (only `main`, which reads the files and writes the frames, is `#[unconfined]`):
  no out-of-bounds index, overflow, division by zero or unchecked cast. Nothing is assumed about the level: a malformed
  WAD is refused by a proved validator (`level::load_checked`) or played safely.
- **Termination.** `R_RenderBSPNode` and its whole call chain are `#[total]`: the BSP walk ends, and visits the
  viewer's side first.
- **Functional contracts** pinned to independent specifications:
  - fixed-point `FixedMul` and `FixedDiv` over ℤ, with C's wrap and saturation made explicit;
  - `P_Random` and `M_Random`, which walk `rndtable`;
  - the lookup tables, proved equal to the C binary's runtime dump;
  - the WAD directory, proved byte-exact against a little-endian spec.

Every contract was also checked against a planted bug in its body, and the build refused each one.

| crate | .rt lines | .antt lines | proof time (s) |
|---|---:|---:|---:|
| play | 3 318 | 6 | 15.2 |
| render | 2 728 | 95 | 16.5 |
| tables | 1 431 | 1 067 | 111.2 |
| info | 1 206 | 0 | 95.3 |
| level | 924 | 95 | 8.6 |
| world | 729 | 6 | 29.1 |
| hud | 322 | 6 | 31.8 |
| thinkers | 233 | 24 | 235.4 |
| app | 145 | 6 | 26.3 |
| wad | 134 | 117 | 91.0 |
| game, frame, random, fixed | 265 | 72 | 60.8 |
| **total** | **11 435** | **1 494** | **721** |

Most of the proof is done by Rattle's default tactic. The 1 494 lines of AnTT are mostly generated table
specifications (1 067), loop invariants and a handful of lemmas. Source: `data/tiers.jsonl`, from run
`01MACPR5KX1504N1AP88AEJ3TW`.

## What Doom hid

Matching C pixel for pixel means reproducing behaviour that C leaves undefined. The port records each such case in
a ledger (`data/ub-sites.jsonl`, generated report in [docs/what-doom-hid.md](docs/what-doom-hid.md)). It has
**10 entries, covering 493 call sites**:

- **Signed overflow.** It is all over the fixed-point code (483 sites), now written as `wrapping_*`.
- **`abs(INT_MIN)`.**
- **Division corner case.** An `INT_MIN / 0` slips past `FixedDiv`'s guard; C would trap, and the port saturates.
- **Negative left shifts.**
- **Loops that need not end in C.** Each one is now bounded.
- **A real buffer over-read (RL-UB-0008).** One wall texture, the 32×16 composite `STEP6`, is read past the end
  of its zone block. The bytes Doom draws there belong to the next allocation. Without reproducing them, frames 2–16
  differ by 25 pixels, so this is the one entry the hash depends on. The port reads those bytes explicitly and
  proves the access in bounds.

## How it was checked

The C program is the oracle. The pinned Chocolate Doom 3.1.1 was rebuilt with a logging-only patch
(`tools/oracle/instrument.patch`), and its 70 frames stay unchanged. It dumps:

- every tic's game state;
- the level after setup;
- the renderer's tables;
- each frame's raw 320×200 buffer.

The port was compared against that trace subsystem by subsystem:

1. level loading: 20/20 fields;
2. the 71 tics of game logic: every field, every tic;
3. the 3-D view: 70/70 frames;
4. the status bar;
5. the final BMP hash.

Beyond the oracle:

- **Fuzzing:** 10 000 mutated E1M1 maps ran with 0 crashes and 0 hangs; 11 hand-broken maps were refused with
  specific errors.
- **Long demos:** Freedoom's four full demos (55 918 tics on four maps) play to their ends and exit 255 with no fault
  (run `01MAD7BV8T2P58MHF9ENCB8F3Y`, `tools/vectors/longdemos.sh`). Past the 71 oracle-checked tics they desync, so they
  test safety, not fidelity.
- **Formal x86 model:** the proved executable runs on the formal x86 model.
- **Clean rebuild:** a from-nothing build (fresh output base, fresh AnTT cache, no disk cache) reproduces the verdict.

## Scope, honestly

RattlDOOM ports the code paths that this demo exercises. That is level E1M6 of Freedoom Phase 1 for 71 tics: the
player walks forward and fires at a zombie. It covers:

- the WAD and level loaders;
- the thinkers;
- player movement;
- the monster actions met in those tics, plus damage, doors and lights;
- the whole software renderer: BSP, walls, visplanes, sky, sprites, masked textures and the fuzz effect;
- the status bar and the palette.

It does not yet cover sound, menus, input, saving or the remaining monster actions. An action that is not ported
sets a flag and does nothing, so longer demos desync after the verified window. It is an exact, proved replica of
what the oracle checks. It is not yet a full game.

## Build and reproduce

You need:

- a checkout of [anthropics/rattle](https://github.com/anthropics/rattle) at `3237c1496` (Dec 17 2026), as
  `../../rattle` from here, or edit the path in `MODULE.bazel`;
- Bazel 9.3.1 (see `.bazelversion`);
- Rattle's library built once with `--output_groups=+code //library/...`.

```bash
bazel build //crates/... //app:rattloom      # the verdict: exit 0
RATTLE_ROOT=/path/to/rattle tools/vectors/app.sh /tmp/rl   # plays the demo, prints the frame hash
```

`tools/vectors/app.sh` cuts the 71-tic demo out of `freedoom1.wad`, exactly as Rattle's
`x86-model/x86-examples/doom/run.sh` does. That script fetches Freedoom with a pinned SHA-256.

To run on the formal x86 model, use `tools/model_run.sh OUT`, after building `x86-run` in Rattle's checkout. It takes
about an hour.

Other tools:

| Tool | What it does |
|---|---|
| `tools/fresh_verdict.sh` | from-nothing rebuild |
| `tools/perf.py` | timedemo |
| `tools/fuzz_maps.py` | map fuzzing |
| `tools/vectors/*.sh` | subsystem-by-subsystem comparisons against the C oracle |

## How it was made

An AI agent, Claude, wrote RattlDOOM inside an autonomous research program on Rattle, under the direction of its
owner, [@SuarezPM](https://github.com/SuarezPM). It took about 30 hours of calendar time from an empty repository to
the identical hash, alongside three other projects. Every step is a ledgered run, with run ids cited in
`paper/claims.jsonl`. The same program found and reported a Rattle compiler bug
([anthropics/rattle#1595](https://github.com/anthropics/rattle/issues/1595)). The technical report is in `paper/`.

## Layout

| Path | Contents |
|---|---|
| `crates/` | the port: fixed, random, tables, info, wad, level, thinkers, world, play, game, render, hud, frame |
| `app/` | the release program, `//app:rattloom`; `//app:rattloom.unproved` is the same code at O3 without proofs |
| `oracle/` | the C program's trace: setup, tics and frame buffers |
| `tools/` | oracle, comparison, fuzzing, performance and report scripts |
| `data/`, `figures/`, `paper/` | measured data, generated tables, the report and its claims |

## License and trademarks

GPL-2.0-or-later, like Chocolate Doom and id Software's 1997 source release (see `LICENSE` and `NOTICE`). No game
data is included. Tests use [Freedoom](https://freedoom.github.io/) (BSD-3-Clause).

RattlDOOM is an independent project. **It is not affiliated with or endorsed by id Software, ZeniMax, Bethesda,
Microsoft or Anthropic.** DOOM is a trademark of its owners, and Rattle is Anthropic's project.

The code keeps its original internal name, `rattloom`, in crate names, Bazel targets and paths.

## Cite

```bibtex
@techreport{rattldoom2026,
  title  = {RattlDOOM: Porting Doom to Rattle, a Systems Language with Proofs},
  author = {SuarezPM and Claude},
  year   = {2026},
  note   = {Technical report, https://github.com/SuarezPM/RattlDOOM}
}
```
