/* The sound card of the live build: outside the proofs, like the rest of the shim. The proved game sends the calls that C's S_
 * functions make to i_sound.h (crates/sound); this mixes them. Effects: the WAD's DS lumps, volume and side as in i_sdlsound.c.
 * Music: the WAD's D_ lumps (MIDI or MUS) on a small two-operator FM synthesizer that reads the WAD's GENMIDI instruments. It is
 * in the manner of the OPL chip, not an emulation of it. */
#include <SDL2/SDL.h>
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define RATE 44100
static uint8_t *wad; static size_t wadlen; static SDL_AudioDeviceID card;
static uint32_t le32(const uint8_t *p) { return p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24; }
static uint32_t le16(const uint8_t *p) { return p[0] | p[1] << 8; }
static const uint8_t *lump(const char *name, uint32_t *len) {
    uint32_t n = wadlen >= 12 ? le32(wad + 4) : 0, dir = n ? le32(wad + 8) : 0; char want[8] = {0}; const uint8_t *r = 0;
    for (int i = 0; i < 8 && name[i]; i++) want[i] = name[i] >= 'a' && name[i] <= 'z' ? name[i] - 32 : name[i];
    for (uint32_t i = 0; i < n && (uint64_t)dir + 16ull * (i + 1) <= wadlen; i++) {
        const uint8_t *e = wad + dir + 16 * i; uint32_t p = le32(e), s = le32(e + 4);
        if (!memcmp(e + 8, want, 8) && (uint64_t)p + s <= wadlen) { r = wad + p; *len = s; }
    }
    return r;
}

/* ---- effects */
static const char *const sfx[109] = {"none","pistol","shotgn","sgcock","dshtgn","dbopn","dbcls","dbload","plasma","bfg","sawup","sawidl","sawful","sawhit","rlaunc","rxplod","firsht","firxpl","pstart","pstop","doropn","dorcls","stnmov","swtchn","swtchx","plpain","dmpain","popain","vipain","mnpain","pepain","slop","itemup","wpnup","oof","telept","posit1","posit2","posit3","bgsit1","bgsit2","sgtsit","cacsit","brssit","cybsit","spisit","bspsit","kntsit","vilsit","mansit","pesit","sklatk","sgtatk","skepch","vilatk","claw","skeswg","pldeth","pdiehi","podth1","podth2","podth3","bgdth1","bgdth2","sgtdth","cacdth","skldth","brsdth","cybdth","spidth","bspdth","vildth","kntdth","pedth","skedth","posact","bgact","dmact","bspact","bspwlk","vilact","noway","barexp","punch","hoof","metal","pistol","tink","bdopn","bdcls","itmbk","flame","flamst","getpow","bospit","boscub","bossit","bospn","bosdth","manatk","mandth","sssit","ssdth","keenpn","keendt","skeact","skesit","skeatk","radio"};
static struct { const uint8_t *d; uint32_t n; double at, step; float l, r; } voice[8];
static void place(int c, int vol, int sep) { voice[c].l = (254 - sep) * vol / (127.f * 254); voice[c].r = sep * vol / (127.f * 254); }
static void start_effect(int c, int id, int vol, int sep) {
    char name[16]; uint32_t len = 0; if (id < 1 || id >= 109) return;
    snprintf(name, sizeof name, "ds%s", sfx[id]); const uint8_t *p = lump(name, &len); voice[c].d = 0; if (!p || len < 40) return;
    uint32_t n = le32(p + 4), rate = le16(p + 2); if (n > len - 8) n = len - 8; if (n <= 32 || !rate) return;
    voice[c].n = n - 32; voice[c].at = 0; voice[c].step = (double)rate / RATE; place(c, vol, sep); voice[c].d = p + 24;   /* 16 bytes of padding at each end */
}

