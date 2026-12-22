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
- **F-9**: Freedoom's DEMO2, DEMO3 and DEMO4 are 3-player co-op recordings: playeringame = 1,1,1,0, consoleplayer 0, 2 and 1, three ticcmds per tic. They run 7089, 6042 and 3136 tics, not the lump size / 4. Byte-identical playback therefore needs multiplayer: three players, co-op spawns, and the console player's view and status bar. *Evidence:* demo headers; C "timed N gametics" (runs 01MAEVSC21M8CHX2QKHWF1DZ5C, 01MAEVVBQFDA6Q5E803AZWVJCD, 01MAEVWXVHBRZBRTGZJJQ99NKR). *TESTED.*
- **F-10**: **Chocolate Doom's frames are not a function of the demo.** Two runs of the same binary on DEMO1 agree on every tic's game state, but differ on 4 of 7116 frames (index 838, 1007, 1362 and 5818), by 1–2 pixels each. With ASLR disabled (`setarch -R`) two runs are identical. Those pixels therefore come from bytes that depend on memory addresses: over-reads past texture data into zone/malloc headers that hold pointers, the same family as RL-UB-0008. The oracle hash of the first 70 frames is unaffected. Consequence for fidelity: frames are compared outside an address-dependent pixel mask, computed from ≥ 2 ASLR-randomised C runs, and every masked pixel is reported. *Evidence:* lab/scratch/rl-full/DEMO1.v4 vs DEMO1.v4b (pixel diff); DEMO1.norand1 = DEMO1.norand2. *TESTED.*
