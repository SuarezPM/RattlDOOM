/* RattlDOOM live shim (RL-T050): the trusted part of the playable build, kept small on purpose.
 *
 *   shim RATTLIVE WAD OUT.lmp [-skill N] [-episode E] [-map M] [-bot SEED TICS] [-scale K]
 *
 * It starts RATTLIVE WAD as a child, owns the window, the keyboard and the 35 Hz clock, builds one ticcmd per tic as
 * g_game.c G_BuildTiccmd does (vanilla key bindings, run with shift, strafe with alt, slow turn for the first six
 * tics), and sends the 13-byte demo header and then the ticcmds to the child; the child answers each tic from the
 * second on with a frame (768 bytes of palette, 320x200 palette indices). Every byte sent is also written to
 * OUT.lmp, with the 0x80 marker at the end, so the session replays in Chocolate Doom with -playdemo.
 *
 * -bot SEED TICS replaces the keyboard with a seeded walker for TICS tics (no window needed with SDL's dummy video
 * driver), for tests that record a session and replay it in the oracle. The game logic is all in the child.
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

#define W 320
#define H 200
#define FRAME (768 + W * H)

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

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "usage: shim RATTLIVE WAD OUT.lmp [-skill N] [-episode E] [-map M] [-bot SEED TICS] [-scale K]\n");
        return 2;
    }
    int skill = 2, episode = 1, map = 1, scale = 3, bot = 0, bottics = 0;
    for (int i = 4; i < argc; i++) {
        if (!strcmp(argv[i], "-skill") && i + 1 < argc) skill = atoi(argv[++i]) - 1;
        else if (!strcmp(argv[i], "-episode") && i + 1 < argc) episode = atoi(argv[++i]);
        else if (!strcmp(argv[i], "-map") && i + 1 < argc) map = atoi(argv[++i]);
        else if (!strcmp(argv[i], "-scale") && i + 1 < argc) scale = atoi(argv[++i]);
        else if (!strcmp(argv[i], "-bot") && i + 2 < argc) { bot = 1; bot_state = (uint32_t)strtoul(argv[++i], 0, 0) | 1; bottics = atoi(argv[++i]); }
    }
    int to_child[2], from_child[2];
    if (pipe(to_child) || pipe(from_child)) { perror("pipe"); return 1; }
    pid_t pid = fork();
    if (pid == 0) {
        dup2(to_child[0], 0); dup2(from_child[1], 1);
        close(to_child[1]); close(from_child[0]);
        execl(argv[1], argv[1], argv[2], (char *)0);
        perror("exec"); _exit(127);
    }
    close(to_child[0]); close(from_child[1]);
    signal(SIGPIPE, SIG_IGN);
    FILE *lmp = fopen(argv[3], "wb");
    if (!lmp) { perror(argv[3]); return 1; }

    if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_TIMER)) { fprintf(stderr, "SDL: %s\n", SDL_GetError()); return 1; }
    SDL_Window *win = SDL_CreateWindow("RattlDOOM", SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED, W * scale, H * scale * 6 / 5, 0);
    SDL_Renderer *ren = win ? SDL_CreateRenderer(win, -1, 0) : 0;
    SDL_Texture *tex = ren ? SDL_CreateTexture(ren, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, W, H) : 0;
    if (!tex) { fprintf(stderr, "SDL: %s\n", SDL_GetError()); return 1; }

    uint8_t header[13] = {109, (uint8_t)skill, (uint8_t)episode, (uint8_t)map, 0, 0, 0, 0, 0, 1, 0, 0, 0};
    write_all(to_child[1], header, 13);
    fwrite(header, 1, 13, lmp);

    static uint8_t frame[FRAME];
    static uint32_t argb[W * H];
    static uint8_t botkeys[SDL_NUM_SCANCODES];
    int weapon = -1, quit = 0, ok = 1;
    Uint64 freq = SDL_GetPerformanceFrequency(), start = SDL_GetPerformanceCounter();
    for (int tic = 0; !quit; tic++) {
        SDL_Event e;
        while (SDL_PollEvent(&e)) {
            if (e.type == SDL_QUIT) quit = 1;
            if (e.type == SDL_KEYDOWN && !e.key.repeat) {
                if (e.key.keysym.scancode == SDL_SCANCODE_ESCAPE) quit = 1;
                if (e.key.keysym.sym >= '1' && e.key.keysym.sym <= '7') weapon = e.key.keysym.sym - '1';
            }
        }
        if (bot && tic >= bottics) quit = 1;
        if (quit) break;
        const uint8_t *keys;
        if (bot) { bot_keys(botkeys, tic); keys = botkeys; } else keys = SDL_GetKeyboardState(0);
        Cmd c = build(keys, weapon);
        weapon = -1;
        uint8_t b[4] = {(uint8_t)c.forward, (uint8_t)c.side, c.turn, c.buttons};
        if (write_all(to_child[1], b, 4)) { ok = 0; break; }
        fwrite(b, 1, 4, lmp);
        if (tic >= 1) {
            if (read_all(from_child[0], frame, FRAME)) { ok = 0; break; }
            for (int i = 0; i < W * H; i++) {
                const uint8_t *p = frame + 3 * frame[768 + i];
                argb[i] = 0xff000000u | (uint32_t)p[0] << 16 | (uint32_t)p[1] << 8 | p[2];
            }
            SDL_UpdateTexture(tex, 0, argb, W * 4);
            SDL_RenderClear(ren);
            SDL_RenderCopy(ren, tex, 0, 0);
            SDL_RenderPresent(ren);
        }
        if (!bot) {
            /* The 35 Hz clock: wait for the start of the next tic. */
            Uint64 due = start + (Uint64)(tic + 1) * freq / 35;
            for (Uint64 now = SDL_GetPerformanceCounter(); now < due; now = SDL_GetPerformanceCounter())
                SDL_Delay((Uint32)((due - now) * 1000 / freq > 1 ? (due - now) * 1000 / freq - 1 : 0));
        }
    }
    uint8_t end = 0x80;
    write_all(to_child[1], &end, 1);
    fwrite(&end, 1, 1, lmp);
    fclose(lmp);
    close(to_child[1]);
    int status = 0;
    waitpid(pid, &status, 0);
    SDL_Quit();
    if (!ok) fprintf(stderr, "shim: the game stopped answering (exit %d)\n", WEXITSTATUS(status));
    return ok ? 0 : 1;
}
