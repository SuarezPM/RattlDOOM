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
