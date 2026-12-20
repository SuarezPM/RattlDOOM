/* RL-T012 reference: Chocolate Doom 3.1.1's own w_wad.c (unmodified). Prints the lump table, then answers
 * W_CheckNumForName for each line of stdin (one name per line). Before W_GenerateHashTable it scans backwards;
 * the hash chains, once built, also put the latest lump first, so both give the last match. */
#include <stdio.h>
#include <string.h>
#include "doomtype.h"
#include "w_wad.h"

int main(int argc, char **argv) {
    if (!W_AddFile(argv[1])) return 1;
    printf("numlumps %u\n", numlumps);
    for (unsigned i = 0; i < numlumps; i++)
        printf("lump %u %.8s %d %d\n", i, lumpinfo[i]->name, lumpinfo[i]->position, lumpinfo[i]->size);
    char q[64];
    while (fgets(q, sizeof q, stdin)) {
        q[strcspn(q, "\n")] = 0;
        int linear = W_CheckNumForName(q);
        printf("find %s %d\n", q, linear);
    }
    return 0;
}
