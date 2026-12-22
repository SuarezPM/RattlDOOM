# RattlDOOM

**Doom, ported to [Rattle](https://github.com/anthropics/rattle), a language that only builds a program together with its
proofs. No panics and no undefined behaviour, for any level. The same game as the C original, tic by tic.**

![RattlDOOM: Chocolate Doom 3.1.1 in C on the left, the proved Rattle port on the right, the same frame](media/hero.png)

| | |
|---|---|
| Proofs | every function of the game, renderer and interface is free of panics and undefined behaviour; `bazel build` from nothing: exit 0, no axioms, 492 s |
| Same game state as C | every traced field on every tic: 4 recorded demos (23 384 tics), 5 sessions with deaths and exits (13 258), random play on all 36 maps (162 000), exits and endings (108 000) |
| Same frames as C | 23 287 of the demos' 23 380 are byte-identical to the official Chocolate Doom binary; the other 93 differ only in pixels that C reads from memory it never wrote |
| Cost of the proofs at run time | 1.72 times the processor time of the same source without proofs; still about 20 times faster than the game needs |

The equality with C is tested, not proved. The report in `paper/`, *Proved, and Wrong*, is about that difference: six
errors in the game's behaviour were in builds that the prover had accepted.

The film (`media/rattldoom.mp4`, attached to the release; made by `tools/media/film.sh`) shows one session, C on the left and
Rattle on the right. All of its 1 751 frames are identical.

## Play

```bash
tools/live/play.sh            # title page and menus
tools/live/play.sh -skill 2   # straight into E1M1
```

Arrows move and turn, Shift runs, Alt or comma and period side-step, Ctrl fires, Space opens doors and presses switches
(once: a second press turns a moving door back), 1-7 choose a weapon, Esc opens the menu. It needs SDL2, a C compiler and
the build requirements below. Every session is saved as a `.lmp` demo that Chocolate Doom replays.

The window, keyboard and clock are a small C program outside the proofs (`tools/live/shim.c`). The proved program reads one
input record per tic and writes one frame.

**Not ported:** sound output, the automap, saved games, the options menu, and the statistics screen of network games.

## What is proved

- **Safety.** The game, play, render and HUD code is `#[never_panics]` or `#[total]`, with nothing assumed about the level.
  Only the two `main` programs, which do the input and output, are outside.
- **Termination** of the BSP walk and its whole call chain.
- **Functional contracts** for fixed-point arithmetic, the random number generator, the lookup tables and the WAD directory.

There are no `axioms` and no `proved = False` in the release targets. `//app:rattloom.unproved` and
`//live:rattlive.unproved` are the same sources without proofs, for performance comparisons.

| crate | .rt lines | .antt lines | proof time (s) |
|---|---:|---:|---:|
| play | 7986 | 6 | 62.1 |
| render | 2881 | 95 | 70.2 |
| tables | 1431 | 1067 | 148.8 |
| hud | 1328 | 6 | 60.3 |
| info | 1206 | 0 | 23.9 |
| world | 1113 | 6 | 186.9 |
| level | 924 | 95 | 280.5 |
| live | 324 | 6 | 32.8 |
| thinkers | 241 | 24 | 166.8 |
| app | 198 | 6 | 15.1 |
| wad | 134 | 117 | 12.9 |
| game | 96 | 6 | 13.7 |
| frame | 84 | 22 | 7.8 |
| random | 53 | 6 | 10.6 |
| fixed | 44 | 38 | 22.0 |
| **total** | **18043** | **1500** | **1114** |

Source: `data/tiers.jsonl`, run `01MAFAMTHJN96BKV94AJ6B6B2W`.

## What Doom hid

Matching C means reproducing behaviour that C leaves undefined. The ledger `data/ub-sites.jsonl` has 14 entries
([readable version](docs/what-doom-hid.md)). One of them shortens the reach of Doom's explosions: a margin of 32 units is
lost to an overflow, and an exact port has to lose it too.

## Build and check

You need a checkout of [anthropics/rattle](https://github.com/anthropics/rattle) at `3237c1496` as `../../rattle` from here
(or edit `MODULE.bazel`), Bazel 9.3.1, and Rattle's library built once with `--output_groups=+code //library/...`.

```bash
bazel build //crates/... //app:rattloom //live:rattlive    # the verdict: exit 0
RATTLE_ROOT=/path/to/rattle tools/vectors/app.sh /tmp/rl    # 70 frames, SHA-256 fe6663a5…14ab6bcf8
```

| Claim | Command |
|---|---|
| all proofs from nothing | `tools/fresh_verdict.sh DIR` |
| the C oracle, from pinned source | `tools/oracle/build_instrumented.sh`, `tools/oracle/full_demo.sh` |
| state equal on a demo | `tools/vectors/demo_diff.sh DIR DEMO1 ORACLE` |
| frames equal to the official binary | `tools/oracle/ubuntu_demo.sh`, `tools/vectors/demo_frames.sh` |
| random play on 36 maps | `tools/live/maps.sh 1500 7001` |
| exits, intermissions, endings | `tools/live/exit_wad.py`, `tools/live/exits.sh 52 1500 900` |
| menus | `tools/live/menu_test.py` |
| cost of the proofs | `tools/perf_long.py` |

Every number has an entry in `paper/claims.jsonl` with the recorded runs behind it.

## How it was made

[@SuarezPM](https://github.com/SuarezPM) set the goals and limits, designed and coordinated the agent workflows, and read
part of the code and proofs. Claude (Opus 5.5 and 5.6, by Anthropic) did the technical work: the port, the proofs, the
tests and a draft of the report. The code has not had a line-by-line human review; the build and the comparison with C are
what vouch for it. See the report's section on AI use.

## Layout

| Path | Contents |
|---|---|
| `crates/` | the port |
| `app/`, `live/` | the program that plays demos, and the one you play |
| `tools/`, `oracle/` | the C oracle, comparisons, play, measurements |
| `data/`, `figures/`, `notes/`, `paper/` | measured data, generated tables, findings, the report and its claims |

## License and trademarks

GPL-2.0-or-later, like Chocolate Doom and id Software's 1997 source release (see `LICENSE` and `NOTICE`). No game data is
included; tests use [Freedoom](https://freedoom.github.io/) (BSD-3-Clause).

RattlDOOM is an independent project. **It is not affiliated with or endorsed by id Software, ZeniMax, Bethesda, Microsoft
or Anthropic.** DOOM is a trademark of its owners, and Rattle is Anthropic's project. The code keeps its original internal
name, `rattloom`, in crate names, targets and paths.

To cite it, see `CITATION.cff`.
