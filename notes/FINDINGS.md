# Findings (paper material)

Format: **F-n**: statement. *Evidence:* run ids or files. *Tier.*

## Carried from the first window (paper v1, RL-C01…C09)

- **F-1**: 70 frames byte-identical (fe6663a5…14ab6bcf8), native and on the formal x86 model (1 196 325 203 steps). *Evidence:* RL-C01, RL-C05. *TESTED.*
- **F-2**: Proofs and the oracle catch disjoint defect classes. 16 planted defects: 9 were refused by the prover, 7 were caught only by the oracle. *Evidence:* STATUS-RL; paper §3.3. *TESTED.*
- **F-3**: The UB ledger has 10 entries and 493 sites; RL-UB-0008, the STEP6 composite over-read, is needed for the hash. *Evidence:* RL-C08. *TESTED.*
- **F-4**: With -nosound, S_StartSound still moves the trace's view and draws one M_Random per audible sound. *Evidence:* RL-T016 note. *TESTED.*
- **F-5**: The IWAD's DEHACKED lump changes 7 states; a port of info.c alone cannot match. *Evidence:* D-RL-02. *TESTED.*
- **F-6**: Past the window, the four full demos (55 918 tics) run crash-free but desync. *Evidence:* RL-C09. *TESTED.*

## Full game (M1–M3)

(new entries below)
- **F-7**: In Chocolate Doom 3.1.1, `viewx` and `viewy` are read only by the renderer (r_*.c). R_SetupFrame resets them before each frame, so the values left by R_PointToAngle2 calls in game logic (thrust, sounds, the status-bar face's ST_updateFaceWidget) are visible in a trace but never affect game state. The diff harness uses them as a canary for missing calls, not as state. *Evidence:* `grep viewx src/doom/*.c` outside r_*; DEMO1 tic 207. *TESTED.*
- **F-8**: P_ExplodeMissile draws `P_Random()&3` after P_SetMobjState even when that removed the mobj (C writes through the freed pointer); the port draws the same random to stay in sync. *Evidence:* p_mobj.c P_ExplodeMissile. *TRUSTED* (source reading; no demo reaches a missile without a death state).
