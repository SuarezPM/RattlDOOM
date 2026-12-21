"""RL-T028: fuzz E1M1's lumps through the port (tools/vectors/fuzzmain). Run it sandboxed (lab run --trust untrusted).
Usage: fuzz_maps.py WORKDIR N SEED. Each case writes 1–8 bytes (random, boundary, or a whole 16-bit field) into one
E1M1 lump. Outcomes: `rejected` (load_checked refused), `ran` (demo played to its end), `crash` (the driver died on the
case), `hang` (no answer within the chunk's time). Writes WORKDIR/fuzz.jsonl and prints the counts."""
import json
import os
import random
import struct
import subprocess
import sys
from collections import Counter
from pathlib import Path

W, N, SEED = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
RATTLE_ROOT = Path(os.environ.get("RATTLE_ROOT", Path(__file__).resolve().parents[3] / "rattle"))
WAD = str(RATTLE_ROOT / "x86-model/x86-examples/doom/work/root/usr/share/games/doom/freedoom1.wad")
LUMPS = [b"THINGS", b"LINEDEFS", b"SIDEDEFS", b"VERTEXES", b"SEGS", b"SSECTORS", b"NODES", b"SECTORS", b"REJECT", b"BLOCKMAP"]
RECORD = {b"THINGS": 10, b"LINEDEFS": 14, b"SIDEDEFS": 30, b"VERTEXES": 4, b"SEGS": 12, b"SSECTORS": 4, b"NODES": 28,
          b"SECTORS": 26, b"REJECT": 1, b"BLOCKMAP": 2}
CHUNK, CHUNK_TIMEOUT = 50, 600

wad = open(WAD, "rb").read()
n, off = struct.unpack("<4xII", wad[:12])
dirs = [(*struct.unpack("<II", wad[off + 16 * i:off + 16 * i + 8]), wad[off + 16 * i + 8:off + 16 * i + 16].rstrip(b"\0")) for i in range(n)]
m = [d[2] for d in dirs].index(b"E1M1")
lump = {name: (pos, size) for pos, size, name in dirs[m + 1:m + 11]}


def case(i: int) -> dict:
    r = random.Random(SEED * 1_000_003 + i)
    name = r.choice(LUMPS)
    pos, size = lump[name]
    patches = []
    kind = r.choice(["bytes", "boundary", "field16"])
    if kind == "field16" and size >= 2:
        rec = RECORD[name]
        at = pos + r.randrange(max(1, size // rec)) * rec + 2 * r.randrange(max(1, rec // 2))
        v = r.choice([0, 1, 0x7FFF, 0x8000, 0xFFFF, r.randrange(65536)])
        patches = [(at, v & 0xFF), (at + 1, v >> 8)]
    else:
        for _ in range(r.randint(1, 8)):
            v = r.randrange(256) if kind == "bytes" else r.choice([0, 0x7F, 0x80, 0xFF])
            patches.append((pos + r.randrange(max(1, size)), v))
    return {"id": i, "lump": name.decode(), "kind": kind, "patches": patches}


cases = [case(i) for i in range(N)]
results: dict[int, dict] = {}
todo = list(range(N))
while todo:
    chunk = todo[:CHUNK]
    lines = "".join(f"{c['id']} {len(c['patches'])} " + " ".join(f"{a} {b}" for a, b in c["patches"]) + "\n" for c in (cases[i] for i in chunk))
    try:
        p = subprocess.run([str(W / "fuzzmain"), WAD, str(W / "demo.lmp")], input=lines.encode(), capture_output=True, timeout=CHUNK_TIMEOUT)
        out, rc, timed_out = p.stdout.decode(), p.returncode, False
    except subprocess.TimeoutExpired as e:
        out, rc, timed_out = (e.stdout or b"").decode(), None, True
    done = set()
    for line in out.splitlines():
        parts = line.split()
        i = int(parts[0])
        results[i] = {**cases[i], "outcome": parts[1], "detail": " ".join(parts[2:])}
        done.add(i)
    rest = [i for i in chunk if i not in done]
    if rest:  # the first unanswered case is the one that crashed or hung; resume after it
        bad = rest[0]
        results[bad] = {**cases[bad], "outcome": "hang" if timed_out else "crash", "detail": f"rc={rc} {p.stderr.decode()[-300:] if not timed_out else ''}"}
        todo = rest[1:] + todo[CHUNK:]
    else:
        todo = todo[CHUNK:]
    print(f"{len(results)}/{N}", Counter(r["outcome"] for r in results.values()), flush=True)
with open(W / "fuzz.jsonl", "w") as fh:
    for i in range(N):
        fh.write(json.dumps(results[i]) + "\n")
c = Counter(r["outcome"] for r in results.values())
print(json.dumps({"cases": N, "seed": SEED, **c}))
print(f"fuzz_crashes={c.get('crash', 0)}\nfuzz_hangs={c.get('hang', 0)}\nfuzz_cases={N}\nfuzz_seed={SEED}", file=open(W / "metrics.txt", "w"))
sys.exit(1 if c.get("crash") or c.get("hang") else 0)
