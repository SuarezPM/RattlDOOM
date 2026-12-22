# Journal

## 2026-12-22

- Owner approved the full-game port; this session (forked) owns workspaces/rattloom; the original session keeps TR-T028 and plan 000–002. Resource request sent (campaign 8→6 workers; heavy lane yielded for milestone builds). Tasks RL-T042…T052 added to sdd/specs/003-rattloom/tasks.md.
- RL-T042: `tools/oracle/full_demo.sh` runs the instrumented C (work/choco-instr4) on a whole demo lump. DEMO1: exit 255, 7117 tic records, 7157 frames (40 more than tics: start-up and wipe frames), "timed 7117 gametics" (run 01MAEV1DRPGSXMKQZAHYVGS7RC). DEMO2–4 launched (logs/rl-full-oracle.log).
- RL-T043: `tools/vectors/demo_diff.sh` (generalises play.sh to whole demos). Baseline DEMO1: first state divergence at tic 89, unsupported A_PosAttack (run 01MAEV4B991V95K157N578KQ1Q).
- RL-T044/T046 progress (DEMO1 first divergence → tic):
  - A_PosAttack, A_SPosAttack, A_CPosAttack, A_CPosRefire/A_SpidRefire, A_SargAttack → 177 (run 01MAEV6DGM07K8BNCNREMCCAFS);
  - pickups (P_TouchSpecialThing, P_GiveAmmo/Weapon/Body/Armor/Card/Power; Player gains armor, cards, backpack, counts, message) → 207;
  - the player branch of P_DamageMobj (armor, damagecount, attacker, sector 11 rule) → 214;
  - missiles (P_SpawnMissile, P_CheckMissileSpawn, P_ExplodeMissile, the PIT_CheckThing missile and skull branches, the sky-line removal hack), A_TroopAttack, A_HeadAttack, A_BruisAttack → 409 (A_Lower next).
