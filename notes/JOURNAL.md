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
- RL-T049 M1 gate closed (2026-12-22).
  - Fresh verdict 01MAF2E12VAZ5VEP8YBBWGX9BH: build exit 0 from nothing in 419 s, no axioms, hash fe6663a5…bcf8.
  - Claim RL-C14 (PROVED). RL-T042…T049 ticked. The campaign session was told it can relaunch TR-T028.
  - RL-T047 note: no Freedoom demo reaches an exit, so G_DoCompleted and the intermission move to M2, where live play needs them.
- RL-T050 M2, first slice (F-25).
  - live/ (`rattlive`): the demo-stream loop.
  - frame::palette (#[total]).
  - tools/live/shim.c (SDL2, keyboard or seeded bot, writes the .lmp).
  - tools/live/pipe_test.py (live vs batch frames).
  - Oracle scripts (full_demo.sh, ubuntu_demo.sh, demo_diff.sh, demo_frames.sh) accept a .lmp path as well as a lump name.
  - bot1 (600 tics) state-equal and 599/599 frames identical to the official binary.
  - Next for M2:
    - G_DoLoadLevel on death (ga_loadlevel);
    - G_DoCompleted → intermission (WI_Ticker/WI_Drawer) → G_DoWorldDone (next map, G_PlayerFinishLevel), with the wipe's M_Random calls at each gamestate change;
    - long bot sessions that die and exit, checked against the oracle;
    - menus (m_menu) last.
- RL-T050 death reload (F-28): Game::load_level; tick/step take the WAD (every driver updated); world::setup takes the RNG indices; demo_frames.sh aligns as a subsequence over wipe frames. Regression 01MAF4MFZDZWZ996838KB7M83Z (4 demos + 2 bot sessions equal), proofs 01MAF4MFZ6ESGZ86KTMQ5RTDZA exit 0. Bot quirk: seed|1 makes seeds 2k and 2k+1 the same session (harmless, noted). Next: G_DoCompleted → intermission → next map; menus.
- RL-T050 level exits (F-29, F-30): inter.rt (G_DoCompleted, WI_Ticker SP, G_DoWorldDone), gamestate-driven wipes, WI sounds' pitch M_Random, Player.didsecret; rattlive --pos telemetry and tools/live/route.py (E1M1 waypoints). exit1 (hurried) and exit2 (patient, HMP) state-equal into E1M2. Regression 01MAF5JK3VEF8KDGRRZQFM4D7Z, proofs 01MAF5JJKAWJ91PEH6592289S0. Next: WI_Drawer (stats screen, WIMAP backgrounds, animations, "You are here") so intermission frames match; then menus.
- RL-T050 intermission drawing (F-31): crates/hud/src/inter.rt; app and live draw it and skip ST_Ticker/HU_Ticker during it. exit1/exit2 frames all identical to the official binary. Correction: commits 8952307 and 0a7498e left out app/src/main.rt (the step(bytes, wad) call), so //app does not build at those two commits; fixed here. Regressions now run four sessions at a time (state 4 s, frames 69 s). The shim opened a real window (bot, 350 tics). Next: menus, F_StartFinale, a keyboard session by the owner.
- RL-T050 menus and map sweep (F-32 to F-35).
  - hud::menu; rattlive --menu / --title; shim rewritten (title page, menu while the game waits, new game starts a new child and a new .lmp).
  - tools/oracle/menukeys.patch (RL_KEYS), tools/live/menu_test.py, tools/live/maps.sh (36 maps, 4 at a time).
  - Nightmare ported; missile second half-step, blast margin and map 8 sound fixed. 108 bot sessions equal to C, claim RL-C15.
  - Proofs 01MAF8476X4NPV61VMMFSCCAMR; state 01MAF85YDMYWDWZBMN72SEKG9E; frames 01MAF86495BECZ27PX2YQEVDY0.
  - Next: the owner's keyboard session, F_StartFinale, then paper v2.
- RL-T050 episode ends (F-36 to F-38): play::finale, hud::finale, world::bex_string (moved from hud); exit_wad.py, exits.sh, vbuf_diff.py. 72 exit sessions equal in state and frames, claim RL-C16. Proofs 01MAFA2AMSVE3N43FDCAWFHE75, state regression 01MAFA9ZG7R3H2MKJ5Z3JCJM5R, frames 01MAFAA4S39A576D0R1E3N528Z. Next: owner keyboard session closes RL-T050; paper v2 (RL-T052) started.
- RL-T052 paper v2, first full draft (paper/main.tex; v1 kept as paper/old-1-first-window.tex). Thesis: "Proved, and Wrong", eight behavioural errors, six of them in accepted builds.
  - Pending in red: a from-nothing verdict of the final code (medium window asked of the campaign session), then Table 3 and Fig. 1 regenerated (tiers.py, experience.py, new perf runs).
  - UB ledger: 14 entries, 748 lines, stale locations now tested. Claims RL-C17 to RL-C19.
  - The proved binary of 1a2334e still gives fe6663a5…bcf8 on run.sh's demo (checked by hand, no run id; the fresh verdict will record it).
- RL-T052: writing practice researched with Exa (notes/PAPER-GUIDE.md, with sources and venues); every reference checked against Crossref/arXiv; paper restructured (example first, refutable contributions, AI use section, comparative related work, claim-to-command appendix).
  - Final from-nothing verdict 01MAFAMTHJN96BKV94AJ6B6B2W (492 s, no axioms, hash equal): RL-C20. Whole-demo cost of proofs 1.72x (01MAFB460QY4ZTQQ2VCFXEXBET): RL-C21; the older 1.45x was a 71-tic run.
  - Close related work found: Philipp 2026 (arXiv:2607.14340), Ioannidis et al. ICFP 2026, room and (Lean)DOOM.
  - Open: what the owner reviewed (AI use section), author name, venue, arXiv endorsement.
- RL-T052: owner's decisions (preprint only, real name to be given, no arXiv endorsement: Zenodo first; AI use section in the owner's terms). README rewritten for the full game, Claude no longer named as an author, CITATION.cff and .zenodo.json added. Launch copy and media still describe v1.
- Reviewer's pass over the paper: "every comparison was tested with a planted defect" was not true of the comparisons added this week; planted now (tools/live/planted.sh, run 01MAFCAGMHAKK17J68JPXCNV0H, RL-C22). Also corrected: 14 *cases*, not kinds; claims about CompCert's specification and about "every x86 build".
- Launch material redone for the full game: film from a real session against the official binary (tools/media/film.sh), images, blog, social, press, plan.
- Everything left needs the owner: name, reading the paper, a keyboard session (closes RL-T050), Zenodo account. Loop stopped.
- The first film and images were rejected by the owner (text slides). Made again (tools/media/film.sh, tools/media/film/): 26 s, 35 frames a second to a 140 BPM track, so cuts fall on Doom's own tics; the only words are "C", "RATTLE" and the credits. The opening take is compared with C by the script. Music: Zander Noriega, CC BY 4.0. A second run from nothing gave the same 905 frames.
- Filming found A_BFGSpray missing (F-39, RL-C23). New from-nothing verdict of the fixed code: 01MAFGCY2KXVZT648WMN4BW2X2, bazel exit 0, no axioms, hash equal (RL-C24). Its RunRecord says exit 255 and "refused": 255 is Doom's own status after a timed demo (the script passes it on, also in 01MAFAMTHJN96BKV94AJ6B6B2W), and the label came from `--verdict-from-exit`, which should not be used with fresh_verdict.sh.
- The cost of the proofs (RL-C21, 1.72x) was measured before the BFG fix and not repeated.
- Author name set (Pablo M. Suárez). Left for the owner: reading the paper, a keyboard session, Zenodo, approval.

