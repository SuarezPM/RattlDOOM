"""The instrumented oracle with scripted keys: RL_KEYS="TIC:KEY,TIC:-KEY,..." (doomkeys.h numbers; minus lets go). Usage: build.py TARBALL OUT"""
import hashlib, pathlib, subprocess, sys
tar, out = (pathlib.Path(a).resolve() for a in sys.argv[1:3]); H = pathlib.Path(__file__).resolve().parents[1]
assert hashlib.sha256(tar.read_bytes()).hexdigest() == "1edcc41254bdc194beb0d33e267fae306556c4d24110a1d3d3f865717f25da23"
src = out / "src"; assert not src.exists(), f"{src} exists"; src.mkdir(parents=True); subprocess.run(["tar", "-xzf", tar, "-C", src, "--strip-components=1"], check=True)
for x in ("instrument", "menukeys"): subprocess.run(["patch", "-p1", "-s", "-i", H / f"oracle/{x}.patch"], cwd=src, check=True)
p = src / "src/doom/d_main.c"; t = p.read_text(); a = "        event_t e = { ev_keydown, k, k, k };"; assert t.count(a) == 1
p.write_text(t.replace(a, "        event_t e = { k < 0 ? ev_keyup : ev_keydown, abs(k), abs(k), abs(k) };"))
p = src / "src/doom/g_game.c"; t = p.read_text(); a = "&& !singledemo"; assert t.count(a) == 1, t.count(a)
p.write_text(t.replace(a, '&& !singledemo && !getenv("RL_PLAY")'))   # RL_PLAY: keys reach the game, though a demo plays
t = p.read_text(); a = "    usergame = false; \n    demoplayback = true; "; assert t.count(a) == 1, t.count(a); p.write_text(t.replace(a, "    usergame = getenv(\"RL_PLAY\") != NULL; \n    demoplayback = true; "))
for cmd in (["cmake", "-S", ".", "-B", "build", "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_FLAGS=-O2 -g"], ["cmake", "--build", "build", "-j6", "--target", "chocolate-doom"]):
    r = subprocess.run(cmd, cwd=src, capture_output=True, text=True)
    if r.returncode: sys.exit((r.stdout + r.stderr)[-3000:])
(out / "chocolate-doom").write_bytes((src / "build/src/chocolate-doom").read_bytes()); (out / "chocolate-doom").chmod(0o755)
