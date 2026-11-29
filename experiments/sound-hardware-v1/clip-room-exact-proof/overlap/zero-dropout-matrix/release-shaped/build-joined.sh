#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
src=$(realpath "${1:?clean e00f689d checkout required}")
board=${2:?model should be elite or pro}
case $board in elite|pro) ;; *) exit 2;; esac
: "${JIELI_TOOLCHAIN:?JieLi root required}" "${AC79_SDK:?Stock SDK root required}"
cd "$src"
test "$(git rev-parse HEAD)" = e00f689dcab38f396dc23325e0f8eef515925489
test -z "$(git status --porcelain --untracked-files=no)"
cat "$here"/combined-*.patch | git apply --check
cat "$here"/combined-*.patch | git apply
MODEL="$board" X0X_UI_SMALL_CANVAS=1 X0X_DEV_PADCAL=0 X0X_GEN_CACHE=0 python3 -c 'import tools.build as b; b.CFLAGS.extend("-DX0X_CORE_PLAN=3 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_SPLIT_START=1 -DS1C_SPLIT_SPAN=112u".split()); b.ORIGINAL_SYNTH_O2_UNITS.update(["s1c","s1u"]); raise SystemExit(b.main())' --board smk37 --nightly-version 0.0.0 --git-sha e00f689dcab38f396dc23325e0f8eef515925489
