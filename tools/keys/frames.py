"""The playable program against C with the same keys over a playing demo: every frame's 64,000 palette indices. Keys go to C by RL_KEYS and to us as
records before the same tic. Pixels that differ also without keys (F-18, uninitialised composites) are set aside, and so is the face when a menu
was open (its sounds draw M_Random in C). Usage: frames.py LMP WAD TICS KEYS [menu]     KEYS: TIC:KEY or TIC:-KEY, by commas"""
import os, pathlib, subprocess, sys, tempfile
RL = pathlib.Path(__file__).resolve().parents[2]; CFG = RL / "../../rattle/x86-model/x86-examples/doom/doom.cfg"
def c_frames(lmp, wad, keys, cfg="", menu=False):
    with tempfile.TemporaryDirectory(dir=RL / "work") as d:
        d = pathlib.Path(d); (d / "x.lmp").write_bytes(lmp); (d / "e.cfg").write_text(CFG.read_text() + cfg); e = dict(HOME=".", SDL_VIDEODRIVER="dummy", SDL_NO_SIGNAL_HANDLERS="1", RL_TRACE=str(d / "t"))
        e["RL_PLAY"] = "1"
        if keys: e["RL_KEYS"] = ",".join(f"{t}:{k}" for t, k in keys)
        subprocess.run(["setarch", "-R", RL / "work/keys/chocolate-doom", "-iwad", wad, "-mmap", "-nosound", "-nogui", "-config", CFG.resolve(), "-extraconfig", d / "e.cfg", "-timedemo", "x"], cwd=d, env=e, capture_output=True, timeout=300)
        return (d / "t.vbuf").read_bytes()
def our_frames(lmp, wad, keys, menu, live=RL / "bazel-bin/live/rattlive.unproved", blocks=10, dir="/nonexistent"):
    s = bytearray([8, 8, 1, 0, blocks - 3, 5, 0, 0]) + lmp[:13]; p = sum(1 for x in lmp[9:13] if x); n = (len(lmp) - 13) // (4 * p); j = 0; keys = sorted(keys, key=lambda x: x[0])
    for t in range(n):
        while j < len(keys) and keys[j][0] <= t:
            k = keys[j][1]; s += bytes([129, abs(k), int(k > 0), abs(k) if 32 <= abs(k) < 127 else 0]); j += 1
        s += lmp[13 + 4 * p * t:13 + 4 * p * (t + 1)]
    out = subprocess.run([live, wad, "--menu", dir], input=bytes(s) + b"\x80", capture_output=True, timeout=300).stdout; at = 0; fr = []; H = 768 + 64000 + 16
    while at + H + 2 <= len(out): fr.append((out[at:at + 768], out[at + 768:at + 64768])); at += H + 2 + 6 * (out[at + H] | out[at + H + 1] << 8)
    return [f[1] for f in fr]
def compare(lmp, wad, keys, menu=False, cfg="", drop=None):
    c = c_frames(lmp, wad, keys, cfg, menu); o = our_frames(lmp, wad, [k for i, k in enumerate(keys) if i != drop], menu); n = min(len(o), len(c) // 64000); diff = {}
    for i in range(n):
        a = o[i][:64000]; b = c[64000 * i:64000 * i + 64000]
        if a != b: diff[i] = [k for k in range(64000) if a[k] != b[k] and not (menu and k // 320 >= 168 and 143 <= k % 320 < 179)]
    return n, len(c) // 64000, {i: v for i, v in diff.items() if v}
if __name__ == "__main__":
    lmp = pathlib.Path(sys.argv[1]).read_bytes(); lmp = lmp[:13 + 4 * int(sys.argv[3])] + b"\x80"; wad = pathlib.Path(sys.argv[2]).resolve(); menu = "menu" in sys.argv[5:]
    # DROP=i: we miss key i, a planted defect
    keys = [tuple(map(int, k.split(":"))) for k in sys.argv[4].split(",") if k]; n, nc, d = compare(lmp, wad, keys, menu, drop=int(os.environ["DROP"]) if "DROP" in os.environ else None); base = compare(lmp, wad, [], menu)[2] if d else {}
    bad = {i: [p for p in v if p not in base.get(i, [])] for i, v in d.items()}; bad = {i: v for i, v in bad.items() if v}
    for i in sorted(bad)[:5]: v = bad[i]; print(f"frame {i + 1}: {len(v)} pixels, first at {v[0] % 320},{v[0] // 320}, rows {min(p // 320 for p in v)}-{max(p // 320 for p in v)}")
    print(f"{n} frames (C {nc}), {len(bad)} differ"); sys.exit(bool(bad) or n < 10)
