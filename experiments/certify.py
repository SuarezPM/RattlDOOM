"""Builds every accepted Rattle crate of OUT with Bazel, which checks its theorem and gives the verdict that a trial doesn't. Usage: certify.py OUT MODULE_DIR"""
import glob, json, pathlib, re, shutil, subprocess, sys
import run
out, mod = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]).resolve(); keys = []
for f in ("MODULE.bazel", ".bazelrc", ".bazelversion", "MODULE.bazel.lock"):
    if (run.X / "mod" / f).exists(): mod.mkdir(parents=True, exist_ok=True); shutil.copy(run.X / "mod" / f, mod / f)
for f in sorted(glob.glob(str(out / "*.json"))):
    o = json.load(open(f))
    if o["condition"] not in ("rattle", "blind", "contract") or not o["accepted"]: continue
    p = mod / o["key"].replace(".", "_"); shutil.rmtree(p, ignore_errors=True); keys.append(p.name)
    for q, b in o["rounds"][-1]["files"].items(): (p / q).parent.mkdir(parents=True, exist_ok=True); (p / q).write_text(b)
    (p / "BUILD.bazel").write_text('load("@rattle//bazel:rules.bzl", "rattle_library")\nrattle_library(name = "probe", deps = ["@rattle//library/std"])\n')
r = subprocess.run(["bazel", "build", "--keep_going", "--jobs=4", "--noshow_progress", *[f"//{k}:probe" for k in keys]], cwd=mod, capture_output=True, text=True)
bad = sorted(set(re.findall(r"//([\w]+):probe failed to build|Target //([\w]+):probe failed", r.stderr))); bad = sorted({a or b for a, b in bad})
res = {"crates": len(keys), "bazel_exit": r.returncode, "failed": bad, "axioms": sorted(set(re.findall(r"[^\n]*axiom[^\n]*", r.stderr)))[:10]}
json.dump(res, open(out.parent / "certify.json", "w"), indent=1); (out.parent / "certify.log").write_text(r.stderr); print(res)
