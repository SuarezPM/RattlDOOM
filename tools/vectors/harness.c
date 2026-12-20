/* RL-T010/T011 reference vectors from Chocolate Doom 3.1.1's own m_fixed.c and m_random.c (compiled unmodified).
 * fixed N SEED: writes N pairs (a, b) as little-endian int32 to pairs.bin and (FixedMul, FixedDiv) to expect.bin.
 * random: writes 512 P_Random then 512 M_Random (after M_ClearRandom) as bytes to random.bin.
 * Pairs mix full-range values, small magnitudes and edge values; FixedDiv(INT_MIN, x) is skipped (C UB in abs). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "m_fixed.h"
#include "m_random.h"

static uint32_t s;
static uint32_t next(void) { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
static int32_t pick(void) {
    static const int32_t edge[] = {0, 1, -1, 2, -2, 65536, -65536, 16384, -16384, INT_MAX, INT_MIN + 1, 32767, -32768};
    switch (next() % 4) {
    case 0: return (int32_t) next();
    case 1: return (int32_t) (next() % 131072) - 65536;
    case 2: return (int32_t) (next() % 0x1000000) - 0x800000;
    default: return edge[next() % (sizeof edge / sizeof edge[0])];
    }
}

int main(int argc, char **argv) {
    if (argc >= 2 && !strcmp(argv[1], "random")) {
        FILE *f = fopen("random.bin", "wb");
        M_ClearRandom();
        for (int i = 0; i < 512; i++) fputc(P_Random(), f);
        for (int i = 0; i < 512; i++) fputc(M_Random(), f);
        fclose(f);
        return 0;
    }
    int n = argc >= 3 ? atoi(argv[2]) : 10000;
    s = argc >= 4 ? (uint32_t) strtoul(argv[3], 0, 10) : 20261220u;
    FILE *p = fopen("pairs.bin", "wb"), *e = fopen("expect.bin", "wb");
    for (int i = 0; i < n; i++) {
        int32_t a = pick(), b = pick();
        if (a == INT_MIN) a = INT_MIN + 1;
        int32_t m = FixedMul(a, b), d = FixedDiv(a, b);
        fwrite(&a, 4, 1, p); fwrite(&b, 4, 1, p);
        fwrite(&m, 4, 1, e); fwrite(&d, 4, 1, e);
    }
    fclose(p); fclose(e);
    return 0;
}
