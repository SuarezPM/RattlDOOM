// The candidate rules of the game, asked of Chocolate Doom itself (v2, RL-T058). Never changes the game: each checked function was
// renamed NAME_rl by build.py, and the wrapper here compares the state before and after. Writes counts and first violations to $RL_RULES.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "doomdef.h"
#include "doomstat.h"
#include "d_player.h"
#include "info.h"
#include "m_random.h"
#include "p_local.h"
#include "p_spec.h"
#include "r_state.h"
extern int prndindex;
enum { R1, R1N, R2, R3, R4, R5, R6A, R6B, R7, R8, R9, R10, R10N, R11, R12, NR };
static const char *name[NR] = {"1","1n","2","3","4","5","6a","6b","7","8","9","10","10n","11","12"};
static long asked[NR], broken[NR]; static char first[NR][200];
static void done(void)
{
    const char *p = getenv("RL_RULES"); FILE *f = p ? fopen(p, "w") : NULL; if (!f) return;
    for (int i = 0; i < NR; i++) fprintf(f, "{\"rule\":\"%s\",\"asked\":%ld,\"broken\":%ld,\"first\":\"%s\"}\n", name[i], asked[i], broken[i], first[i]);
    fclose(f);
}
static void rule(int r, int ok, const char *what, int a, int b)
{
    static int on; if (!on) { on = 1; atexit(done); }
    asked[r]++; if (ok) return;
    if (!broken[r]++) snprintf(first[r], sizeof first[r], "E%dM%d tic %d: %s %d %d", gameepisode, gamemap, leveltime, what, a, b);
}
static unsigned long long H(unsigned long long h, long long v) { return (h ^ (unsigned long long) v) * 0x100000001b3ULL; }
static unsigned long long movers(void)
{
    unsigned long long h = 0xcbf29ce484222325ULL;
    for (int i = 0; i < numsectors; i++)
    {
        sector_t *s = &sectors[i]; h = H(H(H(H(h, s->floorheight), s->ceilingheight), s->special), (long long) (size_t) s->specialdata);
        if (s->specialdata) for (int k = 0; k < 12; k++) h = H(h, ((int *) s->specialdata)[k]);
    }
    for (int i = 0; i < numlines; i++) h = H(h, lines[i].special);
    return h;
}
static int colour(int sp)
{
    switch (sp) { case 26: case 32: case 99: case 133: return 0; case 27: case 34: case 136: case 137: return 1; case 28: case 33: case 134: case 135: return 2; }
    return -1;
}
static int has(player_t *p, int c) { return p->cards[c] || p->cards[c + 3]; }

// 1: a locked line does nothing without its key
void EV_VerticalDoor_rl(line_t *, mobj_t *); int EV_DoLockedDoor_rl(line_t *, vldoor_e, mobj_t *);
void EV_VerticalDoor(line_t *l, mobj_t *t)
{
    int c = colour(l->special), sp = l->special, ask = c >= 0 && (!t->player || !has(t->player, c)); unsigned long long h = ask ? movers() : 0;
    EV_VerticalDoor_rl(l, t); if (ask) rule(R1, h == movers(), "line special", sp, 0);
}
int EV_DoLockedDoor(line_t *l, vldoor_e ty, mobj_t *t)
{
    int c = colour(l->special), sp = l->special, ask = c >= 0 && (!t->player || !has(t->player, c)); unsigned long long h = ask ? movers() : 0;
    int r = EV_DoLockedDoor_rl(l, ty, t); if (ask) rule(R1, h == movers(), "line special", sp, 0); return r;
}
// 2: keys only by touching them
static int given[MAXPLAYERS][NUMCARDS], had[MAXPLAYERS][NUMCARDS];
void P_GiveCard_rl(player_t *, card_t); void P_GiveCard(player_t *p, card_t c) { given[p - players][c] = 1; P_GiveCard_rl(p, c); }
// 4: a shot costs what its weapon says
#define SHOT(F, N) void F##_rl(player_t *, pspdef_t *); void F(player_t *p, pspdef_t *s) { ammotype_t a = weaponinfo[p->readyweapon].ammo; \
    int b = p->ammo[a]; F##_rl(p, s); rule(R4, p->ammo[a] == b - (N), #F, b, p->ammo[a]); }
