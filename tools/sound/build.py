"""Chocolate Doom 3.1.1 with the logging sound card of rl_sound.h. Usage: build.py TARBALL OUT"""
import hashlib, pathlib, re, subprocess, sys
tar, out = (pathlib.Path(a).resolve() for a in sys.argv[1:3]); H = pathlib.Path(__file__).resolve().parent
assert hashlib.sha256(tar.read_bytes()).hexdigest() == "1edcc41254bdc194beb0d33e267fae306556c4d24110a1d3d3f865717f25da23"
src = out / "src"; assert not src.exists(), f"{src} exists"; src.mkdir(parents=True); subprocess.run(["tar", "-xzf", tar, "-C", src, "--strip-components=1"], check=True)
p = src / "src/i_sound.c"; t = p.read_text()
def body(sig, new):
    global t; i = t.index(sig + "\n{"); j = t.index("\n}\n", i); t = t[:i] + sig + "\n{\n" + new + t[j:]
body("int I_GetSfxLumpNum(sfxinfo_t *sfxinfo)", '    char b[9]; snprintf(b, sizeof b, "ds%s", (sfxinfo->link ? sfxinfo->link : sfxinfo)->name); return W_CheckNumForName(b);')
body("int I_StartSound(sfxinfo_t *sfxinfo, int channel, int vol, int sep, int pitch)", """    CheckVolumeSeparation(&vol, &sep); int tics = 0, n = sfxinfo->lumpnum;
    if (n >= 0 && W_LumpLength(n) >= 8) { byte *d = W_CacheLumpNum(n, PU_STATIC); int r = d[2] | d[3] << 8, l = d[4] | d[5] << 8 | d[6] << 16 | d[7] << 24; if (r) tics = (int) (((long long) l * 35 + r - 1) / r); }
    rl_end[channel] = gametic + tics; RL_LOG("start %d %s %d %d %d", channel, sfxinfo->name, vol, sep, pitch); return channel;""")
body("void I_StopSound(int channel)", '    RL_LOG("stop %d", channel); rl_end[channel] = 0;')
body("boolean I_SoundIsPlaying(int channel)", "    return gametic < rl_end[channel];")
body("void I_UpdateSoundParams(int channel, int vol, int sep)", '    CheckVolumeSeparation(&vol, &sep); RL_LOG("move %d %d %d", channel, vol, sep);')
body("void I_PauseSong(void)", '    RL_LOG("pause");'); body("void I_ResumeSong(void)", '    RL_LOG("resume");')
i = t.index("#include \"config.h\"") if '#include "config.h"' in t else 0; j = t.index("static void CheckVolumeSeparation"); 
p.write_text(t[:j] + (H / "rl_sound.h").read_text() + '#include "w_wad.h"\n#include "z_zone.h"\n' + t[j:] if t.index("int I_GetSfxLumpNum(sfxinfo_t *sfxinfo)\n{") > j else t.replace("int I_GetSfxLumpNum(sfxinfo_t *sfxinfo)\n{", (H / "rl_sound.h").read_text() + '#include "w_wad.h"\n#include "z_zone.h"\nstatic void CheckVolumeSeparation(int *vol, int *sep);\nint I_GetSfxLumpNum(sfxinfo_t *sfxinfo)\n{', 1))
q = src / "src/doom/s_sound.c"; s = q.read_text(); a = "    // shutdown old music\n    S_StopMusic();"; assert s.count(a) == 1
q.write_text(s.replace(a, a + '\n    { extern void RL_Music(int, int); RL_Music(musicnum, looping); }')); p.write_text(p.read_text() + '\nvoid RL_Music(int n, int loop) { RL_LOG("music %d %d", n, loop); }\n')
for cmd in (["cmake", "-S", ".", "-B", "build", "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_FLAGS=-O2 -g"], ["cmake", "--build", "build", "-j6", "--target", "chocolate-doom"]):
    r = subprocess.run(cmd, cwd=src, capture_output=True, text=True)
    if r.returncode: sys.exit((r.stdout + r.stderr)[-3000:])
(out / "chocolate-doom").write_bytes((src / "build/src/chocolate-doom").read_bytes()); (out / "chocolate-doom").chmod(0o755)
