"""How visible each trap is: patches the excerpt into the program it seems to mean and counts the test inputs that tell the two apart.
Usage: naive.py WORK (after oracle.py WORK)"""
import pathlib, subprocess, sys, json
import tasks
H = pathlib.Path(__file__).resolve().parent; W = pathlib.Path(sys.argv[1])
N = {
 "fixed_div": [("abs(a) >> 14) >= abs(b)", "llabs(a) >> 14) >= llabs(b)")],
 "divline_side": [("x==node->y", "y==node->y")],
 "radius_blocks": [("32*FRACUNIT", "32")],
 "draw_column": [("count += position;", "count += position; source -= position;")],
 "tex_anim": [("+ i)%", "+ i-anim->basepic)%")],
 "move_plane": [("crush == true", "crush")],
 "next_floor": [("height = other->floorheight;\n            }", "}")],
 "xy_steps": [("xmove > MAXMOVE/2 || ymove > MAXMOVE/2", "abs(xmove) > MAXMOVE/2 || abs(ymove) > MAXMOVE/2")],
}
N2 = {"xy_steps": [("P_ExplodeMissile (mo);", "{P_ExplodeMissile (mo); break;}")], "move_plane": [("return pastdest;", "return flag ? crushed : pastdest;")]}
res = {}; show = {}
for i, D in enumerate((N, N2)):
    for n, subs in D.items():
        c = (H / "tasks" / f"{n}.c").read_text()
        for a, b in subs: assert a in c, (n, a); c = c.replace(a, b)
        src = (W / f"{n}.oracle.c").read_text().replace(f'#include "{n}.c"', c).replace("I_Error(...) abort()", "I_Error(...) return -7")
        (W / "naive.c").write_text(src); subprocess.run(["gcc", "-O2", "-fwrapv", "-w", W / "naive.c", "-o", W / "naive"], check=True)
        got = subprocess.run([W / "naive"], input=(W / f"{n}.in").read_bytes(), capture_output=True).stdout; want = (W / f"{n}.out").read_bytes()
        k = 4 * tasks.nout(tasks.T[n]); dd = [j // k for j in range(0, len(want), k) if got[j:j + k] != want[j:j + k]]; d = len(dd); show.setdefault(n, []).append(dd)
        res[f"{n}{'' if i == 0 else '/2'}"] = d; print(n, i + 1, "differs on", d, "of", len(want) // k)
json.dump(res, open(W / "naive.json", "w"))
import random
pick = {}
for n in tasks.T:
    r = random.Random(n); p = r.sample(range(4000), 40)
    for dd in show.get(n, []): p += r.sample(dd, min(len(dd), 20 // len(show[n])))
    pick[n] = sorted(set(p))
json.dump(pick, open(W / "specpick.json", "w"))
