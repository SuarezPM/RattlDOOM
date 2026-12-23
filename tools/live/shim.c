/* RattlDOOM live shim (RL-T050, RL-T066): the trusted part of the playable build, kept small on purpose.
 *
 *   shim RATTLIVE WAD OUT.lmp [-skill N] [-episode E] [-map M] [-bot SEED TICS] [-scale K] [-keys LIST] [-nosound] [-savedir DIR]
 *
 * It owns the window, the keyboard, the sound card (audio.h) and the 35 Hz clock. The game is a child process (live/src/main.rt has its
 * modes): the shim sends it eight bytes of settings, the 13-byte demo header and then one ticcmd per tic, built as g_game.c
 * G_BuildTiccmd does (vanilla key bindings, run with shift, strafe with alt, slow turn for the first six tics). The child answers each
 * tic from the second on with a frame: 768 bytes of palette, 320x200 palette indices, 16 of status, and the calls to the sound card.
 * Header and ticcmds are also written to OUT.lmp, with the 0x80 marker at the end, so the session replays in Chocolate Doom with
 * -playdemo, up to the first saved game that is loaded.
 *
 * Keys go to the child as records too: it has the menu, the automap and the cheats. While the menu is open the game waits, and the shim
 * asks for frames instead of sending ticcmds; none of these records goes into the demo. A new game from the menu starts a new child
 * and a new file (OUT-2.lmp, OUT-3.lmp, ...). Without -skill, -episode, -map or -bot it starts at the title loop: the page, demos and
 * credits of D_DoAdvanceDemo. Saved games are Doom's own files, doomsav0.dsg to doomsav5.dsg, in DIR.
 *
 * -bot SEED TICS replaces the keyboard with a seeded walker for TICS tics, at full speed. -keys "FRAME:KEY,..." posts key presses
 * (doomkeys.h numbers) at those frames, for tests without a person.
 */
#include <SDL2/SDL.h>
#include <errno.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
#include "audio.h"

#define W 320
#define H 200
#define FRAME (768 + W * H + 16)   /* + flags (1 menu, 2 the map takes the arrows, 4 a name is typed), action, skill, episode, map, slot, 2 of nothing, settings */

static int write_all(int fd, const void *p, size_t n) {
    const uint8_t *b = p;
    while (n) {
        ssize_t k = write(fd, b, n);
        if (k < 0 && errno == EINTR) continue;
        if (k <= 0) return -1;
        b += k; n -= (size_t)k;
    }
    return 0;
}

static int read_all(int fd, void *p, size_t n) {
    uint8_t *b = p;
    while (n) {
        ssize_t k = read(fd, b, n);
        if (k < 0 && errno == EINTR) continue;
        if (k <= 0) return -1;
        b += k; n -= (size_t)k;
    }
    return 0;
}

/* G_BuildTiccmd's state and constants (g_game.c). */
static const int forwardmove[2] = {0x19, 0x32}, sidemove[2] = {0x18, 0x28}, angleturn[3] = {640, 1280, 320};
static int turnheld, carry;

typedef struct { int8_t forward, side; uint8_t turn, buttons; } Cmd;

