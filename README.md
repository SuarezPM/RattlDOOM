<a href="https://github.com/SuarezPM/RattlDOOM/releases/latest"><img src="media/wordmark.webp" width="100%" alt="RattlDOOM, written in 231 games of Doom, all of them running"></a>

**Doom in [Rattle](https://github.com/anthropics/rattle), a language that only builds a program together with its proofs.**

**[▶ Play in your browser](https://rattldoom.vercel.app/)**

<a href="https://github.com/SuarezPM/RattlDOOM/releases/latest"><img src="media/badge-version.svg" height="26" alt="Version 2.0"></a>
<a href="https://doi.org/10.5281/zenodo.25563812"><img src="media/badge-software.svg" height="26" alt="Software, doi 10.5281/zenodo.25563812"></a>
<a href="https://github.com/anthropics/rattle/tree/3237c1496"><img src="media/badge-rattle.svg" height="26" alt="Built with Rattle at commit 3237c1496"></a>
<a href="https://www.chocolate-doom.org"><img src="media/badge-oracle.svg" height="26" alt="Compared with Chocolate Doom 3.1.1"></a>

AI agents wrote the single-player game in a language that they had never seen. No level can make the game panic: that is proved. It plays like the C program: that is tested, and equal on all 522 642 tics.

https://github.com/user-attachments/assets/d4a3086d-8072-472d-b806-21edb6b75c2b

26 seconds, with sound.

## C or Rattle?

<img src="media/c-and-rattle.webp" width="100%" alt="One picture in eight strips, C and Rattle by turns, closing into a single frame">

Four strips are C. Four are Rattle.

## What was checked

| Question | Answer |
|---|---|
| What is proved? | no panics and no undefined behaviour in the game, the renderer and the interface, for any level; no axioms |
| Is it the same game as in C? | the same game state on all 522 642 tics: recorded demos, deaths and exits, random play and fights on all 36 maps |
| And the same picture? | 23 287 of the demos' 23 380 identical to the official Chocolate Doom binary; the other 93 differ only in pixels that C reads from memory it never wrote |
| Which rules hold? | [twelve](LAWS.md), proved for every level and every input: a locked line does nothing without its key, the dead don't shoot, health stays between 0 and 200, … |
| What do the proofs cost? | 1.72 times the processor time of the same source without them; still about 20 times faster than the game needs |

The equality with C is tested, not proved. That difference is the subject of the papers.

## One operator apart

<a href="media/door.mp4"><img src="media/door.webp" width="100%" alt="A red door without its key, twice. The right game asks for the key. The one with a single operator changed opens, and was proved too, until a rule was asked for"></a>

Two games, one operator changed. Both were proved safe; the [rule](LAWS.md) tells them apart.

## The papers

### Proved, and Wrong

*An AI Agent Ports Doom to Rattle, a Programming Language It Had Never Seen* ([PDF](paper/proved-and-wrong.pdf), [source](paper/main.tex), DOI [10.5281/zenodo.25584312](https://doi.org/10.5281/zenodo.25584312))

Rattle was published on 17 December 2026. Five models from three makers, one of the port's authors among them, say that
they don't know it. 685 controlled runs, with C as the judge:

| We asked | We measured |
|---|---|
| Can agents use a language newer than their training? | 142 of 143 requests proved with the manual, 140 of 143 without it |
| Does "proved" mean right? | we broke the proved game in 300 places; of the 179 changes that alter the game, the prover accepted **170** |
| For example? | one change opens locked doors without the key: proved, no axioms |
| And with a full contract? | of 241 wrong changes to small functions, it accepted **0**, for about six times the tokens |
| Where did the port's nine errors come from? | none from the new language. Five passed because our plan called the work done when four recorded games agreed with C; one contradicts a note that the agent had filed three hours before |

The tasks, the judges and the plan are in [`experiments/`](experiments/PLAN.md), with every run and its messages.

### What Should We Ask?

*Twelve Proved Rules of Doom, and the 169 Wrong Games They Allow* ([PDF](paper2/what-should-we-ask.pdf), [source](paper2/main.tex), DOI [10.5281/zenodo.25584292](https://doi.org/10.5281/zenodo.25584292))

So we asked for more: twelve [rules](LAWS.md) that a player would name, proved for every level and every input. Then we broke the game in 300 new places.

| We asked | We measured |
|---|---|
| How many wrong games do the rules stop? | 7 of 176. Safety alone stops 5 |
| Are they worth it? | they also stopped 3 changes that 131 384 tics of play had missed, one of them a door that opens without its key |
| Are the rules true in Doom? | 4 of the 15 sentences that we wrote are false in the C program |
| Can agents write them as contracts? | 64 of 64 were accepted, and refused every wrong version that we had prepared |

The plan, the mutants and the results are in [`experiments/v2/`](experiments/v2/PLAN.md).

### The other two

Two companion studies look at the other links of the same chain: *What Did You Prove?* ([doi:10.5281/zenodo.25584308](https://doi.org/10.5281/zenodo.25584308)), on the contracts of public Rattle projects, and *TwinRattle* ([doi:10.5281/zenodo.25584310](https://doi.org/10.5281/zenodo.25584310)), on the compiler's reading of a program. Both are in [RATTLEd](https://github.com/SuarezPM/RATTLEd).

<img src="media/four-games.png" width="100%" alt="Four levels of Freedoom, played by the port">

## Play

**In a browser:** [rattldoom.vercel.app](https://rattldoom.vercel.app/), about 8 MB, with sound and saved games. It is the proved Linux program translated to WebAssembly.
The proofs don't cover the translation; on the WAD's four demos it writes the same bytes as the original ([how it is made](tools/web/README.md)).

**On your computer:** on 64-bit Linux (or WSL 2) with an Intel or AMD processor that has AVX2. Nothing to install; the levels of Freedoom are inside:

```bash
curl -L https://github.com/SuarezPM/RattlDOOM/releases/latest/download/rattldoom-linux-x86_64.tar.gz | tar xz
rattldoom-linux-x86_64/rattldoom            # title page and menus
rattldoom-linux-x86_64/rattldoom -skill 2   # straight into E1M1
```

Arrows move and turn, Shift runs, Alt or comma and period side-step, Ctrl fires, Space opens doors and presses switches
(once: a second press turns a moving door back), 1-7 choose a weapon. Tab opens the map, Esc the menu; F1 to F11, `-` and `=` do what
they do in Doom, and so do the cheats. From a checkout, `tools/live/play.sh` builds it first (see below) and needs SDL2, a C compiler
and the path of Freedoom's `freedoom1.wad` in `WAD`; `tools/release/pack.sh` makes the download. Every session is saved as a `.lmp`
demo that Chocolate Doom replays, and saved games are Doom's own files: each program loads the other's.

The window, keyboard, clock and the mixing of sound are a small C program outside the proofs (`tools/live/shim.c`, `audio.h`). The proved
program reads one input record per tic, writes one frame, and says what the sound card should play.

**Not included:** play over a network, Doom II, and the program's own switches ([the whole list](data/missing.jsonl)).

## What is proved

- **Safety.** The game, play, render and HUD code is `#[never_panics]` or `#[total]`, with nothing assumed about the level.
  Only the two `main` programs, which do the input and output, are outside.
- **Termination** of the BSP walk and its whole call chain.
- **Functional contracts** for fixed-point arithmetic, the random number generator, the lookup tables and the WAD directory.

There are no `axioms` and no `proved = False` in the release targets. `//app:rattloom.unproved` and
`//live:rattlive.unproved` are the same sources without proofs, for performance comparisons.

| crate | .rt lines | .antt lines | proof time (s) |
|---|---:|---:|---:|
| play | 9453 | 119 | 47.7 |
| render | 2949 | 95 | 25.7 |
| hud | 2043 | 6 | 122.3 |
| tables | 1431 | 1067 | 56.5 |
| info | 1206 | 0 | 31.7 |
| world | 1113 | 6 | 27.8 |
| level | 924 | 95 | 115.4 |
| automap | 672 | 6 | 19.8 |
| live | 647 | 6 | 32.9 |
| sound | 347 | 6 | 65.4 |
| thinkers | 241 | 24 | 146.1 |
| app | 198 | 6 | 9.2 |
| wad | 134 | 117 | 112.2 |
| game | 96 | 6 | 4.4 |
| frame | 90 | 22 | 10.1 |
| random | 53 | 6 | 238.6 |
| fixed | 44 | 38 | 121.4 |
| **total** | **21641** | **1625** | **1187** |

Source: `data/tiers.jsonl`, run `01MAHNWN8QHHYAJQ9AHQXF4SBH`.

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
| fights with every weapon | `tools/media/pilot.py`, `tools/live/fights.sh` |
| the map, menus, view sizes and cheats | `tools/keys/build.py`, `tools/keys/suite.sh` |
| sound and music, call by call | `tools/sound/build.py`, `tools/sound/compare.py` |
| saved games, both ways | `tools/save/build.py`, `tools/save/cross.py` |
| the twelve rules, asked of C | `tools/laws/build.py`, `tools/laws/ask.py` |
| a wrong change for each rule | `tools/laws/plants.py` |
| what the rules stop | `experiments/v2/ladder.py`, `experiments/v2/analyse.py` |
| cost of the proofs | `tools/perf_long.py` |
| the agent experiments | `experiments/oracle.py`, `experiments/batch.sh`, `experiments/analyse.py` |
| 300 mutants of the game | `experiments/mutants.py` |

Every number has an entry in `paper/claims.jsonl`, and `paper/runs.jsonl` has the record of each run that it names: command, time, tools and exit status. Two
statuses need a word. A verdict from nothing ends by playing the demo, and Doom's own status there is 255, so our recorder marks one of those runs "refused": the frames in its
metrics show that it was built and ran. A comparison of frames ends with 1 when some differ, and the claim says which.

## How it was made

Pablo M. Suárez ([@SuarezPM](https://github.com/SuarezPM)) set the goals and limits, designed and coordinated the agent workflows, and read
the judges, the specifications and proofs, the analysis of the errors and the port. The generated tables were not read line by line. Claude (Opus 5.5 and 5.6, by Anthropic) did the technical work: the port, the proofs, the
tests and a draft of the report. The build and the comparison with C are what vouch for the code. See the report's section on AI use.

## Learn from it

[From C to Rattle, one function](docs/from-c-to-rattle.md): the red door, from C to a full contract, and the wrong versions that Rattle accepts on the way.

## Layout

| Path | Contents |
|---|---|
| `crates/` | the port |
| `app/`, `live/` | the program that plays demos, and the one you play |
| `tools/`, `oracle/` | the C oracle, comparisons, play, measurements |
| `guide/` | the example of the guide, and a check of everything that it says |
| `experiments/` | agents in a new language: tasks, judges, runs, analysis |
| `data/`, `figures/`, `notes/`, `paper/`, `paper2/` | measured data, generated tables, findings, the two papers and their claims |

## License and trademarks

GPL-2.0-or-later, like Chocolate Doom and id Software's 1997 source release (see `LICENSE` and `NOTICE`). The two papers, text and PDF, are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No game data is
included; tests and pictures use [Freedoom](https://freedoom.github.io/) (BSD-3-Clause).

Music of the film: ["Dragged Through Hellfire (Abomination)"](https://opengameart.org/content/dragged-through-hellfire-abomination)
by Zander Noriega, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), shortened. `tools/media/film.sh` makes the film and
the pictures from the game itself.

RattlDOOM is an independent project. **It is not affiliated with or endorsed by id Software, ZeniMax, Bethesda, Microsoft
or Anthropic.** DOOM is a trademark of its owners, and Rattle is Anthropic's project. The code keeps its original internal
name, `rattloom`, in crate names, targets and paths.

To cite a paper, use its DOI above. To cite the program or its data: Pablo M. Suárez, *RattlDOOM*, 2026, [doi:10.5281/zenodo.25563812](https://doi.org/10.5281/zenodo.25563812), which leads to
the latest version. `CITATION.cff` has the same data.
