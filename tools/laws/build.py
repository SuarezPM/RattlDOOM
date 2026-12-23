"""Builds Chocolate Doom 3.1.1 with tools/laws/rl_rules.c. Usage: build.py TARBALL OUT   (about a minute; no network)"""
import pathlib, re, subprocess, sys, hashlib
tar, out = (pathlib.Path(a).resolve() for a in sys.argv[1:3]); H = pathlib.Path(__file__).resolve().parent
assert hashlib.sha256(tar.read_bytes()).hexdigest() == "1edcc41254bdc194beb0d33e267fae306556c4d24110a1d3d3f865717f25da23"
src = out / "src"; assert not src.exists(), f"{src} exists"; src.mkdir(parents=True); subprocess.run(["tar", "-xzf", tar, "-C", src, "--strip-components=1"], check=True)
D = src / "src/doom"
W = {"p_doors.c": ["EV_VerticalDoor", "EV_DoLockedDoor", "T_VerticalDoor"], "p_inter.c": ["P_GiveCard", "P_DamageMobj", "P_KillMobj"], "p_map.c": ["P_RadiusAttack"], "p_user.c": ["P_PlayerThink"],
     "p_pspr.c": ["A_FirePistol", "A_FireShotgun", "A_FireShotgun2", "A_FireCGun", "A_FireMissile", "A_FirePlasma", "A_FireBFG"], "s_sound.c": ["S_StartSound"], "d_main.c": ["D_Display"]}
for f, names in W.items():
    t = (D / f).read_text()
    for n in names:
        t, k = re.subn(rf"^((?:void|int|boolean)[ \t]+)?{n}(?=\s*\([^;{{]*\)\s*\{{)", rf"\g<1>{n}_rl", t, flags=re.M); assert k == 1, (f, n, k)
    (D / f).write_text("void P_DamageMobj();\n"[:0] + t)
g = (D / "g_game.c").read_text(); a = "\tD_PageTicker (); \n\tbreak;\n    }        \n"; assert g.count(a) == 1
(D / "g_game.c").write_text(g.replace(a, a + "    { void RL_RulesTic(void); RL_RulesTic(); }\n"))
(D / "rl_rules.c").write_text((H / "rl_rules.c").read_text()); c = (D / "CMakeLists.txt").read_text()
(D / "CMakeLists.txt").write_text(c.replace("            p_ceilng.c", "            rl_rules.c\n            p_ceilng.c", 1))
for cmd in (["cmake", "-S", ".", "-B", "build", "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_FLAGS=-O2 -g -Wno-implicit-function-declaration"], ["cmake", "--build", "build", "-j8", "--target", "chocolate-doom"]):
    p = subprocess.run(cmd, cwd=src, capture_output=True, text=True)
    if p.returncode: sys.exit((p.stdout + p.stderr)[-3000:])
(out / "chocolate-doom").write_bytes((src / "build/src/chocolate-doom").read_bytes()); (out / "chocolate-doom").chmod(0o755)
