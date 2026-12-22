"""For the film: plays levels like someone who wants a good shot. Aims at the nearest monster in sight, favours one weapon
per seed (rockets, shotgun, chaingun, plasma, BFG), circles, chases pickups, explores when nothing is in sight. Writes ordinary demos (.lmp) and, per tic, what
happened, so that the best moments can be found. Usage: pilot.py DIRECTOR WAD OUTDIR TICS JOBS EPISODE:MAP:SKILL:SEED..."""
import json, math, random, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
director, wad, out, tics, jobs = sys.argv[1:4] + [int(sys.argv[4]), int(sys.argv[5])]
N = 16 + 32 + 32

def play(spec):
    e, m, skill, seed = map(int, spec.split(':')); rng = random.Random(seed * 1000 + e * 10 + m)
    p = subprocess.Popen([director, wad], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    head = bytes([109, skill, e, m, 0, 0, 0, 0, 0, 1, 0, 0, 0]); rec = bytearray(head); p.stdin.write(head)
    s = None; log = []; strafe = 1; strafe_left = 0; wander = 0.0; stuck = 0; last = (0, 0); use_wait = 0; want = 0; carry = 0.0; chased = {}; panic = 0; changed = -99
    for t in range(tics):
        fwd = side = turn = btn = 0
        if s and s[6] == 0:
            x, y, ang, hp, weapon, kills = s[0] / 65536, s[1] / 65536, (s[2] & 0xffffffff) / 2 ** 32 * 360, s[3], s[4], s[5]
            shells, cells, rockets = s[9], s[10], s[11]; owned = s[12]
            mon = [s[16 + 4 * k:20 + 4 * k] for k in range(8) if s[18 + 4 * k] >= 0]; item = [s[48 + 4 * k:52 + 4 * k] for k in range(8) if s[50 + 4 * k] >= 0]
            rel = lambda o: ((math.degrees(math.atan2(o[1] / 65536 - y, o[0] / 65536 - x)) - ang + 540) % 360 - 180, math.hypot(o[0] / 65536 - x, o[1] / 65536 - y))
            if hp <= 0:
                btn = 2 if t % 20 == 0 else 0
            else:
                moved = math.hypot(x - last[0], y - last[1]); stuck = stuck + 1 if moved < 1.5 else 0; last = (x, y)
                if mon:
                    a, d = min((rel(o) for o in mon), key=lambda r: r[1] + abs(r[0]) * 3)
                    want = a; crowd = len(mon)
                    if t - changed > 40:
                        has = lambda w: owned >> w & 1
                        best = {0: 4 if rockets and d > 150 and has(4) else 2, 1: 2, 2: 3, 3: 5 if cells and has(5) else 3,
                                4: 6 if cells >= 40 and crowd >= 2 and has(6) else 5 if cells and has(5) else 3}[seed % 5]
                        if best == 2 and not (shells and has(2)): best = 3 if has(3) else 1
                        if best != weapon and owned >> best & 1: btn |= 4 | (best << 3); changed = t
                    if abs(a) < (5 if d > 300 else 9): btn |= 1
                    strafe_left -= 1
                    if strafe_left <= 0: strafe = rng.choice((-1, 1)); strafe_left = rng.randint(18, 50)
                    side = 40 * strafe; fwd = 50 if d > 420 else -40 if d < 170 else 15
                    if stuck > 6: strafe = -strafe; stuck = 0
                else:
                    # Leave what lies underfoot (it cannot be taken: full) and what was chased too long.
                    near = []
                    for o in item:
                        key = (o[0], o[1]); r = rel(o); chased[key] = chased.get(key, 0) + 1
                        if r[1] > 48 and chased[key] < 160: near.append(r)
                    if near and panic <= 0:
                        want, d = min(near, key=lambda r: r[1])
                        if stuck > 25: panic = 90
                    else:
                        wander += rng.gauss(0, 0.6); wander = max(-3, min(3, wander * 0.97)); want = wander
                    fwd = 50; panic -= 1
                    if stuck > 5:
                        if use_wait <= 0: btn |= 2; use_wait = 60
                        elif stuck > 30: wander = rng.choice((-1, 1)) * 60; want = wander; stuck = 0; wander /= 30
                    use_wait -= 1
                turn_f = max(-9.0, min(9.0, want * 0.35)) + carry; unit = 360 / 256; turn = round(turn_f / unit); carry = turn_f - turn * unit
                want -= turn * unit
        elif s and s[6] == 1:
            btn = 1 if t % 12 == 0 else 0
        c = struct.pack('<bbBB', fwd, max(-50, min(50, side)), turn & 255, btn); rec += c; p.stdin.write(c); p.stdin.flush()
        b = p.stdout.read(4 * N)
        if len(b) < 4 * N: break
        s = struct.unpack('<%di' % N, b)
        log.append((s[3], s[4], s[5], s[6], s[7], s[13], s[15], sum(s[18 + 4 * k] >= 0 for k in range(8)), btn & 1, turn))
    rec.append(128); p.stdin.close(); p.wait(); name = f'{out}/E{e}M{m}-k{skill}-s{seed}'
    open(name + '.lmp', 'wb').write(rec); json.dump(log, open(name + '.json', 'w'))
    return name.split('/')[-1], len(log), max((r[2] for r in log), default=0), sum(1 for a, b in zip(log, log[1:]) if a[0] > 0 >= b[0]), max((r[6] for r in log), default=0)

for r in ThreadPoolExecutor(jobs).map(play, sys.argv[6:]): print('%-16s tics %d kills %d deaths %d most in the air %d' % r, flush=True)
