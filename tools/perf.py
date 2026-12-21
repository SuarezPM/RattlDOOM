"""RL-T035: native timedemo wall time, 10 runs each, interleaved: rattloom-o3 (//app:rattloom.unproved), rattloom-proved
(//app:rattloom) and Chocolate Doom 3.1.1 as Ubuntu builds it with gcc (x86-examples/doom's package, run as run.sh's
NATIVE=1 does). Every run plays run.sh's demo and writes its 70 frames; the frame hash is checked each time.
Usage: perf.py WORKDIR OUT.jsonl [RUNS], with the two rattloom binaries copied to WORKDIR/../bin. Meant to run inside `lab run --trust untrusted` (the package is downloaded)."""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

PROJ = Path("/home/thelinconx/Proyectos/project_rattle")
RL = PROJ / "workspaces/rattloom"
DOOM = PROJ / "rattle/x86-model/x86-examples/doom"
ROOT = DOOM / "work/root"
WAD = ROOT / "usr/share/games/doom/freedoom1.wad"
LIBS = ROOT / "usr/lib/x86_64-linux-gnu"
WANT = "fe6663a52069eca620675ae3cc4332968747e571b0226b7d8f9f03a14ab6bcf8"
W, OUT, RUNS = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 10


def demo(d: Path) -> None:
    w = WAD.read_bytes()
    (d / "demo.lmp").write_bytes(w[10629036:10629036 + 13 + 4 * 71] + b"\x80")


def frames_hash(d: Path, choco: bool) -> str:
    if choco:
        shots = sorted(p.name for p in d.glob("SDL_window*"))[-70:]
        for n, name in enumerate(shots, 1):
            (d / name).rename(d / f"{n}.bmp")
    names = [f"{n}.bmp" for n in range(1, 10)] + [f"{n}.bmp" for n in range(10, 71)]
    return hashlib.sha256(b"".join((d / n).read_bytes() for n in names)).hexdigest()


def run(variant: str, k: int) -> dict:
    d = W / f"{variant}-{k}"
    subprocess.run(["rm", "-rf", str(d)], check=True)
    d.mkdir(parents=True)
    demo(d)
    if variant == "chocolate-doom-gcc":
        cmd = [str(LIBS / "ld-linux-x86-64.so.2"), "--inhibit-cache", "--library-path", str(LIBS), str(ROOT / "usr/games/chocolate-doom"),
               "-iwad", str(WAD), "-mmap", "-nosound", "-nogui", "-geometry", "320x200", "-config", str(DOOM / "doom.cfg"),
               "-extraconfig", str(DOOM / "doom.cfg"), "-timedemo", "demo"]
        env = {"HOME": ".", "SDL_VIDEODRIVER": "offscreen", "SDL_VIDEO_OFFSCREEN_SAVE_FRAMES": "1",
               "SDL_FRAMEBUFFER_ACCELERATION": "0", "SDL_NO_SIGNAL_HANDLERS": "1"}
    else:
        b = W.parent / "bin" / ("rattloom.unproved" if variant == "rattloom-o3" else "rattloom")  # copies of bazel-bin/app
        cmd, env = [str(b), str(WAD), "demo.lmp"], {}
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=d, env=env, capture_output=True)
    wall = time.perf_counter() - t0
    h = frames_hash(d, variant == "chocolate-doom-gcc")
    row = {"variant": variant, "run": k, "wall_s": round(wall, 4), "exit": p.returncode, "frames_sha256_ok": h == WANT,
           "run_id": os.environ.get("LAB_RUN_ID")}
    subprocess.run(["rm", "-rf", str(d)], check=True)
    return row


rows = []
for k in range(1, RUNS + 1):
    for v in ("rattloom-o3", "rattloom-proved", "chocolate-doom-gcc"):
        rows.append(run(v, k))
        print(json.dumps(rows[-1]), flush=True)
OUT.write_text("".join(json.dumps(r) + "\n" for r in rows))
bad = [r for r in rows if not r["frames_sha256_ok"] or r["exit"] != 255]
sys.exit(1 if bad else 0)