SHOT(A_FirePistol, 1) SHOT(A_FireShotgun, 1) SHOT(A_FireShotgun2, 2) SHOT(A_FireCGun, 1) SHOT(A_FireMissile, 1) SHOT(A_FirePlasma, 1) SHOT(A_FireBFG, 40)
// 5: the dead neither walk nor shoot
void P_PlayerThink_rl(player_t *);
void P_PlayerThink(player_t *p)
{
    int dead = p->playerstate == PST_DEAD, b[NUMAMMO], x = p->mo->momx, y = p->mo->momy, f = 1; memcpy(b, p->ammo, sizeof b);
    P_PlayerThink_rl(p); if (!dead) return;
    for (int i = 0; i < NUMAMMO; i++) f &= p->ammo[i] == b[i];
    rule(R5, f && p->mo->momx == x && p->mo->momy == y, "weapon", p->readyweapon, f);
}
// 7, 8: invulnerability and armour. 10: who was hurt by the explosion in course
static mobj_t *blast; static int reach;
static int away(mobj_t *t, mobj_t *s) { fixed_t dx = abs(t->x - s->x), dy = abs(t->y - s->y), d = dx > dy ? dx : dy; d = (d - t->radius) >> FRACBITS; return d < 0 ? 0 : d; }
void P_DamageMobj_rl(mobj_t *, mobj_t *, mobj_t *, int);
void P_DamageMobj(mobj_t *t, mobj_t *i, mobj_t *s, int d)
{
    player_t *p = t->player; int h = p ? p->health : 0, a = p ? p->armorpoints : 0, ty = p ? p->armortype : 0, live = t->health > 0 && (t->flags & MF_SHOOTABLE);
    int inv = p && ((p->cheats & CF_GODMODE) || p->powers[pw_invulnerability]);
    if (blast && i == blast) rule(R10, away(t, blast) < reach, "distance, reach", away(t, blast), reach);
    P_DamageMobj_rl(t, i, s, d); if (!p || !live) return;
    if (inv && d < 1000) rule(R7, p->health == h, "damage", d, h - p->health);
    else
    {
        int e = gameskill == sk_baby ? d >> 1 : d, sv = ty == 1 ? e / 3 : ty == 2 ? e / 2 : 0; if (sv > a) sv = a;
        if (t->subsector->sector->special != 11) rule(R8, a - p->armorpoints == sv && p->armorpoints <= a, "damage, taken by the armour", d, a - p->armorpoints);
    }
}
// 9: a kill counts once
void P_KillMobj_rl(mobj_t *, mobj_t *);
void P_KillMobj(mobj_t *s, mobj_t *t)
{
    int n = 0, m = 0, counts = (t->flags & MF_COUNTKILL) != 0, corpse = t->flags & MF_CORPSE; for (int i = 0; i < MAXPLAYERS; i++) n += players[i].killcount;
    P_KillMobj_rl(s, t); for (int i = 0; i < MAXPLAYERS; i++) m += players[i].killcount;
    rule(R9, !corpse && m - n == (counts && ((s && s->player) || !netgame)), "added, corpse", m - n, corpse);
}
// 10, 10n: the reach of an explosion
void P_RadiusAttack_rl(mobj_t *, mobj_t *, int);
void P_RadiusAttack(mobj_t *spot, mobj_t *src, int dmg)
{
    static mobj_t *in[4096]; static int hp[4096]; int n = 0; mobj_t *ob = blast; int or = reach;
    for (thinker_t *th = thinkercap.next; th != &thinkercap; th = th->next)
    {
        mobj_t *m = (mobj_t *) th; if (th->function.acp1 != (actionf_p1) P_MobjThinker || !(m->flags & MF_SHOOTABLE) || m->health <= 0) continue;
        if (m->type == MT_CYBORG || m->type == MT_SPIDER || (m->player && m->player->powers[pw_invulnerability]) || away(m, spot) >= dmg || n == 4096) continue;
        if (P_CheckSight(m, spot)) { in[n] = m; hp[n++] = m->health; }
    }
    blast = spot; reach = dmg; P_RadiusAttack_rl(spot, src, dmg); blast = ob; reach = or;
    for (int i = 0; i < n; i++) rule(R10N, in[i]->health < hp[i], "spared: type, distance", in[i]->type, away(in[i], spot));
}
// 11: a door between its floor and its top
void T_VerticalDoor_rl(vldoor_t *);
void T_VerticalDoor(vldoor_t *d)
{
    sector_t *s = d->sector; fixed_t b = s->ceilingheight, top = d->topheight; int dir = d->direction; T_VerticalDoor_rl(d);
    if (dir == 0) return;
    rule(R11, s->ceilingheight >= s->floorheight && s->ceilingheight <= (b > top ? b : top), "ceiling, top", s->ceilingheight >> 16, top >> 16);
}
// 12: showing and sounding never draw from the game's random numbers
boolean D_Display_rl(void); boolean D_Display(void) { int p = prndindex; boolean r = D_Display_rl(); rule(R12, p == prndindex, "display", p, prndindex); return r; }
void S_StartSound_rl(void *, int); void S_StartSound(void *o, int s) { int p = prndindex; S_StartSound_rl(o, s); rule(R12, p == prndindex, "sound", s, 0); }

