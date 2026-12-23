// A sound card for the oracle: it plays nothing, says when each sound would end, counted in tics, and writes every call that reaches it.
#include <stdio.h>
#include <stdlib.h>
extern int gametic; static int rl_end[64];
static FILE *RL_S(void) { static FILE *f; static int k; if (!k) { const char *p = getenv("RL_SOUND"); k = 1; f = p ? fopen(p, "w") : NULL; } return f; }
#define RL_LOG(...) do { FILE *f_ = RL_S(); if (f_) { fprintf(f_, "%d ", gametic); fprintf(f_, __VA_ARGS__); fputc('\n', f_); } } while (0)
