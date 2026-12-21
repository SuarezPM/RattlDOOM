#!/bin/bash
# RL-T023…T025 Verify: build every crate and //app:rattloom with proofs from nothing — fresh output base, fresh
# ANTT_CACHE_DIR, no disk cache (so the Rattle library is re-proved too) — then run the verdict executable.
# Usage: METRICS=FILE tools/fresh_verdict.sh WORKDIR
set -uo pipefail
proj=/home/thelinconx/Proyectos/project_rattle; rl=$proj/workspaces/rattloom; W=$1
rm -rf "$W" && mkdir -p "$W"
B="$proj/workspaces/lab/toolchain/bin/bazel --output_user_root=$W/ob --host_jvm_args=-Xmx3g --max_idle_secs=120"
cd $rl
ANTT_CACHE_DIR=$W/antt $B build --repository_cache=$proj/workspaces/lab/toolchain/bazel-repo-cache --repo_contents_cache= \
  --disk_cache= --incompatible_strict_action_env --local_resources=memory=HOST_RAM*.25 --local_resources=cpu=4 --jobs=4 \
  --profile=$W/profile.json.gz --symlink_prefix=$W/bazel- //crates/... //app:rattloom
rc=$?
echo "build exit $rc"
if [ $rc -eq 0 ]; then
  ls $W/bazel-bin/app/rattloom.verdict.axioms 2>/dev/null && echo "axioms: $(cat $W/bazel-bin/app/rattloom.verdict.axioms)" || echo "no rattloom.verdict.axioms (no axioms declared)"
  METRICS=${METRICS:-} $rl/tools/vectors/app.sh $W/run $W/bazel-bin/app/rattloom
  rc=$?
fi
$B shutdown >/dev/null 2>&1
exit $rc