## 2026-12-22, evening: experiments and the new paper

- The owner asked for the paper to be centred on Rattle and on how agents work in a language that they don't know, with the structure of their earlier paper (INV-15). The former text is `paper/old-2-experience-report.tex`.
- Experiments E0 to E7 (`experiments/PLAN.md`): 685 runs, 300 mutants of `play`, 716 mutants of small crates. Results: `experiments/results/summary.json`; claims RL-C25 to RL-C32.
- Discarded: a pilot whose request for specifications didn't give the order of the arguments, so that right specifications looked wrong. A hundred runs that died before any model call, because `tasks.py` was edited under a running batch; later batches ran from frozen copies.
- Hypothesis that failed: E6 found no simplification that outlived its reason (48 runs). The errors of the long port remain without a demonstrated cause; context summaries are the candidate.
- All accepted crates were built again with Bazel for a full verdict (`experiments/certify.py`).

## 2026-12-23: version 2 of the paper

- An outside review asked for the price of verification as the core, a realistic example, a map of what found what, and a statement of what a person read. Applied from existing data; new checks took seconds (`failed_specs.py`, `door.py`).
- Correction: v1 said that the settling C line for the blast was on the agent's screen 49 s before the error. The definition of MAXRADIUS wasn't. Fixed in the paper, `origins.json`, RL-C32, README and launch texts.
- New in the autopsy: the plan's tasks were done when the four demos agreed; finding F-4 contradicted 2 h 54 min after it was filed.
- The author reports having read the judges, the specifications and proofs, the nine errors and the 14 cases of C, and the rest of the port, and approves them.
- Not applied, since they need long runs: summaries as a controlled variable, unknown C code, a large port by models of other makers. "Contract laundering" isn't in our data: the paper reports the opposite.
- RL-T050 closed: the owner played a session with the proved `rattlive` (62 s, E1M1). Equal to C: 2,166 tics, 2,165 frames (RL-C38). It has no shot; the fire key works with simulated key presses under X11 (left and right Ctrl, also while walking), and wasn't tried by us on the owner's Wayland desktop.
- A second session by the owner (46 s, 158 tics of fire, ends in death): equal to C on 1,611 tics and 1,610 frames. The fire key works on the owner's desktop.