static Cmd build(const uint8_t *keys, int weapon) {
    int speed = keys[SDL_SCANCODE_LSHIFT] || keys[SDL_SCANCODE_RSHIFT];
    int strafe = keys[SDL_SCANCODE_LALT] || keys[SDL_SCANCODE_RALT];
    int left = keys[SDL_SCANCODE_LEFT], right = keys[SDL_SCANCODE_RIGHT];
    int forward = 0, side = 0, turn = 0, buttons = 0;
    if (left || right) turnheld++; else turnheld = 0;
    int tspeed = turnheld < 6 ? 2 : speed;
    if (strafe) {
        if (right) side += sidemove[speed];
        if (left) side -= sidemove[speed];
    } else {
        if (right) turn -= angleturn[tspeed];
        if (left) turn += angleturn[tspeed];
    }
    if (keys[SDL_SCANCODE_UP]) forward += forwardmove[speed];
    if (keys[SDL_SCANCODE_DOWN]) forward -= forwardmove[speed];
    if (keys[SDL_SCANCODE_PERIOD]) side += sidemove[speed];
    if (keys[SDL_SCANCODE_COMMA]) side -= sidemove[speed];
    if (keys[SDL_SCANCODE_LCTRL] || keys[SDL_SCANCODE_RCTRL]) buttons |= 1;   /* BT_ATTACK */
    if (keys[SDL_SCANCODE_SPACE]) buttons |= 2;                                /* BT_USE */
    if (weapon >= 0) buttons |= 4 | (weapon << 3);                              /* BT_CHANGE */
    if (forward > forwardmove[1]) forward = forwardmove[1];
    if (forward < -forwardmove[1]) forward = -forwardmove[1];
    if (side > forwardmove[1]) side = forwardmove[1];
    if (side < -forwardmove[1]) side = -forwardmove[1];
    /* Short-tic demos keep the high byte of angleturn: round it and carry the rest (lowres_turn). */
    int want = turn + carry;
    int hi = (want + 128) >> 8;
    carry = want - (hi << 8);
    Cmd c = {(int8_t)forward, (int8_t)side, (uint8_t)hi, (uint8_t)buttons};
    return c;
}

/* The bot: a seeded walker that presses keys in runs of a few tics (xorshift, independent of the game's RNG). */
static uint32_t bot_state;
static uint32_t bot_next(void) { bot_state ^= bot_state << 13; bot_state ^= bot_state >> 17; bot_state ^= bot_state << 5; return bot_state; }
static void bot_keys(uint8_t *keys, int tic) {
    static int hold;
    static uint8_t held[SDL_NUM_SCANCODES];
    if (hold-- <= 0) {
        memset(held, 0, sizeof held);
        uint32_t r = bot_next();
        held[SDL_SCANCODE_UP] = (r & 3) != 0;
        held[SDL_SCANCODE_LEFT] = (r >> 2 & 7) == 1;
        held[SDL_SCANCODE_RIGHT] = (r >> 2 & 7) == 2;
        held[SDL_SCANCODE_LSHIFT] = (r >> 5 & 1);
        held[SDL_SCANCODE_LCTRL] = (r >> 6 & 3) == 0;
        held[SDL_SCANCODE_SPACE] = (r >> 8 & 7) == 0;
        held[SDL_SCANCODE_PERIOD] = (r >> 11 & 7) == 0;
        hold = 4 + (int)(r >> 16 & 15);
    }
    (void)tic;
    memcpy(keys, held, SDL_NUM_SCANCODES);
}

/* The child. */
static uint8_t settings[8] = {8, 8, 1, 0, 7, 5, 0, 0};   /* sfx, music, messages, low detail, screenblocks - 3, mouse, gamma */
static pid_t pid;
static int to_child, from_child;

static const char *savedir = ".";

static int start_child(const char *live, const char *wad, const char *mode, const char *what, const char *slot) {
    int a[2], b[2];
    if (pipe(a) || pipe(b)) { perror("pipe"); return -1; }
    pid = fork();
    if (pid == 0) {
        dup2(a[0], 0); dup2(b[1], 1);
        close(a[0]); close(a[1]); close(b[0]); close(b[1]);
        if (what) execl(live, live, wad, mode, what, savedir, (char *)0);
        else execl(live, live, wad, mode, savedir, slot, (char *)0);
        perror("exec"); _exit(127);
    }
    close(a[0]); close(b[1]);
    to_child = a[1]; from_child = b[0];
    return pid < 0 ? -1 : write_all(to_child, settings, 8);
}

static int end_child(void) {
    int status = 0;
    close(to_child); close(from_child);
    waitpid(pid, &status, 0);
    return WIFEXITED(status) ? WEXITSTATUS(status) : 128;
}

/* The window. */
static SDL_Renderer *ren;
static SDL_Texture *tex;
static uint8_t frame[FRAME];

