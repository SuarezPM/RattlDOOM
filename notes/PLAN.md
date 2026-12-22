# Plan: the full game

| Milestone | Definition of done | Tasks |
|---|---|---|
| M1 full demos | DEMO1–DEMO4 of freedoom1.wad (7117, 21267, 18126, 9408 tics; E1M6, E2M4, E3M9, E4M6) byte-identical frames to Chocolate Doom 3.1.1; proofs exit 0 from nothing; no axioms | RL-T042…T049 |
| M2 playable | real-time loop, input, menus; a trusted display/input shim of minimal size; recorded play replays identically in C | RL-T050 |
| M3 extras | sound effects, savegames | RL-T051 |
| paper v2 | the notebook turned into the report | RL-T052 |

Method, unchanged from the first window: the C program is the oracle. Extend the logging-only instrumentation to whole
demos, then port subsystem by subsystem against the first divergence until every tic and frame is equal. Proofs keep the
same bar as before.

Resources: the TR-T028 campaign owns the heavy lane (other session). Port work runs in the light lane. Proved
whole-repo builds (medium) are batched at milestone ends and coordinated by message.