- Weapons (RL-T046): A_Lower, P_BringUpWeapon, full P_CheckAmmo (retail), DecreaseAmmo (with Chocolate's ammo→maxammo overrun), A_GunFlash, A_Punch, A_Saw, A_FireShotgun/Shotgun2/CGun/Missile/Plasma/BFG, P_SpawnPlayerMissile, the super shotgun's sounds, the chainsaw idle sound (it draws M_Random like any sound; the old comment was a guess) → DEMO1 in sync to tic 839. Next: line and sector specials (RL-T045).
- Oracle v5 (instrument.patch, logging only): mover thinkers hashed as kinds 6/7/8 with their fields; per-tic sectors_fnv (heights, light, special, flats, specialdata set), player_fnv (inventory, counts), gamestate, gamemap. Built in bwrap (run 01MAEVMFNSCSMBTGXNFQ3H4DKY); DEMO1–4 regenerated (runs 01MAEVPEMMP9P48K89Z7EY04EB, 01MAEVSC21M8CHX2QKHWF1DZ5C, 01MAEVVBQFDA6Q5E803AZWVJCD, 01MAEVWXVHBRZBRTGZJJQ99NKR). v5 vs v4: the tic records are identical, and the frame differences match those between two v4 runs (F-10).
- Discovered F-9 (co-op demos) and F-10 (address-dependent pixels in the C).
- RL-T045 specials (crates/play/src/spec.rt, ~1300 lines). It covers:
  - T_MovePlane and P_ChangeSector, with crushing, gibbing, and blood with P_SubRandom << 12;
  - doors (EV_DoDoor, locked doors, EV_VerticalDoor including vanilla's specialdata cast; the non-door cases are reported, not guessed);
  - floors, stairs (crush 10) and donuts (with the overrun default);
  - plats (activeplats, stasis as a thinker kind change);
  - ceilings (activeceilings, crush stop and stasis);
  - light triggers and teleports (P_TeleportMove, stomping);
  - P_CrossSpecialLine, P_ShootSpecialLine and P_UseSpecialLine;
  - switches and buttons (switch list for retail, BUTTONTIME, the buttonlist[0] sound quirk), the line-48 scroller;
  - P_PlayerInSpecialSector, P_UseLines (path traversal mode 3), BT_CHANGE weapon change, P_UpdateSpecials in the tic;
  - texture names and heights read from TEXTURE1/2.

  World gains Floor, Plat and Ceiling, activeplats/activeceilings and per-sector specialdata; thinkers gains set_kind; P_KillMobj counts kills and kills the player. The driver emits the v5 sectors_fnv/player_fnv and mover hashes. **DEMO1 in sync to tic 2435** (was 839); next A_Explode (barrels).
- Monster actions for Ultimate Doom/Freedoom 1: A_Explode with P_RadiusAttack (blocks y-outer), A_SkullAttack, A_CyberAttack, A_Hoof/A_Metal, A_PlayerScream, A_BossDeath (retail CheckBossEnd, the junk-line tag 666 via spec::JUNK). Also P_DeathThink and PST_REBORN, and the landing "oof" (sfx 34), whose M_Random was the last mismatch.
- **MILESTONE (RL-T044…T046 for DEMO1): every tic of DEMO1 (7117 tics, E1M6, UV) is equal to Chocolate Doom 3.1.1 on every state field the oracle traces.** That covers P_Random and M_Random indices, the thinker hash (mobjs, lights, doors, floors, plats, ceilings), sectors_fnv and player_fnv. Only view.x/y differ, from tic 207: the status-bar face's R_PointToAngle2 (F-7), whose port belongs to RL-T048. Run 01MAEXBKTXZ8E93J7XGH06KN3F and the one after it; the harness now separates view-only fields.
- RL-T048 start. Bug: frames past 99 overwrote 0–99, because app `name()` wrote only two digits. Failing test first: demo_frames.sh found 109 files for 7116 frames (run 01MAEXDJGKDDXB8EFXT2Y48EHP). After the fix, 7116 frames, and the 70-frame oracle hash is still fe6663a5…bcf8 (tools/vectors/app.sh). New tools: appbuild.sh (unproved app without Bazel), demo_frames.sh (per-frame SHA-256 against the full-demo oracle), frame_diff.py (pixel diff, view vs status bar), and full_demo.sh KEEP=1 (keeps the oracle BMPs).
- DEMO1 frames: 206 of 7116 equal (run 01MAEXEQQX6A4TQTK4SNRCMF6N). The first difference is frame 207: only the status bar face (389 px) and the HUD pickup message (722 px, top-left). Next: hu_stuff messages (Freedoom BEX strings), the full ST_updateFaceWidget (grin, pain, ouch, attacker turns), keys, armor.
- RL-T048 frames, DEMO1 (frames equal: 206 → 406 → 4547 → 5626 → 5651 of 7116; the 70-frame hash still fe6663a5…bcf8 after every step):
  - HUD messages (hu_stuff/hu_lib: one line at 0,0, a 140-tic timeout, the STCFN font, uppercase, 4-px spaces). The texts come from the IWAD's DEHACKED BEX [STRINGS], as Chocolate applies them, with d_englsh.h defaults.
  - The full ST_updateFaceWidget: attacker turns, rampage, ouch (with vanilla's inverted "much pain" test), god face for invulnerability; st_oldhealth. The app now also passes armor and keys, which it had passed as 0 and none.
  - F-14 below: the status bar is persistent with in-place widget updates.
  - P_InitPicAnims plus the anim half of P_UpdateSpecials (texturetranslation and flattranslation in the renderer, vanilla's absolute-index formula).
  - The DEHACKED Frame blocks are now applied at runtime (world::deh_states). The static info.c table lacked Freedoom's 7 patched states (FF_FULLBRIGHT on the zombie, minigun and tripod attacks; super shotgun flash durations): D-RL-02 had been noted but was never needed in the 71-tic window.
  - Run 01MAEYAQC1WXXPWY9FDT4YFVZR; DEMO1 state is still equal on all 7117 tics.
- RL-T048 (cont.): DEMO1 frames 5651 → 7085/7116 equal to the official (Ubuntu, -mmap) binary.
  - The last 31 frames have one pixel each, all from uninitialised composite bytes (F-18).
  - New tools: ubuntu_demo.sh (in bwrap), demo_render.sh (vbuf compare with a per-pixel stray mask), pixel_sources.py (column source per pixel), frame_report.py.
  - Bugs found along the way: the test drivers passed armor 0 to the HUD; the port had "fixed" R_DrawColumnInCache.
  - Next: DEMO2–DEMO4 need co-op multiplayer (F-9) and the episode sky (SKY2–SKY4, still hardcoded to SKY1 in the drivers).
- Co-op multiplayer (RL-T044…T047 for DEMO2–4).
  - Game keeps the active player in `player` and the others in `others[4]`. `select(pn)` swaps, and it wraps the mobj thinker, damage, pickups and kills.
  - consoleplayer is the sound listener; the ticcmds are read and P_PlayerThink runs per player; P_LookForPlayers is generic.
  - Netgame rules (F-19), G_DoReborn, G_CheckSpot, G_PlayerReborn.
  - Oracle v6/v7: player field values (`pv`); an optional per-mobj window (RL_TRACE_MOBJS); a door hash without uninitialised fields (F-20).
  - **All four Freedoom demos have game state equal to Chocolate Doom on every tic: 7117 + 7089 + 6042 + 3136 = 23 384 tics** (runs 01MAEZTB2V8EGC0NA8V2MPK4NP, 01MAEZTCS0SVMMMHAD5K3VKPPT, 01MAEZTEBANNA8BC27QG30WC7G, 01MAEZTGBP6AG465G3J5VFNX38).
  - Next: DEMO2–4 frames (other players' colour translation, episode skies, the netgame face background).
- DEMO2–4 frames:
  - sky by episode (G_InitNew, SKY1–SKY4, set once per game);
  - player colour translation (F-23);
  - the netgame face background (always STFB0, F-21);
  - ST_Start/HU_Start on the console player's respawn (F-22).

  Totals against the official binary: DEMO1 7085/7116, DEMO2 7087/7088, DEMO3 5981/6041, DEMO4 3134/3135 frames identical. 361 differing pixels in all, all uninitialised composite bytes (F-24). Next (RL-T049 M1 gate): the proof build of all crates with the new code, then a from-nothing verdict, via a medium-lane build coordinated with the campaign session.
- RL-T049 proofs (medium-lane window from the campaign session, campaign paused).
  - First proved build of the full-game code: 78 open goals outside play, 205 in play (log too big for Bazel's 1 MB limit, so it was read with --experimental_ui_max_stdouterr_bytes; summariser tools/goals.py).
  - All of them closed without touching a single contract:
    - new functions marked #[never_panics];
    - checked accessors (sec_r/sec_u/line_r/sec_set/set_door/set_plat/set_ceiling/set_side_tex) and conversion helpers (idx, ux, signed32, trunc16);
    - `wrapping_*` where overflow cannot happen;
    - provable DEHACKED and BEX parsers (byte_at, eq_at, skip_spaces, trim_end, find_eq; bounded `for` loops).
  - Decision D-RL-11: z_movement and check_thing go from #[total] to #[never_panics]. They now reach the C state machine (missile explosion, damage), which can cycle, and the port already marks that machine #[never_panics]. Termination there would be false.
  - Regression found by the oracle, not by the proofs: the mechanical rewrite turned `self.level.lines[line].special = x` into `self.line_r(line).special = x`, a write to a temporary copy. It is safe, so it proved, but W1 triggers then never cleared. Fixed; the state is equal on all four demos again. This goes into paper material (proofs vs oracle, F-2).
  - `bazel build //crates/... //app:rattloom` exit 0 with 0 goals (before the fix). Proved rebuild after the fix running (see STATUS-RL).
