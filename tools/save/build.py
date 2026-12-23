"""The instrumented oracle, able to load a saved game in the middle of a demo: RL_LOAD="TIC SLOT". Usage: build.py TARBALL OUT"""
import hashlib, pathlib, subprocess, sys
tar, out = (pathlib.Path(a).resolve() for a in sys.argv[1:3]); H = pathlib.Path(__file__).resolve().parents[1]
assert hashlib.sha256(tar.read_bytes()).hexdigest() == "1edcc41254bdc194beb0d33e267fae306556c4d24110a1d3d3f865717f25da23"
src = out / "src"; assert not src.exists(), f"{src} exists"; src.mkdir(parents=True); subprocess.run(["tar", "-xzf", tar, "-C", src, "--strip-components=1"], check=True)
subprocess.run(["patch", "-p1", "-s", "-i", H / "oracle/instrument.patch"], cwd=src, check=True); p = src / "src/doom/g_game.c"; t = p.read_text()
a = "    // do things to change the game state\n"; assert t.count(a) == 1
t = t.replace(a, '    { static int at = -2, slot; if (at == -2) { char *e = getenv("RL_LOAD"); at = -1; if (e) sscanf(e, "%d %d", &at, &slot); }\n'
              '      if (at == gametic) { at = -1; { extern void G_LoadGame(char *); G_LoadGame(P_SaveGameFile(slot)); } } }\n' + a)
a = "\t    G_DoLoadGame (); \n"; assert t.count(a) == 1; p.write_text(t.replace(a, a + "\t    demoplayback = true; usergame = false;\n"))
for cmd in (["cmake", "-S", ".", "-B", "build", "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_FLAGS=-O2 -g"], ["cmake", "--build", "build", "-j6", "--target", "chocolate-doom"]):
    r = subprocess.run(cmd, cwd=src, capture_output=True, text=True)
    if r.returncode: sys.exit((r.stdout + r.stderr)[-3000:])
(out / "chocolate-doom").write_bytes((src / "build/src/chocolate-doom").read_bytes()); (out / "chocolate-doom").chmod(0o755)
