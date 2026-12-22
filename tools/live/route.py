"""RL-T050 test driver: plays `rattlive WAD --pos` along a list of waypoints and records the session as a .lmp, for
sessions that a random bot cannot reach (level exits). It reads the telemetry rattlive writes after each frame (x, y,
angle, health, gamestate, gamemap), turns towards the next waypoint, runs, presses use once when blocked (doors, switches),
side-steps when stuck, and taps fire/use in the intermission to hurry it. It is test tooling: the trusted shim for
people is tools/live/shim.c.

Usage: python3 route.py RATTLIVE WAD OUT.lmp ROUTE [-skill N] [-tics N] [-after N]
-patient: let the intermission count to the end.
ROUTE is "E1M1" (built in below) or a file of "x y" lines. -after N: tics to play once the next map is reached.
"""
import math, struct, subprocess, sys

ROUTES = {
    # Freedoom: Phase 1 E1M1: start room east, the hall's south door, its west door, the L-shaped room north,
    # west to the octagon's door, then the exit switch on the octagon's west wall (special 11).
    'E1M1': [(-230, 240), (300, 260), (829, 330), (829, 514), (829, 700), (719, 1032), (541, 1032), (323, 1032),
             (323, 1605), (-230, 1585), (-226, 1397), (-226, 1299), (-345, 1299)],
}

def main():
    live, wad, out, route = sys.argv[1:5]
    opts = sys.argv[5:]
    skill = int(opts[opts.index('-skill') + 1]) - 1 if '-skill' in opts else 1
    tics = int(opts[opts.index('-tics') + 1]) if '-tics' in opts else 20000
    after = int(opts[opts.index('-after') + 1]) if '-after' in opts else 70
    patient = '-patient' in opts
    pts = ROUTES[route] if route in ROUTES else [tuple(map(float, l.split())) for l in open(route) if l.strip()]
    p = subprocess.Popen([live, wad, '--pos'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    header = bytes([109, skill, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0])
    rec = bytearray(header)
    p.stdin.write(header)
    F = 768 + 64000 + 24
    wp = 0; lastuse = -999; state = None; last = None; stuck = 0; side = 0; done_at = None; startmap = None; log = []
    for tic in range(tics):
        fwd = side_mv = turn = buttons = 0
        if state is not None:
            x, y, ang, health, gs, gmap = state
            if startmap is None:
                startmap = gmap
            if gs == 1:
                # Fresh fire presses hurry the intermission; -patient presses once every 400 tics, so the counts run out.
                buttons = 1 if tic % (400 if patient else 8) == 0 else 0
            elif gmap != startmap:
                if done_at is None:
                    done_at = tic
                if tic - done_at >= after:
                    break
            elif health <= 0:
                buttons = 2 if tic % 4 == 0 else 0          # respawn (the level reloads; start the route again)
                wp = 0
            elif wp < len(pts):
                tx, ty = pts[wp]
                dx, dy = tx - x / 65536, ty - y / 65536
                if math.hypot(dx, dy) < (20 if wp == len(pts) - 1 else 40):
                    wp += 1
                want = int(math.atan2(dy, dx) / (2 * math.pi) * 2 ** 32) & 0xffffffff
                diff = ((want - (ang & 0xffffffff) + 2 ** 31) & 0xffffffff) - 2 ** 31
                turn = max(-12, min(12, round(diff / 2 ** 24)))
                fwd = 0x32 if abs(diff) < 2 ** 32 / 12 else 0x08
                moved = last is not None and math.hypot(x - last[0], y - last[1]) > 65536 * 0.5
                stuck = 0 if moved else stuck + 1
                if stuck > 60:
                    side = 35
                    stuck = 0
                if side > 0:
                    side_mv = 0x28 if (tic // 70) % 2 else -0x28
                    side -= 1
                # Use once when blocked, then leave it: a second press on a moving door reverses it (EV_VerticalDoor).
                if stuck >= 6 and tic - lastuse > 70:
                    buttons |= 2
                    lastuse = tic
            else:
                # At the switch: face west and press use.
                diff = ((2 ** 31 - (ang & 0xffffffff) + 2 ** 31) & 0xffffffff) - 2 ** 31
                turn = max(-12, min(12, round(diff / 2 ** 24)))
                buttons = 2 if tic % 6 == 0 else 0
            last = (x, y)
            log.append((tic, x // 65536, y // 65536, health, gs, gmap, wp))
        cmd = struct.pack('<bbBB', fwd, side_mv, turn & 0xff, buttons)
        rec += cmd
        p.stdin.write(cmd); p.stdin.flush()
        if tic >= 1:
            f = p.stdout.read(F)
            if len(f) < F:
                print('rattlive stopped at tic', tic); break
            state = struct.unpack('<iiiiii', f[-24:])
    rec.append(0x80)
    p.stdin.write(b'\x80'); p.stdin.close(); p.wait()
    open(out, 'wb').write(rec)
    for r in log[::200] + log[-3:]:
        print(*r)
    print('tics', len(rec[13:-1]) // 4, 'next map reached at tic', done_at)

main()