/* ---- FM synthesizer */
typedef struct { double phase; float env; int stage; float attack, decay, release, sustain, level, mult; int wave, hold; float fb1, fb2; } Op;
typedef struct { int on, chan, key, age; double freq; Op m, c; float feedback; int additive, vel; } Note;
#define NOTES 32
static Note note[NOTES]; static const uint8_t *genmidi; static int age; static struct { int prog, vol, pan, bend; } chan[16];
static float rate_time(int r) { return r ? 39.3f / (float)(1 << (r > 15 ? 15 : r)) * 2 : 1e9f; }        /* seconds for the whole fall */
static void op_set(Op *o, const uint8_t *b, double f) {
    static const float mult[16] = {.5f, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 12, 12, 15, 15};
    memset(o, 0, sizeof *o); o->mult = mult[b[0] & 15]; o->hold = b[0] >> 5 & 1; int a = b[1] >> 4, d = b[1] & 15, s = b[2] >> 4, r = b[2] & 15;
    o->attack = a >= 15 ? 1 : a ? 1.f / (rate_time(a) * .072f * RATE) : 0; o->decay = 1.f / (rate_time(d) * RATE); o->release = 1.f / (rate_time(r) * RATE);
    o->sustain = s == 15 ? .97f : s * 3 / 96.f; o->wave = b[3] & 7; o->level = (b[5] & 63) * .75f; int ksl = b[4] >> 6; static const float k[4] = {0, 3, 1.5f, 6};
    if (ksl && f > 110) o->level += k[ksl] * (float)log2(f / 110); o->env = 1; (void)f;     /* env: 0 loudest, 1 is -96 dB */
}
static float op_run(Op *o, double f, float mod) {
    if (o->stage == 0) { o->env -= o->attack * (o->env + .05f); if (o->env <= 0) { o->env = 0; o->stage = 1; } }
    else if (o->stage == 1) { o->env += o->decay; if (o->env >= o->sustain) { o->env = o->sustain; o->stage = 2; } }
    else if (o->stage == 3 || !o->hold) o->env += o->release;
    if (o->env > 1) { o->env = 1; return 0; }
    o->phase += f * o->mult / RATE; o->phase -= floor(o->phase); float s = sinf(6.2831853f * ((float)o->phase + mod));
    if (o->wave == 1 && s < 0) s = 0; else if (o->wave == 2) s = fabsf(s); else if (o->wave == 3) { double q = o->phase * 2; s = q - floor(q) < .5 ? fabsf(s) : 0; }
    return s * powf(10, -(o->env * 96 + o->level) / 20);
}
static double pitch(double key) { return 440 * pow(2, (key - 69) / 12); }
static void note_off(int c, int k) { for (int i = 0; i < NOTES; i++) if (note[i].on == 1 && note[i].chan == c && note[i].key == k) { note[i].on = 2; note[i].m.stage = note[i].c.stage = 3; } }
static void note_on(int c, int k, int v) {
    if (!genmidi) return; if (!v) { note_off(c, k); return; }
    int ins = c == 9 ? (k >= 35 && k <= 81 ? 128 + k - 35 : -1) : chan[c].prog; if (ins < 0 || ins > 174) return;
    const uint8_t *g = genmidi + 8 + 36 * ins; int flags = le16(g), two = flags & 4 ? 2 : 1;
    for (int j = 0; j < two; j++) {
        const uint8_t *w = g + 4 + 16 * j; int b = 0; for (int i = 0; i < NOTES; i++) { if (!note[i].on) { b = i; break; } if ((note[i].on == 2) > (note[b].on == 2) || ((note[i].on == 2) == (note[b].on == 2) && note[i].age < note[b].age)) b = i; }
        double key = (flags & 1 ? g[3] : k) + (c == 9 ? 0 : (int16_t)le16(w + 14)) + (j ? (g[2] - 128) / 64. : 0); while (key > 108) key -= 12; while (key < 0) key += 12;
        Note *n = &note[b]; memset(n, 0, sizeof *n); n->freq = pitch(key); op_set(&n->m, w, n->freq); op_set(&n->c, w + 7, n->freq);
        n->feedback = w[6] >> 1 & 7 ? powf(2, (w[6] >> 1 & 7) - 9) : 0; n->additive = w[6] & 1; n->chan = c; n->key = k; n->vel = v; n->age = ++age; n->on = 1;
    }
}
static void silence(void) { memset(note, 0, sizeof note); for (int i = 0; i < 16; i++) { chan[i].prog = 0; chan[i].vol = 100; chan[i].pan = 64; chan[i].bend = 0; } }

