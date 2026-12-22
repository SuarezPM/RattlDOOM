"""RL-T052: what proofs cost at run time on a whole demo. `rattlive WAD < DEMO1` (7117 tics, every frame drawn and written
to a pipe that is read and hashed) with the proved binary and with the same program built without proofs at O3,
interleaved. Both must write the same bytes. Usage: perf_long.py PROVED UNPROVED WAD DEMO.lmp OUT.jsonl [RUNS]"""
import hashlib, json, os, resource, statistics, subprocess, sys, time
proved, unproved, wad, lmp, out = sys.argv[1:6]; runs = int(sys.argv[6]) if len(sys.argv) > 6 else 5
demo = open(lmp, 'rb').read(); rows = []
for k in range(1, runs + 1):
    for v, b in (("unproved-o3", unproved), ("proved", proved)):
        c0 = resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime; t0 = time.perf_counter()
        p = subprocess.run([b, wad], input=demo, stdout=subprocess.PIPE)
        wall = time.perf_counter() - t0; user = resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime - c0
        rows.append(dict(variant=v, run=k, wall_s=round(wall, 3), user_s=round(user, 3), frames=len(p.stdout) // 64768,
                         sha256=hashlib.sha256(p.stdout).hexdigest(), exit=p.returncode, run_id=os.environ.get("LAB_RUN_ID")))
        print({k: x for k, x in rows[-1].items() if k != 'sha256'}, flush=True)
open(out, 'w').write(''.join(json.dumps(r) + '\n' for r in rows))
m = {v: statistics.median(r['user_s'] for r in rows if r['variant'] == v) for v in ("proved", "unproved-o3")}
print('median user s', m, 'ratio', round(m['proved'] / m['unproved-o3'], 2), 'same bytes', len({r['sha256'] for r in rows}) == 1)
sys.exit(0 if len({r['sha256'] for r in rows}) == 1 and all(r['exit'] == 0 for r in rows) else 1)