/* Reads one frame from the child and shows it. */
static int show_frame(void) {
    static uint32_t argb[W * H];
    if (read_all(from_child, frame, FRAME)) return -1;
    uint8_t n2[2], call[6];
    if (read_all(from_child, n2, 2)) return -1;
    if (card) SDL_LockAudioDevice(card);
    for (int n = n2[0] | n2[1] << 8; n > 0; n--) { if (read_all(from_child, call, 6)) { if (card) SDL_UnlockAudioDevice(card); return -1; } if (card) card_call(call); }
    if (card) SDL_UnlockAudioDevice(card);
    memcpy(settings, frame + 768 + W * H + 8, 8);
    for (int i = 0; i < W * H; i++) {
        const uint8_t *p = frame + 3 * frame[768 + i];
        argb[i] = 0xff000000u | (uint32_t)p[0] << 16 | (uint32_t)p[1] << 8 | p[2];
    }
    SDL_UpdateTexture(tex, 0, argb, W * 4);
    SDL_RenderClear(ren);
    SDL_RenderCopy(ren, tex, 0, 0);
    SDL_RenderPresent(ren);
    return 0;
}

/* The keys pressed or let go since the last call go to the child as records; `*first` gets the last one that chooses a weapon. -1 if the
 * window was closed, 1 if Escape or another key of the menu may have opened it. */
static const char *script;
static int frames;
static int doomkey(int s) {
    if (s >= SDLK_F1 && s <= SDLK_F10) return 187 + s - SDLK_F1;
    return s == SDLK_F11 ? 215 : s == SDLK_UP ? 173 : s == SDLK_DOWN ? 175 : s == SDLK_LEFT ? 172 : s == SDLK_RIGHT ? 174 : s == SDLK_RETURN || s == SDLK_KP_ENTER ? 13
         : s == SDLK_BACKSPACE ? 127 : s == SDLK_ESCAPE ? 27 : s == SDLK_TAB ? 9 : s >= ' ' && s < 127 ? s : 0;
}
static int send_key(int key, int down, int ch) { uint8_t r[4] = {129, (uint8_t)key, (uint8_t)down, (uint8_t)ch}; return write_all(to_child, r, 4); }
static int pass_keys(int *weapon) {
    SDL_Event e; int t, k, len, any = 0;
    while (SDL_PollEvent(&e)) {
        if (e.type == SDL_QUIT) return -1;
        if (e.type != SDL_KEYDOWN && e.type != SDL_KEYUP) continue;
        int s = e.key.keysym.sym, d = doomkey(s), down = e.type == SDL_KEYDOWN, shift = e.key.keysym.mod & KMOD_SHIFT;
        if (!d || (e.key.repeat && d != 173 && d != 175 && d != 127)) continue;
        if (down && weapon && d >= '1' && d <= '7') *weapon = d - '1';
        any |= down;
        if (send_key(d, down, s >= ' ' && s < 127 ? (shift && s == '-' ? '_' : shift && s == '1' ? '!' : shift && s == '/' ? '?' : s) : 0)) return -1;
    }
    while (script && sscanf(script, "%d:%d%n", &t, &k, &len) == 2 && t <= frames) {
        if (send_key(k < 0 ? -k : k, k > 0, k >= ' ' && k < 127 ? k : 0)) return -1;
        any = 1; script += len; if (*script == ',') script++;
    }
    frames++;
    return any;
}

/* The 35 Hz clock: waits for the next tic; after a long pause it starts afresh instead of catching up. */
static void wait_tic(void) {
    static Uint64 due;
    Uint64 freq = SDL_GetPerformanceFrequency(), now = SDL_GetPerformanceCounter();
    due += freq / 35;
    if (due < now || due > now + freq) due = now + (due < now && now - due < freq / 35 ? 0 : freq / 35);
    for (; now < due; now = SDL_GetPerformanceCounter()) {
        Uint64 ms = (due - now) * 1000 / freq;
        SDL_Delay((Uint32)(ms > 1 ? ms - 1 : 0));
    }
}

