#!/bin/bash
# Build and run extract_tables.c against the pinned sources (in bwrap, offline). Output: JSON on stdout → $1.
set -euo pipefail
SRC_TGZ=/home/thelinconx/Proyectos/project_rattle/workspaces/lab/refdata/chocolate-doom/chocolate-doom-3.1.1.tar.gz
echo "1edcc41254bdc194beb0d33e267fae306556c4d24110a1d3d3f865717f25da23  $SRC_TGZ" | sha256sum -c --quiet
rm -rf /work/x && mkdir -p /work/x && tar -xzf "$SRC_TGZ" -C /work/x --strip-components=1
cd /work/x/src
printf '#define PACKAGE_NAME "x"\n#define PACKAGE_STRING "x"\n#define PROGRAM_PREFIX "x"\n' > config.h
cc -O0 -w -I. -Idoom -o /work/extract /home/thelinconx/Proyectos/project_rattle/workspaces/rattloom/tools/extract_tables.c tables.c doom/info.c \
   -Wl,--unresolved-symbols=ignore-all
/work/extract > "$1"
sed -n '/^static const unsigned char rndtable\[256\]/,/};/p' doom/m_random.c > "$1.rndtable.c"
grep -E '^\s*\{SPR_' doom/info.c > "$1.states.c"
