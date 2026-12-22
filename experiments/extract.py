"""Writes tasks/NAME.c (the excerpt an agent sees, verbatim from Chocolate Doom 3.1.1) from the pinned source tree.
Usage: extract.py CHOCOLATE_SRC"""
import re, sys, pathlib
S = pathlib.Path(sys.argv[1]); T = pathlib.Path(__file__).parent / "tasks"
def fn(file, name):
    L = (S / file).read_text().split("\n")
    i = next(i for i, l in enumerate(L) if re.search(rf"(^|[ *]){name}\s*(\(|$)", l) and not l.rstrip().endswith(";") and not l.startswith("//"))
    while L[i - 1].strip() and not L[i - 1].startswith("//") and L[i-1][0] not in "}#": i -= 1
    j = next(j for j in range(i, len(L)) if L[j].startswith("}"))
    return "\n".join(L[i:j + 1])
def part(file, a, b):
    t = (S / file).read_text(); i = t.index(a); return t[i:t.index(b, i)].rstrip()
D = "typedef int fixed_t;\n#define FRACBITS 16\n#define FRACUNIT (1<<FRACBITS)\n"
B = "typedef int boolean;  /* true is 1, false is 0 */\n"
FM = fn("m_fixed.c", "FixedMul"); FD = fn("m_fixed.c", "FixedDiv")
iv = fn("doom/p_maputl.c", "P_InterceptVector"); iv = iv[:iv.index("#else")].replace("#if 1\n", "") + "}"
xy = part("doom/p_mobj.c", "    xmove = mo->momx;", "    // slow down")
clamp = part("doom/p_mobj.c", "    if (mo->momx > MAXMOVE)", "    xmove = mo->momx;")
anim = part("doom/p_spec.c", "	for (i=anim->basepic ;", "    //	ANIMATE LINE")
anim = anim.rstrip().removesuffix("}").rstrip()
out = {
 "fixed_div": D + FD,
 "divline_side": D + fn("doom/p_sight.c", "P_DivlineSide"),
 "radius_blocks": D + "#define MAPBLOCKSHIFT\t(FRACBITS+7)\n#define MAXRADIUS\t\t32*FRACUNIT\n\n" + fn("doom/p_map.c", "P_RadiusAttack"),
 "draw_column": fn("doom/r_data.c", "R_DrawColumnInCache"),
 "tex_anim": anim,
 "move_plane": D + B + "typedef enum { ok, crushed, pastdest } result_e;\n\n" + fn("doom/p_floor.c", "T_MovePlane"),
 "next_floor": D + "#define MAX_ADJOINING_SECTORS 20\n\n" + fn("doom/p_spec.c", "P_FindNextHighestFloor"),
 "xy_steps": D + "#define MAXMOVE (30*FRACUNIT)\n\n" + clamp + "\n" + xy,
 "point_on_side": D + FM + "\n\n" + fn("doom/r_main.c", "R_PointOnSide"),
 "intercept_vector": D + FM + "\n\n" + FD + "\n\n" + iv,
 "box_side": D + FM + "\n\n" + fn("doom/p_maputl.c", "P_PointOnLineSide") + "\n\n" + fn("doom/p_maputl.c", "P_BoxOnLineSide"),
 "give_ammo": B + fn("doom/p_inter.c", "P_GiveAmmo"),
 "clip_solid": fn("doom/r_bsp.c", "R_ClipSolidWallSegment"),
 "make_spans": fn("doom/r_plane.c", "R_MakeSpans"),
 "slope_div": "#define SLOPERANGE 2048\n\n" + fn("tables.c", "SlopeDiv"),
 "missile_range": D + B + fn("doom/p_maputl.c", "P_AproxDistance") + "\n\n" + fn("doom/p_enemy.c", "P_CheckMissileRange"),
}
snd = fn("doom/s_sound.c", "S_AdjustSoundParams")
a = snd.index("    // angle of source to listener"); b = snd.index("    // volume calculation")
out["sound_volume"] = D + "#define S_CLIPPING_DIST (1200 * FRACUNIT)\n#define S_CLOSE_DIST (200 * FRACUNIT)\n#define S_ATTENUATOR ((S_CLIPPING_DIST - S_CLOSE_DIST) >> FRACBITS)\n\n" + snd[:a] + "    /* the stereo separation is left out here */\n\n" + snd[b:]
out["idle_thinker"] = D + "#define TICRATE 35\n\n" + part("doom/p_mobj.c", "    // cycle through states,", "\n}\n\n\n//\n// P_SpawnMobj")
for k, v in out.items(): (T / f"{k}.c").write_text(v + "\n")
print(len(out), "excerpts")