enum { QUIT, NEW_GAME, LOAD, TITLE, CLOSED, NEXT, FAILED };
static int skill = 2, episode = 1, map = 1, slot;
static const uint8_t *status = frame + 768 + W * H;

/* What the last frame decided, or CLOSED for nothing. */
static int decided(void) {
    switch (status[1]) {
    case 1: skill = status[2]; episode = status[3]; map = status[4]; return NEW_GAME;
    case 2: return QUIT;
    case 3: slot = status[5]; return LOAD;
    case 5: return TITLE;
    }
    return CLOSED;
}

/* Frames without tics, or tics of a demo that the child plays: until the menu decides, `tics` have gone by without it, or the child ends. */
static int run_frames(int tics) {
    static const uint8_t ask[4] = {130, 0, 0, 0};
    for (int t = 0;; t++) {
        if (pass_keys(0) < 0) return QUIT;
        if (write_all(to_child, ask, 4) || show_frame()) return NEXT;
        int r = decided();
        if (r != CLOSED) return r;
        if (tics && t >= tics && !(status[0] & 1)) return NEXT;
        wait_tic();
    }
}

/* One game: its tics, the menu over it, and its demo file. */
static int run_game(const char *path, int bot, int bottics) {
    static uint8_t botkeys[SDL_NUM_SCANCODES], none[SDL_NUM_SCANCODES];
    static const uint8_t ask[4] = {130, 0, 0, 0};
    uint8_t header[13] = {109, (uint8_t)skill, (uint8_t)episode, (uint8_t)map, 0, 0, 0, 0, 0, 1, 0, 0, 0}, end = 0x80;
    FILE *lmp = fopen(path, "wb");
    if (!lmp) { perror(path); return FAILED; }
    int r = write_all(to_child, header, 13) ? FAILED : CLOSED, weapon = -1, save = -1;
    fwrite(header, 1, 13, lmp);
    turnheld = carry = 0; memset(frame, 0, sizeof frame);
    for (int tic = 0; r == CLOSED; tic++) {
        if (bot && tic >= bottics) { r = QUIT; break; }
        /* Keys are passed once there is a frame to answer with; while the menu is open the game waits. */
        if (tic >= 2 && !bot) {
            int any = pass_keys(&weapon);
            if (any < 0) { r = QUIT; break; }
            while (any || status[0] & 1) {
                if (write_all(to_child, ask, 4) || show_frame()) { r = FAILED; break; }
                if (status[1] == 4) save = status[5];
                r = decided();
                if (r != CLOSED || !(status[0] & 1)) break;
                wait_tic(); weapon = -1;
                if ((any = pass_keys(0)) < 0) { r = QUIT; break; }
            }
            if (r != CLOSED) break;
        }
        if (bot) bot_keys(botkeys, tic);
        const uint8_t *held = bot ? botkeys : SDL_GetKeyboardState(0);
        if (status[0] & 2) { memcpy(none, held, SDL_NUM_SCANCODES); none[SDL_SCANCODE_UP] = none[SDL_SCANCODE_DOWN] = none[SDL_SCANCODE_LEFT] = none[SDL_SCANCODE_RIGHT] = 0; held = none; }
        Cmd c = build(held, weapon);
        weapon = -1;
        if (save >= 0) { c.buttons = (uint8_t)(0x82 | save << 2); save = -1; }   /* BT_SPECIAL | BTS_SAVEGAME */
        uint8_t b[4] = {(uint8_t)c.forward, (uint8_t)c.side, c.turn, c.buttons};
        if (write_all(to_child, b, 4)) { r = FAILED; break; }
        fwrite(b, 1, 4, lmp);
        if (tic >= 1 && show_frame()) { r = FAILED; break; }
        if (!bot) wait_tic();
    }
    write_all(to_child, &end, 1);
    fwrite(&end, 1, 1, lmp);
    fclose(lmp);
    printf("session saved: %s\n", path);
    return r;
}

