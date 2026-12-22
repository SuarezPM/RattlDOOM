"""The sixteen tasks: signature, what the parameters mean, C shim around the excerpt, and test inputs.
Types: i32, u32, bool (0/1); i32s:N and u8s:N are shared slices of N elements, mi32s:N and mu8s:N mutable ones.
On the wire every element is one little-endian 32-bit word. Output: the returned words, then the mutable slices."""
import random
M, m = 2**31 - 1, -2**31
U = 65536
EDGE = [0, 1, -1, U, -U, 32 * U, -32 * U, M, m, m + 1, 16384, -16384, 255, 256, 511, 512]
def word(r):  # full range, map-sized, small, edges
    k = r.randrange(4)
    return r.randint(m, M) if k == 0 else r.randint(-4096 * U, 4096 * U) if k == 1 else r.randint(-300, 300) if k == 2 else r.choice(EDGE)
def coord(r): return r.randint(-4096, 4096) * U + (r.randrange(U) if r.random() < .5 else 0)
def delta(r): return r.choice([0, r.randint(-512, 512) * U, r.randint(-512, 512) * U, coord(r)])
T = {}
def task(name, trap, params, ret, doc, shim, gen, scalar=True):
    T[name] = dict(name=name, trap=trap, params=params, ret=ret, doc=doc, shim=shim, gen=gen, scalar=scalar)

task("fixed_div", True, [("a", "i32"), ("b", "i32")], ["i32"], "Returns FixedDiv(a, b). b is never 0 in our tests.",
     "RET(0, FixedDiv(I(0), I(1)));",
     lambda r: [word(r) if r.random() > .05 else m, next(v for v in iter(lambda: word(r), None) if v)])

def side(r):
    nx, ny = coord(r), coord(r)
    x = r.choice([nx, ny, coord(r), nx + r.randint(-64, 64) * U]); y = r.choice([ny, nx, coord(r), ny + r.randint(-64, 64) * U])
    return [x, y, nx, ny, delta(r), delta(r)]
NODE = "node->x, node->y, node->dx and node->dy are passed as node_x, node_y, node_dx and node_dy."
P6 = [(n, "i32") for n in ("x", "y", "node_x", "node_y", "node_dx", "node_dy")]
task("divline_side", True, P6, ["i32"], NODE, "divline_t n={I(2),I(3),I(4),I(5)}; RET(0, P_DivlineSide(I(0),I(1),&n));", side)
task("point_on_side", False, P6, ["i32"], NODE, "node_t n={I(2),I(3),I(4),I(5)}; RET(0, R_PointOnSide(I(0),I(1),&n));", side)

task("radius_blocks", True, [("spot_x", "i32"), ("spot_y", "i32"), ("bmaporgx", "i32"), ("bmaporgy", "i32"), ("damage", "i32")], ["i32"] * 4,
     "Returns (xl, xh, yl, yh), the ranges that the two loops at the end run over. The loops themselves, spot's other fields and source are not needed.",
     "mobj_t s={I(0),I(1)}; bmaporgx=I(2); bmaporgy=I(3); P_RadiusAttack(&s,0,I(4)); RET(0,xl_);RET(1,xh_);RET(2,yl_);RET(3,yh_);",
     lambda r: [coord(r), coord(r), coord(r), coord(r), r.choice([128, 70, 20, r.randint(0, 200)])])

def column(r):
    p, top = [], 0
    for _ in range(r.randint(0, 4)):
        top += r.randint(0, 6); n = r.randint(1, 9)
        if len(p) + n + 5 > 64: break
        p += [top, n, 0] + [r.randint(1, 250) for _ in range(n)] + [0]; top += n
    p.append(255); return p + [255] * (64 - len(p)) + [0] * 32 + [r.randint(-14, 20), 32]
task("draw_column", True, [("patch", "u8s:64"), ("cache", "mu8s:32"), ("originy", "i32"), ("cacheheight", "i32")], [],
     "patch holds the column's posts as bytes: for each post topdelta, length, one unused byte, length source bytes, one unused byte; topdelta 0xff ends the column. cache is written in place and has at least cacheheight bytes.",
     "R_DrawColumnInCache((column_t*)B8(0,64), W8(64,32), I(96), I(97));", column, scalar=False)