## 2026-12-23: v2 begins (branch v2, local)

- Plan: lab/drafts/RL-v2-plan.md, approved by the owner. Record in data/v2/ (tools/v2/log.py), before any work.
- S1, door pilot: 5 minutes from the first contract to a build that refuses mutant 186.
- S2: 15 candidate rules asked of C on 528 sessions (tools/laws). Three are false as said (1n, 10n, 4), one half (6). Twelve proved in about 35 minutes; LAWS.md. What a rule can't do:
  cross Doom's state table, which is read at run time. So rules stand where a thing is decided, or on the player's record.
- An invariant on the whole Game opened 60 goals in 24 functions and was dropped; the one on Player opened 9 in 6.
- S3: plan of analysis and 300 new mutants frozen at 6661f9d (experiments/v2/PLAN.md); the batch runs from copies.
- S4, sound and music (T062, T063): play::sound, crates/sound. The calls to the sound card equal C's at the first comparison: 76 sessions, 297,863 calls; with exits, intermissions and
  endings 72 sessions, 28,501 calls. A planted error is noticed at the second call.
- Omission found in v1: the pause button of a demo. C stops the game; we went on. Ported; two demos with 192 and 59 presses equal C in state and sound.
- S4, saved games (T064): the format of p_saveg.c. On 76 sessions the file asked for by the demo's own button equals C's but for C's pointers, fields that C leaves uninitialised (a lift's
  oldstatus and a crusher's olddirection are new to the F-11 family) and ML_MAPPED; after loading either file in either program, the rest of the session is equal. 3 sessions don't save on either side.
- S4, automap (T065): crates/automap, proved at the first run. Frames equal C's on three sessions with keys (tools/keys/frames.py). C's renderer writes ML_MAPPED into the level; ours reports the lines.
- S4, menus, options, view sizes, low detail, gamma, cheats, title loop (T066, T067): crates/hud/src/menu.rt written again, View::resize, play::cheat, live and shim. tools/keys/suite.sh: 3,035 frames with keys,
  two known differences (one frame after the help page; one pixel in a small view). Freedoom's DEHACKED changes a cheat, now read. A scripted session goes from the title to a new game, saves, opens the map, loads and quits.
- S4, cooperative statistics (T068): eight three-player sessions through intermissions equal C's state on 12,000 tics; four of them compared frame by frame, 5,996 frames equal.
- X1's batch stopped at mutant 220 (a line in a table, above any function; the script failed). Rest run from the same copies.
- The owner read and approved the new paper and LAWS.md, and chose to publish the four papers together (lab/drafts/papers-as-a-set.md).
- Before the paper says that every comparison was tried on a planted defect: saved games (tools/save/planted.py: one armour point, written or read, is refused) and the automap (one zoom key missed: 150 of 299
  frames differ) hadn't been; now they are. Sound was (second call), menus were (DROP), and co-op and pause use comparisons planted before (tools/live/planted.sh, tools/sound/compare.py).
