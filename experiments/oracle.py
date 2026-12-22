"""Compiles each excerpt with its shim (gcc -O2 -fwrapv) and writes WORK/NAME.in and WORK/NAME.out. Usage: oracle.py WORK [CC FLAGS...]"""
import pathlib, struct, subprocess, sys
import tasks
H = pathlib.Path(__file__).resolve().parent; W = pathlib.Path(sys.argv[1]); W.mkdir(parents=True, exist_ok=True)
flags = sys.argv[2:] or ["-O2", "-fwrapv"]
for n, t in {**tasks.T, **tasks.EXTRA}.items():
    ni, no = tasks.nin(t), tasks.nout(t)
    inc = n in ("tex_anim", "xy_steps", "idle_thinker")
    src = f"""#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <limits.h>
static int in[{ni}], out[{max(no, 1) + 200}];
static unsigned char b8[256], w8[256];
#define I(k) (in[k])
#define RET(k,v) (out[k]=(v))
static unsigned char*B8(int o,int n){{for(int k=0;k<n;k++)b8[k]=in[o+k];return b8;}}
static unsigned char*W8(int o,int n){{for(int k=0;k<n;k++)w8[k]=in[o+k];return w8;}}
{tasks.PRE.get(n, '')}
{'typedef int fixed_t;' if inc else f'#include "{n}.c"'}
static void run(void){{ {t['shim']}
}}
int main(void){{while(fread(in,4,{ni},stdin)=={ni}){{ run(); {'for(int k=0;k<32;k++)out[k]=w8[k];' if n == 'draw_column' else ''} fwrite(out,4,{no},stdout);}}}}
"""
    (W / f"{n}.oracle.c").write_text(src)
    subprocess.run(["gcc", *flags, "-w", "-I", H / "tasks", W / f"{n}.oracle.c", "-o", W / f"{n}.oracle"], check=True)
    v = tasks.vectors(n); data = b"".join(struct.pack(f"<{ni}I", *x) for x in v); (W / f"{n}.in").write_bytes(data)
    out = subprocess.run([W / f"{n}.oracle"], input=data, capture_output=True, check=True).stdout
    assert len(out) == 4 * no * len(v), (n, len(out)); (W / f"{n}.out").write_bytes(out)
    print(f"{n:17} in {ni:3} out {no:3} vectors {len(v)} distinct outputs {len(set(out[i:i+4*no] for i in range(0, len(out), 4*no)))}")
