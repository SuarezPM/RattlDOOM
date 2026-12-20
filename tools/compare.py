"""RL-FR-006: compare two traces (and optionally two frame dirs); report the first divergent tic, field and frame."""
import json
import sys
from pathlib import Path


def flatten(d, prefix=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flatten(v, f"{prefix}{k}."))
        else:
            out[f"{prefix}{k}"] = v
    return out


def first_divergence(a: Path, b: Path, frames_a: Path | None = None, frames_b: Path | None = None) -> dict | None:
    ta = [json.loads(l) for l in Path(a).read_text().splitlines()]
    tb = [json.loads(l) for l in Path(b).read_text().splitlines()]
    for n, (x, y) in enumerate(zip(ta, tb)):
        fx, fy = flatten(x), flatten(y)
        fx.pop("bmp_sha256", None)
        fy.pop("bmp_sha256", None)
        for k in sorted(set(fx) | set(fy)):
            if fx.get(k) != fy.get(k):
                return {"record": n, "kind": x.get("k"), "gametic": x.get("gametic"), "field": k, "a": fx.get(k), "b": fy.get(k)}
    if len(ta) != len(tb):
        return {"record": min(len(ta), len(tb)), "kind": "length", "a": len(ta), "b": len(tb)}
    if frames_a and frames_b:
        for i in range(1, 71):
            pa, pb = Path(frames_a) / f"{i}.bmp", Path(frames_b) / f"{i}.bmp"
            if pa.read_bytes() != pb.read_bytes():
                return {"frame": i, "kind": "bmp"}
    return None


if __name__ == "__main__":
    d = first_divergence(*sys.argv[1:5])
    print(json.dumps(d) if d else "identical")
    sys.exit(1 if d else 0)
