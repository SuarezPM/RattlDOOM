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
