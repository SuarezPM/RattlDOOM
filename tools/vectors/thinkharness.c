// RL-T014 fixture: thinker-list order from Chocolate Doom 3.1.1's own P_InitThinkers / P_AddThinker /
// P_RemoveThinker / P_RunThinkers. thinkfns.c is cut verbatim from src/doom/p_tick.c by run.sh.
#include <stdio.h>
#include <stdlib.h>
#include "d_think.h"

thinker_t thinkercap;
static void Z_Free(void *p) { free(p); }
#include "thinkfns.c"

typedef struct { thinker_t thinker; int tag; } labeled_t;
static int tic;
static labeled_t *by_tag[16];

static void think(void *p);
static labeled_t *spawn(int tag) {
    labeled_t *t = calloc(1, sizeof *t);
    t->tag = tag; t->thinker.function.acp1 = think; by_tag[tag] = t;
    P_AddThinker(&t->thinker);
    return t;
}
static void kill(int tag) { P_RemoveThinker(&by_tag[tag]->thinker); }

// The script, shared with crates/thinkers/src/tests.rt.
static void think(void *p) {
    labeled_t *t = p;
    printf(" %d", t->tag);
    if (tic == 1 && t->tag == 3) { spawn(6); kill(4); }
    if (tic == 1 && t->tag == 5) kill(1);
    if (tic == 1 && t->tag == 6) spawn(7);
    if (tic == 1 && t->tag == 7) kill(7);
    if (tic == 2 && t->tag == 6) kill(3);
}

int main(void) {
    P_InitThinkers();
    for (int k = 1; k <= 5; k++) spawn(k);
    kill(2);
    for (tic = 1; tic <= 3; tic++) {
        if (tic == 3) spawn(8);
        printf("tic %d:", tic); P_RunThinkers(); printf("\n");
        printf("list %d:", tic);
        for (thinker_t *c = thinkercap.next; c != &thinkercap; c = c->next)
            printf(" %d%s", ((labeled_t *)c)->tag, c->function.acv == (actionf_v)(-1) ? "x" : "");
        printf("\n");
    }
    return 0;
}