/* ---- songs: MIDI files and MUS, both as tracks of timed events */
typedef struct { const uint8_t *p, *start, *end; double wait; int status, done; } Track;
static Track track[64]; static int tracks, song_loop, song_on, song_paused, is_mus; static double tick, division; static float music_volume = 1, sfx_gain = 1;
static uint32_t varlen(Track *t) { uint32_t v = 0; while (t->p < t->end) { uint8_t b = *t->p++; v = v << 7 | (b & 127); if (!(b & 128)) break; } return v; }
static void rewind_song(void) { for (int i = 0; i < tracks; i++) { track[i].p = track[i].start; track[i].done = 0; track[i].status = 0; track[i].wait = is_mus ? 0 : varlen(&track[i]); } if (!is_mus) tick = RATE * .5 / division; }
static void play_song(const char *name, int loop) {
    uint32_t len = 0; const uint8_t *p = lump(name, &len); song_on = tracks = 0; silence(); genmidi = lump("GENMIDI", &(uint32_t){0}); if (!p || len < 16) return;
    if (!memcmp(p, "MUS\x1a", 4)) { uint32_t n = le16(p + 4), at = le16(p + 6); if (at + n > len) return; is_mus = 1; tick = RATE / 140.; track[0].start = p + at; track[0].end = p + at + n; tracks = 1; }
    else if (!memcmp(p, "MThd", 4)) {
        is_mus = 0; division = p[12] << 8 | p[13]; if (division < 1 || division > 32767) return;
        for (uint32_t i = 14; i + 8 <= len && tracks < 64;) { uint32_t n = (uint32_t)p[i + 4] << 24 | p[i + 5] << 16 | p[i + 6] << 8 | p[i + 7]; if (n > len - i - 8) n = len - i - 8; if (!memcmp(p + i, "MTrk", 4)) { track[tracks].start = p + i + 8; track[tracks++].end = p + i + 8 + n; } i += 8 + n; }
    } else return;
    song_loop = loop; song_on = 1; rewind_song();
}
static void control(int c, int n, int v) { if (n == 7) chan[c].vol = v; else if (n == 10) chan[c].pan = v; else if (n >= 120) for (int i = 0; i < NOTES; i++) if (note[i].on == 1 && note[i].chan == c) note_off(c, note[i].key); }
static void midi_event(Track *t) {
    uint8_t b = *t->p; if (b & 128) { t->status = b; t->p++; } int s = t->status, c = s & 15, k = s >> 4;
    if (s == 0xff) { int type = t->p < t->end ? *t->p++ : 0x2f; uint32_t n = varlen(t); if (n > (uint32_t)(t->end - t->p)) n = t->end - t->p; if (type == 0x51 && n >= 3) tick = RATE * ((t->p[0] << 16 | t->p[1] << 8 | t->p[2]) / 1e6) / division; t->p += n; if (type == 0x2f) t->done = 1; }
    else if (s == 0xf0 || s == 0xf7) { uint32_t n = varlen(t); t->p = n > (uint32_t)(t->end - t->p) ? t->end : t->p + n; }
    else if (k >= 8) { int two = k != 12 && k != 13; if (t->end - t->p < 1 + two) { t->done = 1; return; } int x = t->p[0] & 127, y = two ? t->p[1] & 127 : 0; t->p += 1 + two;
        if (k == 8) note_off(c, x); else if (k == 9) note_on(c, x, y); else if (k == 11) control(c, x, y); else if (k == 12) chan[c].prog = x; else if (k == 14) chan[c].bend = (y << 7 | x) - 8192; }
    else t->done = 1;
    if (t->p >= t->end) t->done = 1; if (!t->done) t->wait += varlen(t);
}
static void mus_event(Track *t) {
    static int vel[16]; static const int ctl[10] = {0, 0, 1, 7, 10, 11, 91, 93, 64, 67}; int last = 0;
    while (!last && t->p < t->end) { uint8_t b = *t->p++; int c = b & 15, k = b >> 4 & 7; last = b >> 7; c = c == 15 ? 9 : c >= 9 ? c + 1 : c; if (t->end - t->p < 1 && k != 6) { t->done = 1; return; }
        if (k == 0) note_off(c, *t->p++ & 127); else if (k == 1) { int n = *t->p++; if (n & 128 && t->p < t->end) vel[c] = *t->p++ & 127; note_on(c, n & 127, vel[c]); }
        else if (k == 2) chan[c].bend = (*t->p++ - 128) * 64; else if (k == 3) { int n = *t->p++; control(c, n == 10 || n == 11 ? 120 : 0, 0); }
        else if (k == 4) { int n = *t->p++, v = t->p < t->end ? *t->p++ & 127 : 0; if (n == 0) chan[c].prog = v; else if (n < 10) control(c, ctl[n], v); } else if (k == 6) { t->done = 1; return; } else t->p++; }
    if (t->p >= t->end) t->done = 1; else t->wait += varlen(t);
}
static void song_step(void) {     /* one sample */
    int live = 0;
    for (int i = 0; i < tracks; i++) { Track *t = &track[i]; for (int guard = 0; !t->done && t->wait <= 0 && guard < 4096; guard++) is_mus ? mus_event(t) : midi_event(t); if (!t->done) { t->wait -= 1 / tick; live = 1; } }
    if (!live) { if (song_loop) rewind_song(); else song_on = 0; }
}
static void mix(void *u, Uint8 *out, int bytes) {
    float *o = (float *)out; (void)u;
    for (int i = 0; i < bytes / 8; i++) {
        float l = 0, r = 0;
        for (int c = 0; c < 8; c++) if (voice[c].d) { uint32_t k = (uint32_t)voice[c].at; if (k + 1 >= voice[c].n) { voice[c].d = 0; continue; } float f = (float)(voice[c].at - k), s = ((voice[c].d[k] - 128) * (1 - f) + (voice[c].d[k + 1] - 128) * f) / 128; l += s * voice[c].l * sfx_gain; r += s * voice[c].r * sfx_gain; voice[c].at += voice[c].step; }
        if (song_on && !song_paused) { song_step();
            for (int k = 0; k < NOTES; k++) if (note[k].on) { Note *n = &note[k]; double f = n->freq * (chan[n->chan].bend ? pow(2, chan[n->chan].bend / 8192. / 6) : 1); float m = op_run(&n->m, f, n->feedback * (n->m.fb1 + n->m.fb2)); n->m.fb2 = n->m.fb1; n->m.fb1 = m;
                float s = n->additive ? m + op_run(&n->c, f, 0) : op_run(&n->c, f, m * 2); if (n->on == 2 && n->c.env >= 1) n->on = 0; if (n->c.stage == 2 && !n->c.hold && n->c.env >= 1) n->on = 0;
                float g = .16f * music_volume * n->vel * chan[n->chan].vol / (127.f * 127), p = chan[n->chan].pan / 127.f; l += s * g * (1.2f - p); r += s * g * (.2f + p); } }
        o[2 * i] = tanhf(l); o[2 * i + 1] = tanhf(r);
    }
}
static const char *const songs[33] = {"", "d_e1m1","d_e1m2","d_e1m3","d_e1m4","d_e1m5","d_e1m6","d_e1m7","d_e1m8","d_e1m9","d_e2m1","d_e2m2","d_e2m3","d_e2m4","d_e2m5","d_e2m6","d_e2m7","d_e2m8","d_e2m9","d_e3m1","d_e3m2","d_e3m3","d_e3m4","d_e3m5","d_e3m6","d_e3m7","d_e3m8","d_e3m9","d_inter","d_intro","d_bunny","d_victor","d_introa"};
/* One record of crates/sound: CARD_START.. CARD_RESUME, and 7: the two volumes of the menu, 0 to 15. */
static void card_call(const uint8_t *b) {
    int c = b[1] & 7;
    if (b[0] == 1) start_effect(c, b[2], b[3], b[4]); else if (b[0] == 2) voice[c].d = 0; else if (b[0] == 3) place(c, b[3], b[4]);
    else if (b[0] == 4) play_song(b[2] < 33 ? songs[b[2]] : "", b[3]); else if (b[0] == 5) song_paused = 1; else if (b[0] == 6) song_paused = 0; else if (b[0] == 7) music_volume = b[3] / 8.f;
}
static int open_card(const char *path) {
    FILE *f = fopen(path, "rb"); if (!f) return -1; fseek(f, 0, SEEK_END); wadlen = (size_t)ftell(f); rewind(f); wad = malloc(wadlen); if (!wad || fread(wad, 1, wadlen, f) != wadlen) { fclose(f); return -1; } fclose(f);
    silence(); SDL_AudioSpec want = {.freq = RATE, .format = AUDIO_F32SYS, .channels = 2, .samples = 1024, .callback = mix};
    card = SDL_OpenAudioDevice(0, 0, &want, 0, 0); if (card) SDL_PauseAudioDevice(card, 0); return card ? 0 : -1;
}
