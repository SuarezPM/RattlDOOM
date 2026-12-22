# What Doom hid

Generated from `data/ub-sites.jsonl` by `tools/what_doom_hid.py` (do not edit by hand). Each entry is a place where
Chocolate Doom 3.1.1 relies on undefined or implementation-defined C behaviour that the Rattle port had to make
explicit; see `tools/rl-ub-site.schema.json` for the fields.

**14 ledger entries**, covering **767 Rattle call sites** (`covers`, cross-checked against the
sources by `tests/test_ub_ledger.py`).

## By kind and semantics

| kind | semantics | entries | call sites |
|---|---|---|---|
| IDB-CAST | wrapping | 2 | 0 |
| IDB-DIV | saturating | 1 | 0 |
| OTHER | other | 2 | 0 |
| UB-ABS | wrapping | 1 | 10 |
| UB-OOB | other | 1 | 0 |
| UB-SHIFT | proved-in-range | 1 | 0 |
| UB-SHIFT | wrapping | 1 | 0 |
| UB-SOV | other | 1 | 0 |
| UB-SOV | wrapping | 2 | 757 |
| UB-UNINIT | zero-init | 2 | 0 |

## By subsystem

| subsystem | entries |
|---|---|
| fixed | 6 |
| play | 5 |
| render | 3 |

## Oracle impact

| oracle_impact | entries |
|---|---|
| needed-for-hash | 1 |
| none | 8 |
| unknown | 5 |

`needed-for-hash` means that any other choice changes the 70-frame hash; `unknown` means no reachable input on the
demo exercised the site, so the choice was not distinguished by the oracle.

## Five sites

### RL-UB-0008 — R_DrawColumn (UB-OOB, other, oracle impact: needed-for-hash)

C, `src/doom/r_draw.c:139`:

```c
  138 	//  using a lighting/special effects LUT.
  139 	*dest = dc_colormap[dc_source[(frac>>FRACBITS)&127]];
  140 	
```

Rattle, `crates/render/src/view.rt:451`:

```rust
  450                     }
  451                     // Past the end of the block (RL-UB-0008): the zone allocator puts the next block's 40-byte
  452                     // header there (whose pointers' top bytes, at 15 and 31, are 0 on x86-64), then that block's
```

The read runs past the 512-byte zone block of STEP6's composite. With Chocolate Doom's z_zone.c the next 40 bytes are the following block's header (the read bytes 15 and 31 are pointer top bytes, 0 on x86-64) and then that block's data, which is the next composite generated in the same frame. Emulating exactly that makes all 70 view windows pixel-equal; reads the model cannot place count as stray_reads. Without the emulation 25 pixels of row 99 differ in frames 2-16, and so does the BMP hash.

Run records: 01MAB6F1FZ24Q7MEC3QME408KF, 01MAC4V00VVNKM431H0YK8VFMJ.

### RL-UB-0001 — FixedMul (IDB-CAST, wrapping, oracle impact: unknown)

C, `src/m_fixed.c:38`:

```c
   37 {
   38     return ((int64_t) a * (int64_t) b) >> FRACBITS;
   39 }
```

Rattle, `crates/fixed/src/lib.rt:29`:

```rust
   28 {
   29     trunc_i32((a as i64) * (b as i64) >> 16)
   30 }
```

Implicit int64→int conversion of the product; trunc_i32 = two's complement mod 2^32 (specs.trunc32 = wrapped 32), proved.

Run records: 01MA9YR9MYF7JYZ9XP2V7H108K, 01MA9YRB22VPFNZJYEY3SXVVKM.

### RL-UB-0003 — FixedDiv (UB-ABS, wrapping, oracle impact: unknown)

C, `src/m_fixed.c:49`:

```c
   48 {
   49     if ((abs(a) >> 14) >= abs(b))
   50     {
```

Rattle, `crates/fixed/src/lib.rt:39`:

```rust
   38 {
   39     if (a.wrapping_abs() >> 14) >= b.wrapping_abs() || b == 0 {
   40         if (a < 0) != (b < 0) { i32::MIN } else { i32::MAX }
```

abs(INT_MIN) is UB; x86-64 gcc -O2 yields INT_MIN. wrapping_abs reproduces it. The 10^4-pair C comparison excludes a = INT_MIN. The port's other abs sites (r_main.c R_PointToDist/R_ScaleFromGlobalAngle/R_InitTextureMapping, r_things.c, r_plane.c, r_segs.c, p_maputl.c P_AproxDistance) use wrapping_abs, listed in covers.

Run records: 01MA9YR9MYF7JYZ9XP2V7H108K, 01MA9YRB22VPFNZJYEY3SXVVKM.

### RL-UB-0009 — P_DamageMobj (also r_segs.c:422 R_StoreWallRange rw_scalestep) (UB-SOV, wrapping, oracle impact: unknown)

C, `src/doom/p_inter.c:830`:

```c
  829 		
  830 	thrust = damage*(FRACUNIT>>3)*100/target->info->mass;
  831 
```

Rattle, `crates/play/src/lib.rt:4390`:

```rust
 4389                     let mass = info(t.mtype, 18);
 4390                     let mut thrust = if mass != 0 { damage.wrapping_mul(FRACUNIT >> 3).wrapping_mul(100).wrapping_div(mass) } else { 0 };
 4391                     if damage < 40 && damage > t.health && t.z.wrapping_sub(inf.z) > 64 * FRACUNIT && self.world.rng.p_random() & 1 != 0 {
```

INT_MIN / -1 overflows (UB in C, SIGFPE on x86-64 idiv); the port's wrapping_div returns INT_MIN instead. Division by zero is guarded as in C's callers (mass 0 → no thrust in the port; stop > start in R_StoreWallRange). Not reached on the demo.

Run records: 01MAC4TMVBPN4FWPA15GQF1TKX.

### RL-UB-0010 — R_CheckPlane (UB-SOV, other, oracle impact: none)

C, `src/doom/r_plane.c:292`:

```c
  291 
  292     for (x=intrl ; x<= intrh ; x++)
  293 	if (pl->top[x] != 0xff)
```

Rattle, `crates/render/src/view.rt:810`:

```rust
  809         // C: for (x = intrl; x <= intrh; x++) if (top[x] != 0xff) break; then `x > intrh` means none was found.
  810         // The search stops at intrh itself, so it never computes INT_MAX + 1 (RL-T032).
  811         let mut x = intrl;
```

With intrh = INT_MAX the C loop's x++ overflows (UB) and need not end. Making R_RenderBSPNode's call chain #[total] (RL-T032) needed a measure, so the search stops at intrh itself; same result for every reachable input. Two other loops were bounded for the same reason: draw_column stops at row 199 (put ignores rows past the screen) and R_AddSprites' thing list is cut after mobjs.len() steps (a cyclic list would not end in C).

Run records: 01MACC93RN5DW9BG50W0HV5WK1.

