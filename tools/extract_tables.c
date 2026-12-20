// Compiled against the pinned Chocolate Doom 3.1.1 sources by tools/gen_tables.py; prints the tables as JSON.
#include <stdio.h>
#include "doomtype.h"
#include "tables.h"
#include "doom/info.h"
extern const byte rndtable_copy[256];
int main(void)
{
    printf("{\"finesine\":[");
    for (int i = 0; i < 5 * FINEANGLES / 4; i++) printf("%s%d", i ? "," : "", finesine[i]);
    printf("],\"finetangent\":[");
    for (int i = 0; i < FINEANGLES / 2; i++) printf("%s%d", i ? "," : "", finetangent[i]);
    printf("],\"tantoangle\":[");
    for (int i = 0; i <= SLOPERANGE; i++) printf("%s%u", i ? "," : "", (unsigned) tantoangle[i]);
    printf("],\"states\":[");
    for (int i = 0; i < NUMSTATES; i++)
        printf("%s[%d,%d,%d,%d,%d,%d]", i ? "," : "", (int) states[i].sprite, (int) states[i].frame, states[i].tics,
               (int) states[i].nextstate, states[i].misc1, states[i].misc2);
    printf("],\"mobjinfo\":[");
    for (int i = 0; i < NUMMOBJTYPES; i++) {
        mobjinfo_t *m = &mobjinfo[i];
        printf("%s[%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d]", i ? "," : "", m->doomednum, m->spawnstate,
               m->spawnhealth, m->seestate, m->seesound, m->reactiontime, m->attacksound, m->painstate, m->painchance, m->painsound,
               m->meleestate, m->missilestate, m->deathstate, m->xdeathstate, m->deathsound, m->speed, m->radius, m->height, m->mass,
               m->damage, m->activesound, m->flags, m->raisestate);
    }
    printf("],\"sprnames\":[");
    for (int i = 0; i < NUMSPRITES; i++) printf("%s\"%s\"", i ? "," : "", sprnames[i]);
    printf("]}\n");
    return 0;
}
