/* The sound card in a browser: tools/live/audio.h as it is, compiled to WebAssembly. worklet.js calls it. */
#include <stddef.h>
#include <stdint.h>
extern uint8_t __heap_base;
void *memset(void *p, int c, size_t n) { uint8_t *b = p; while (n--) *b++ = (uint8_t)c; return p; }
int memcmp(const void *a, const void *b, size_t n) { const uint8_t *x = a, *y = b; for (; n; n--, x++, y++) if (*x != *y) return *x - *y; return 0; }
static void lump_name(char *to, const char *name) { *to++ = 'd'; *to++ = 's'; while ((*to++ = *name++)) {} }
#define snprintf(to, size, format, name) lump_name(to, name)
/* open_card reads a file, which there isn't one of here. It is never called. */
typedef struct FILE FILE;
#define fopen(path, mode) ((FILE *)0)
#define fseek(f, at, from) ((void)0)
#define ftell(f) 0
#define rewind(f) ((void)0)
#define fread(to, size, n, f) 0
#define fclose(f) ((void)0)
#define malloc(n) ((void *)0)
#define SEEK_END 0
#include "../live/audio.h"

static uint8_t call[6]; static float out[2 * 4096];
/* The WAD goes to where start(size) says. */
uint8_t *start(uint32_t size) {
    size_t need = (size_t)&__heap_base + size, have = __builtin_wasm_memory_size(0) * 65536;
    if (need > have && __builtin_wasm_memory_grow(0, (need - have + 65535) / 65536) == (size_t)-1) return 0;
    wad = &__heap_base; wadlen = size; silence(); (void)open_card; return wad;
}
uint8_t *record(void) { return call; }
void play(void) { card_call(call); }
float *render(int samples) { if (samples > 4096) samples = 4096; mix(0, (Uint8 *)out, samples * 8); return out; }