/* D_DoAdvanceDemo for the Ultimate Doom. */
static int run_title(const char *live, const char *wad) {
    static const struct { const char *mode, *what; int tics; } loop[7] = {{"--title", "TITLEPIC", 170}, {"--attract", "DEMO1", 0}, {"--title", "CREDIT", 200}, {"--attract", "DEMO2", 0}, {"--title", "CREDIT", 200}, {"--attract", "DEMO3", 0}, {"--attract", "DEMO4", 0}};
    for (int i = 0;; i = (i + 1) % 7) {
        if (start_child(live, wad, loop[i].mode, loop[i].what, 0)) return FAILED;
        int r = run_frames(loop[i].tics), code = end_child();
        if (r != NEXT) return r;
        if (code) return FAILED;
    }
}

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "usage: shim RATTLIVE WAD OUT.lmp [-skill N] [-episode E] [-map M] [-bot SEED TICS] [-scale K] [-keys LIST] [-nosound] [-savedir DIR]\n");
        return 2;
    }
    int scale = 3, bot = 0, bottics = 0, title = 1, nosound = 0;
    for (int i = 4; i < argc; i++) {
        if (!strcmp(argv[i], "-skill") && i + 1 < argc) { skill = atoi(argv[++i]) - 1; title = 0; }
        else if (!strcmp(argv[i], "-episode") && i + 1 < argc) { episode = atoi(argv[++i]); title = 0; }
        else if (!strcmp(argv[i], "-map") && i + 1 < argc) { map = atoi(argv[++i]); title = 0; }
        else if (!strcmp(argv[i], "-scale") && i + 1 < argc) scale = atoi(argv[++i]);
        else if (!strcmp(argv[i], "-nosound")) nosound = 1;
        else if (!strcmp(argv[i], "-savedir") && i + 1 < argc) savedir = argv[++i];
        else if (!strcmp(argv[i], "-keys") && i + 1 < argc) script = argv[++i];
        else if (!strcmp(argv[i], "-bot") && i + 2 < argc) { bot = 1; title = 0; bot_state = (uint32_t)strtoul(argv[++i], 0, 0) * 2 + 1; bottics = atoi(argv[++i]); }
    }
    signal(SIGPIPE, SIG_IGN);
    if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_TIMER)) { fprintf(stderr, "SDL: %s\n", SDL_GetError()); return 1; }
    SDL_Window *win = SDL_CreateWindow("RattlDOOM", SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED, W * scale, H * scale * 6 / 5, 0);
    ren = win ? SDL_CreateRenderer(win, -1, 0) : 0;
    tex = ren ? SDL_CreateTexture(ren, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, W, H) : 0;
    if (!tex) { fprintf(stderr, "SDL: %s\n", SDL_GetError()); return 1; }

    if (!bot && !nosound && (SDL_InitSubSystem(SDL_INIT_AUDIO) || open_card(argv[2]))) fprintf(stderr, "no sound: %s\n", SDL_GetError());
    int r = title ? TITLE : NEW_GAME, games = 0, code = 0;
    while (r != QUIT && r != FAILED) {
        if (r == TITLE) { r = run_title(argv[1], argv[2]); continue; }
        char path[4096], number[2] = {(char)('0' + (slot < 0 || slot > 5 ? 0 : slot)), 0};
        size_t len = strlen(argv[3]);
        if (len > 4 && !strcmp(argv[3] + len - 4, ".lmp")) len -= 4;
        if (++games == 1) snprintf(path, sizeof path, "%s", argv[3]);
        else snprintf(path, sizeof path, "%.*s-%d.lmp", (int)len, argv[3], games);
        if (r == LOAD) { skill = 2; episode = map = 1; }
        if (start_child(argv[1], argv[2], "--menu", 0, r == LOAD ? number : 0)) return 1;
        r = run_game(path, bot, bottics);
        code = end_child();
        /* The child ends by itself, with exit 0, after the last level of an episode: back to the title. */
        if (r == FAILED && code == 0 && !bot) r = TITLE;
    }
    if (card) SDL_CloseAudioDevice(card);
    SDL_Quit();
    if (r == FAILED) fprintf(stderr, "shim: the game stopped answering (exit %d)\n", code);
    return r == FAILED;
}