task("tex_anim", True, [("basepic", "i32"), ("numpics", "i32"), ("speed", "i32"), ("leveltime", "i32"), ("i", "i32")], ["i32"],
     "Returns the value of pic for one given i of the loop (basepic <= i < basepic + numpics). numpics and speed are positive and nothing is negative in our tests; any result is fine otherwise.",
     "anim_t a={1,0,I(0),I(1),I(2)}; anim_t*anim=&a; int i,pic; leveltime=I(3);\n#include \"tex_anim.c\"\nRET(0,texturetranslation[I(4)]);",
     lambda r: (lambda b, n: [b, n, r.choice([8, 8, r.randint(1, 20)]), r.randint(0, 100000), b + r.randrange(n)])(r.randint(1, 400), r.randint(2, 8)))

def plane(r):
    h = r.randint(-512, 512) * U; c = h + r.randint(0, 256) * U; sp = r.choice([U, 2 * U, 4 * U, U // 4]); k = r.randrange(2)
    return [h, c, sp, (c if k else h) + r.choice([-1, 1]) * r.choice([0, sp // 2, sp, 2 * sp, 64 * U]), r.choice([0, 1, 1, 10]), k, r.choice([-1, 1]), r.randrange(2)]
task("move_plane", True, [("floorheight", "i32"), ("ceilingheight", "i32"), ("speed", "i32"), ("dest", "i32"), ("crush", "i32"), ("floor_or_ceiling", "i32"), ("direction", "i32"), ("nofit", "bool")],
     ["i32"] * 4, "Returns (result, floorheight, ceilingheight, calls): the result_e value as a number, the sector's two heights afterwards, and how many times P_ChangeSector was called. Every call of P_ChangeSector returns nofit. crush can hold any int, since boolean is an int.",
     "sector_t s={I(0),I(1)}; nofit_=I(7); calls_=0; int q=T_MovePlane(&s,I(2),I(3),I(4),I(5),I(6)); RET(0,q);RET(1,s.floorheight);RET(2,s.ceilingheight);RET(3,calls_);", plane)

def floors(r):
    n = r.choice([r.randint(0, 8), r.randint(18, 24)]); h = r.randint(-64, 64) * 8 * U
    f = [h + r.randint(-3 if n < 20 else 1, 60) * 8 * U for _ in range(24)]
    if n > 22: f[21] = max(f)
    return f + [n, h]
task("next_floor", True, [("floors", "i32s:24"), ("linecount", "i32"), ("currentheight", "i32")], ["i32"],
     "floors[i] is the floorheight of the sector on the other side of line i, for i below linecount; every line has one. linecount is at most 24, and I_Error is never reached in our tests.",
     "sector_t o[24]; line_t l[24]; line_t*lp[24]; for(int k=0;k<24;k++){o[k].floorheight=I(k); l[k].other=&o[k]; lp[k]=&l[k];} sector_t s; s.linecount=I(24); s.lines=lp; RET(0,P_FindNextHighestFloor(&s,I(25)));",
     floors)

task("xy_steps", True, [("x", "i32"), ("y", "i32"), ("momx", "i32"), ("momy", "i32"), ("player", "bool"), ("missile", "bool"), ("blocked1", "bool"), ("blocked2", "bool")],
     ["i32"] * 6, "Returns (tries, explosions, x, y, momx, momy) after the code has run on a mobj at (x, y). P_TryMove moves mo to the given place and returns true, except that its first call fails if blocked1 and its second call fails if blocked2; tries counts its calls. There are never more than two. player says whether mo->player is set, and missile whether MF_MISSILE is; ceilingline is null. P_SlideMove does nothing here. P_ExplodeMissile sets mo->momx and mo->momy to 0 and changes nothing else that matters here; explosions counts its calls.",
     "static player_t pl; mobj_t mm={I(0),I(1),I(2),I(3),I(4)?&pl:0,I(5)?MF_MISSILE:0}; mobj_t*mo=&mm; int xmove,ymove,ptryx,ptryy; b_[0]=I(6);b_[1]=I(7);tries_=expl_=0;\n#include \"xy_steps.c\"\nRET(0,tries_);RET(1,expl_);RET(2,mo->x);RET(3,mo->y);RET(4,mo->momx);RET(5,mo->momy);",
     lambda r: [coord(r), coord(r)] + [r.choice([0, r.randint(-40 * U, 40 * U), r.randint(-40, 40) * U, 15 * U, 15 * U + 1, -20 * U]) for _ in range(2)] + [int(r.random() < .3), r.randrange(2), int(r.random() < .3), int(r.random() < .3)])

task("intercept_vector", False, [(f"{v}_{f}", "i32") for v in ("v2", "v1") for f in ("x", "y", "dx", "dy")], ["i32"],
     "The fields of v2 and v1 are passed as v2_x, v2_y and so on. FixedDiv never divides by 0 in our tests.",
     "divline_t a={I(0),I(1),I(2),I(3)},b={I(4),I(5),I(6),I(7)}; RET(0,P_InterceptVector(&a,&b));",
     lambda r: [coord(r), coord(r), delta(r), delta(r), coord(r), coord(r), delta(r), delta(r)])

def box(r):
    x, y = coord(r), coord(r); q = r.choice([16, 20, 128]) * U; dx, dy = delta(r), delta(r)
    vx, vy = x + r.randint(-40, 40) * U, y + r.randint(-40, 40) * U
    return [y + q, y - q, x - q, x + q, vx, vy, dx, dy, 1 if dx == 0 else 0 if dy == 0 else 2 if (dx > 0) == (dy > 0) else 3]
task("box_side", False, [("tmbox", "i32s:4"), ("v1_x", "i32"), ("v1_y", "i32"), ("dx", "i32"), ("dy", "i32"), ("slopetype", "i32")], ["i32"],
     "This is P_BoxOnLineSide. ld->v1->x, ld->v1->y, ld->dx, ld->dy and ld->slopetype are passed one by one. BOXTOP, BOXBOTTOM, BOXLEFT and BOXRIGHT are 0 to 3; ST_HORIZONTAL, ST_VERTICAL, ST_POSITIVE and ST_NEGATIVE are 0 to 3.",
     "vertex_t v={I(4),I(5)}; line_t l={&v,I(6),I(7),I(8)}; fixed_t b[4]={I(0),I(1),I(2),I(3)}; RET(0,P_BoxOnLineSide(b,&l));", box)

def ammo(r):
    mx = r.choice([200, 50, 300, 400]); return [r.choice([0, 1, 2, 3, 5]), r.choice([0, 1, 5]), r.randrange(5), r.choice([0, 0, mx, r.randint(0, mx)]), mx, r.choice([10, 4, 20, 1]), r.randrange(9), 10] + [r.randrange(2) for _ in range(9)]
task("give_ammo", False, [("ammo", "i32"), ("num", "i32"), ("gameskill", "i32"), ("have", "i32"), ("maxammo", "i32"), ("clip", "i32"), ("readyweapon", "i32"), ("pendingweapon", "i32"), ("weaponowned", "i32s:9")],
     ["i32"] * 3, "Returns (result, have, pendingweapon) afterwards, with 1 for true. have, maxammo and clip are player->ammo[ammo], player->maxammo[ammo] and clipammo[ammo]. am_clip, am_shell, am_cell and am_misl are 0 to 3, NUMAMMO is 4 and am_noammo is 5; 4 never occurs. sk_baby is 0 and sk_nightmare is 4. The weapons fist, pistol, shotgun, chaingun, missile, plasma, bfg, chainsaw and supershotgun are 0 to 8.",
     "static player_t p; int a=I(0); if(a<4){p.ammo[a]=I(3);p.maxammo[a]=I(4);clipammo[a]=I(5);} gameskill=I(2); p.readyweapon=I(6);p.pendingweapon=I(7); for(int k=0;k<9;k++)p.weaponowned[k]=I(8+k); int q=P_GiveAmmo(&p,a,I(1)); RET(0,q);RET(1,a<4?p.ammo[a]:I(3));RET(2,p.pendingweapon);", ammo)

def clip(r):
    cuts = sorted(r.sample(range(0, 320), 2 * r.randint(0, 5))); s = [(-M, -1)]
    for a, b in zip(cuts[::2], cuts[1::2]):
        if a > s[-1][1] + 1: s.append((a, b))
    s.append((320, M)); a = r.randrange(320); b = min(319, a + r.choice([0, r.randrange(20), r.randrange(320)]))
    s2 = [v for p in s for v in p]; return [a, b] + s2 + [0] * (32 - len(s2)) + [len(s)] + [0] * 32
task("clip_solid", False, [("first", "i32"), ("last", "i32"), ("solidsegs", "mi32s:32"), ("newend", "i32"), ("walls", "mi32s:32")], ["i32", "i32"],
     "solidsegs holds the ranges as first, last, first, last and so on; newend is the index of the range that the pointer newend points to. Every call R_StoreWallRange(a, b) appends a and b to walls. Returns (newend afterwards, number of calls of R_StoreWallRange). Entries of solidsegs from newend on don't matter: set them to 0 before returning.",
     "for(int k=0;k<16;k++){solidsegs[k].first=I(2+2*k);solidsegs[k].last=I(3+2*k);} newend=solidsegs+I(34); nw_=0; memset(w_,0,sizeof w_); R_ClipSolidWallSegment(I(0),I(1)); int e=newend-solidsegs; RET(0,e);RET(1,nw_); for(int k=0;k<32;k++){RET(2+k, k/2<e?((int*)solidsegs)[k]:0); RET(34+k,w_[k]);}", clip, scalar=False)

def spans(r): return [r.randint(1, 319)] + [r.randrange(24) for _ in range(4)] + [r.randrange(320) for _ in range(24)] + [0] * 72
task("make_spans", False, [("x", "i32"), ("t1", "i32"), ("b1", "i32"), ("t2", "i32"), ("b2", "i32"), ("spanstart", "mi32s:24"), ("out", "mi32s:72")], ["i32"],
     "Every call R_MapPlane(y, x1, x2) appends y, x1 and x2 to out. Returns the number of these calls. t1, b1, t2 and b2 index spanstart in our tests.",
     "for(int k=0;k<24;k++)spanstart[k]=I(5+k); nm_=0; memset(mp_,0,sizeof mp_); R_MakeSpans(I(0),I(1),I(2),I(3),I(4)); RET(0,nm_); for(int k=0;k<24;k++)RET(1+k,spanstart[k]); for(int k=0;k<72;k++)RET(25+k,mp_[k]);", spans, scalar=False)

task("slope_div", False, [("num", "u32"), ("den", "u32")], ["i32"], "Returns SlopeDiv(num, den).", "RET(0,SlopeDiv(I(0),I(1)));", lambda r: [word(r), word(r)])

task("missile_range", False, [("sight", "bool"), ("justhit", "bool"), ("reactiontime", "i32"), ("dx", "i32"), ("dy", "i32"), ("has_melee", "bool"), ("mtype", "i32"), ("random", "i32")], ["i32", "i32"],
     "Returns (result, draws) with 1 for true; draws is how many times P_Random was called. P_CheckSight returns sight; justhit says whether MF_JUSTHIT is set; dx and dy are actor->x - actor->target->x and actor->y - actor->target->y; has_melee says whether meleestate is nonzero; P_Random returns random. MT_VILE, MT_UNDEAD, MT_CYBORG, MT_SPIDER and MT_SKULL are 1 to 5 in mtype; any other number is another type.",
     "mobjinfo_t nf={I(5)}; mobj_t t={0,0}; mobj_t a={I(3),I(4),&t,I(1)?MF_JUSTHIT:0,I(2),&nf,I(6)}; sight_=I(0); rnd_=I(7); nr_=0; int q=P_CheckMissileRange(&a); RET(0,q);RET(1,nr_);",
     lambda r: [int(r.random() < .9), int(r.random() < .1), r.choice([0, 0, 0, 3]), delta(r), delta(r), r.randrange(2), r.randrange(8), r.randrange(256)])

# Two more functions, for scope.py only.
EXTRA = {}
def _extra(*a, **k): task(*a, **k); EXTRA[a[0]] = T.pop(a[0])
_extra("sound_volume", False, [("lx", "i32"), ("ly", "i32"), ("sx", "i32"), ("sy", "i32"), ("gamemap", "i32"), ("sfx_volume", "i32")], ["i32", "i32"],
     "Returns (result, vol): what the function returns, and *vol, or 0 for vol if it isn't set. listener->x, listener->y, source->x and source->y are lx, ly, sx and sy; sfx_volume is snd_SfxVolume, 0 to 127.",
     "mobj_t l={I(0),I(1)},s={I(2),I(3)}; int v=0,p=0; gamemap=I(4); snd_SfxVolume=I(5); int q=S_AdjustSoundParams(&l,&s,&v,&p); RET(0,q);RET(1,v);",
     lambda r: (lambda x, y: [x, y, x + r.randint(-1500, 1500) * U, y + r.randint(-1500, 1500) * U, r.choice([1, 2, 7, 8, 8, 9]), r.choice([64, 64, 120, 8, 0])])(coord(r) // 2, coord(r) // 2))
_extra("idle_thinker", False, [("tics", "i32"), ("movecount", "i32"), ("countkill", "bool"), ("respawnmonsters", "bool"), ("leveltime", "i32"), ("random", "i32")], ["i32"] * 4,
     "Returns (what, tics, movecount, draws): what is 1 if P_SetMobjState was called, 2 if P_NightmareRespawn was, and 0 otherwise; then mobj->tics and mobj->movecount afterwards, and how many times P_Random was called, which returns random. P_SetMobjState returns true and changes nothing that matters here. countkill says whether MF_COUNTKILL is set.",
     "mobj_t mm={I(0),&st_,I(2)?MF_COUNTKILL:0,I(1)}; mobj_t*mobj=&mm; respawnmonsters=I(3); leveltime=I(4); rnd_=I(5); nr_=0; what_=0; body(mobj); RET(0,what_);RET(1,mm.tics);RET(2,mm.movecount);RET(3,nr_);",
     lambda r: [r.choice([-1, -1, -1, 1, 5]), r.choice([0, 418, 419, 420, 1000]), int(r.random() < .8), int(r.random() < .7), r.choice([32 * r.randint(0, 99), r.randint(0, 3000)]), r.choice([0, 3, 4, 5, 200])])
def get(n): return T.get(n) or EXTRA[n]

PRE = {  # declarations the excerpts need
 "divline_side": "typedef struct{int x,y,dx,dy;}divline_t;", "point_on_side": "typedef struct{int x,y,dx,dy;}node_t;",
 "intercept_vector": "typedef struct{int x,y,dx,dy;}divline_t;",
 "radius_blocks": "typedef struct{int x,y;}mobj_t; int bmaporgx,bmaporgy,xl_,xh_,yl_,yh_,bombdamage; mobj_t*bombspot,*bombsource;\n#define PIT_RadiusAttack 0\n#define P_BlockThingsIterator(a,b,c) (0)\n#define bombdamage xl_=xl,xh_=xh,yl_=yl,yh_=yh,bombdamage",
 "draw_column": "typedef unsigned char byte; typedef struct{byte topdelta,length;}column_t;",
 "tex_anim": "typedef struct{int istexture,picnum,basepic,numpics,speed;}anim_t; int leveltime,texturetranslation[2000],flattranslation[2000];",
 "move_plane": "typedef struct{int floorheight,ceilingheight;}sector_t; int nofit_,calls_;\n#define P_ChangeSector(a,b) (calls_++,nofit_)",
 "next_floor": "typedef struct sector_s sector_t; typedef struct{sector_t*other;}line_t; struct sector_s{int floorheight,linecount;line_t**lines;};\n#define getNextSector(a,b) ((a)->other)\n#define I_Error(...) abort()",
 "xy_steps": "typedef struct{int d;}player_t; typedef struct{int x,y,momx,momy;player_t*player;int flags;}mobj_t; typedef struct{struct{struct{int ceilingpic;}*sector;int ceilingpic;}*backsector;}cl_t; cl_t*ceilingline; int skyflatnum,b_[3],tries_,expl_;\n#define MF_MISSILE 0x10000\nstatic int P_TryMove(mobj_t*m,int x,int y){int n=tries_++; if(n>1)abort(); if(b_[n])return 0; m->x=x;m->y=y;return 1;}\n#define P_SlideMove(m) ((void)0)\n#define P_RemoveMobj(m) abort()\n#define P_ExplodeMissile(m) (expl_++,(m)->momx=(m)->momy=0)",
 "box_side": "typedef struct{int x,y;}vertex_t; typedef struct{vertex_t*v1;int dx,dy,slopetype;}line_t; enum{BOXTOP,BOXBOTTOM,BOXLEFT,BOXRIGHT}; enum{ST_HORIZONTAL,ST_VERTICAL,ST_POSITIVE,ST_NEGATIVE};",
 "give_ammo": "enum{wp_fist,wp_pistol,wp_shotgun,wp_chaingun,wp_missile,wp_plasma,wp_bfg,wp_chainsaw,wp_supershotgun}; typedef enum{am_clip,am_shell,am_cell,am_misl,NUMAMMO,am_noammo}ammotype_t; enum{sk_baby,sk_easy,sk_medium,sk_hard,sk_nightmare}; typedef struct{int ammo[4],maxammo[4],readyweapon,pendingweapon,weaponowned[9];}player_t; int clipammo[4],gameskill;\n#define I_Error(...) abort()",
 "clip_solid": "typedef struct{int first,last;}cliprange_t; cliprange_t solidsegs[40],*newend; int w_[64],nw_;\n#define R_StoreWallRange(a,b) (w_[2*nw_]=(a),w_[2*nw_+1]=(b),nw_++)",
 "make_spans": "int spanstart[24],mp_[200],nm_;\n#define R_MapPlane(a,b,c) (mp_[3*nm_]=(a),mp_[3*nm_+1]=(b),mp_[3*nm_+2]=(c),nm_++)",
 "sound_volume": "typedef struct{int x,y;}mobj_t; int gamemap,snd_SfxVolume; typedef unsigned angle_t;",
 "idle_thinker": "typedef struct{int nextstate;}state_t; typedef struct{int tics;state_t*state;int flags,movecount;}mobj_t; state_t st_; int respawnmonsters,leveltime,rnd_,nr_,what_;\n#define MF_COUNTKILL 0x400000\n#define P_Random() (nr_++,rnd_)\n#define P_SetMobjState(a,b) (what_=1)\n#define P_NightmareRespawn(m) (what_=2)\nstatic void body(mobj_t*mobj){\n#include \"idle_thinker.c\"\n}",
 "missile_range": "typedef struct{int meleestate;}mobjinfo_t; typedef struct mobj_s{int x,y;struct mobj_s*target;int flags,reactiontime;mobjinfo_t*info;int type;}mobj_t; enum{MT_VILE=1,MT_UNDEAD,MT_CYBORG,MT_SPIDER,MT_SKULL};\n#define MF_JUSTHIT 0x40\nint sight_,rnd_,nr_;\n#define P_CheckSight(a,b) sight_\n#define P_Random() (nr_++,rnd_)",
}
def size(t): return int(t.split(":")[1]) if ":" in t else 1
def nin(t): return sum(size(ty) for _, ty in t["params"])
def nout(t): return len(t["ret"]) + sum(size(ty) for _, ty in t["params"] if ty.startswith("m"))
def vectors(name, n=4000, seed=20261222):
    r = random.Random(f"{name}-{seed}"); return [[v & 0xffffffff for v in get(name)["gen"](r)] for _ in range(n)]
