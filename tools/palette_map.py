"""RL-T008: index → BGR map from the instrumented 8-bit buffers joined with the oracle BMPs; frame↔tic alignment.

BMP: 54-byte header, 320×200×3 BGR, bottom-up rows. vbuf: 70 frames × 64000 palette indices, top-down.
"""
import json
import sys
from pathlib import Path

W, H = 320, 200
ORACLE = Path(__file__).resolve().parents[1] / "oracle"


def bmp_pixels(path: Path) -> list[bytes]:
    data = path.read_bytes()[54:]
    rows = [data[r * W * 3:(r + 1) * W * 3] for r in range(H)]
    rows.reverse()  # bottom-up → top-down
    return [row[x * 3:x * 3 + 3] for row in rows for x in range(W)]


def gamma0() -> list[int]:
    """gammatable[0] from the pinned Chocolate Doom sources (src/tables.c), read from the instrumented build tree."""
    import re
    src = (Path(__file__).resolve().parents[2] / "lab/scratch/rl-build/a/src/tables.c").read_text()
    body = src[src.index("{", src.index("gammatable[5][256]")):]
    return [int(x) for x in re.findall(r"\b\d+\b", body[:body.index("};")])][:256]


def build(oracle: Path = ORACLE) -> dict:
    vbuf = (oracle / "trace.jsonl.vbuf").read_bytes()
    n = len(vbuf) // (W * H)
    trace = [json.loads(l) for l in (oracle / "trace.jsonl").read_text().splitlines()]
    frames = [r for r in trace if r["k"] == "frame"]
    assert n == len(frames) == 70, (n, len(frames))
    tables = json.loads((oracle / "trace.jsonl.tables.json").read_text())
    pal = tables["playpal"]
    g0 = gamma0()
    palettes = [[tuple(pal[p * 768 + i * 3:p * 768 + i * 3 + 3]) for i in range(256)] for p in range(len(pal) // 768)]
    per_frame = []
    for f in range(n):
        idx = vbuf[f * W * H:(f + 1) * W * H]
        px = bmp_pixels(oracle / "frames" / f"{f + 1}.bmp")
        m = {}
        for i, bgr in zip(idx, px):
            if m.setdefault(i, bgr) != bgr:
                raise AssertionError(f"frame {f + 1}: index {i} maps to two colors {m[i]} and {bgr}")
        # which PLAYPAL palette (identity transform, BGR order) explains this frame?
        cands = [p for p, P in enumerate(palettes) if all(bytes((g0[P[i][2]] & ~3, g0[P[i][1]] & ~3, g0[P[i][0]] & ~3)) == c for i, c in m.items())]
        per_frame.append({"frame": f + 1, "gametic": frames[f]["gametic"], "colors": len(m), "playpal_index": cands[0] if cands else None,
                          "map": {str(i): c.hex() for i, c in sorted(m.items())}})
    transform = "BMP (B,G,R) = gammatable[0][PLAYPAL[p][i].(b,g,r)] & ~3, palette p per frame (i_video.c:849-851, usegamma 0)" if all(x["playpal_index"] is not None for x in per_frame) else "unknown"
    return {"transform": transform, "frames": per_frame}


if __name__ == "__main__":
    r = build()
    (ORACLE / "palette_map.json").write_text(json.dumps({"transform": r["transform"], "frames": [{k: v for k, v in f.items() if k != "map"} | {"map": f["map"]} for f in r["frames"]]}))
    (ORACLE / "alignment.json").write_text(json.dumps([{"bmp": f["frame"], "gametic": f["gametic"], "playpal": f["playpal_index"]} for f in r["frames"]], indent=0))
    print(r["transform"], {f["playpal_index"] for f in r["frames"]})