// at every tic: 1n, 2, 3, 6
static fixed_t *start; static int nstart, lastmap = -1;
void RL_RulesTic(void)
{
    static int anykey[3]; int map = gameepisode * 100 + gamemap; if (gamestate != GS_LEVEL) { lastmap = -1; return; }
    if (map != lastmap || leveltime <= 1)
    {
        lastmap = map; start = realloc(start, numsectors * sizeof *start); nstart = numsectors; for (int i = 0; i < numsectors; i++) start[i] = sectors[i].ceilingheight;
        memset(anykey, 0, sizeof anykey); memset(given, 0, sizeof given); for (int i = 0; i < MAXPLAYERS; i++) for (int c = 0; c < NUMCARDS; c++) had[i][c] = players[i].cards[c];
    }
    for (int i = 0; i < MAXPLAYERS; i++) if (playeringame[i])
    {
        player_t *p = &players[i];
        for (int c = 0; c < NUMCARDS; c++) { if (p->cards[c] && !had[i][c]) rule(R2, given[i][c], "card", c, i); had[i][c] = p->cards[c]; anykey[c % 3] |= p->cards[c]; }
        for (int a = 0; a < NUMAMMO; a++) rule(R3, p->ammo[a] >= 0 && p->ammo[a] <= p->maxammo[a], "ammunition, kind", p->ammo[a], a);
        if (p->playerstate == PST_REBORN) continue;
        rule(R6A, p->health >= 0 && p->health <= 200 && (p->playerstate == PST_DEAD) == (p->health == 0), "health, state", p->health, p->playerstate);
        rule(R6B, p->mo->health == p->health, "health, body", p->health, p->mo->health);
    }
    for (int i = 0; i < numlines && nstart == numsectors; i++)
    {
        int c = colour(lines[i].special), sp = lines[i].special; if (c < 0 || anykey[c]) continue;
        if (sp <= 34) { if (lines[i].backsector) { int k = lines[i].backsector - sectors; rule(R1N, sectors[k].ceilingheight == start[k], "sector moved, line", k, i); } }
        else for (int k = 0; k < numsectors; k++) if (sectors[k].tag == lines[i].tag) rule(R1N, sectors[k].ceilingheight == start[k], "sector moved, line", k, i);
    }
}
