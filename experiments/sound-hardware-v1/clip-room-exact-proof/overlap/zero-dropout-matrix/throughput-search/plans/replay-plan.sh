#!/bin/bash
set -euo pipefail
src=$(realpath "${DN_SOURCE:?composed joined source}")
d=$(realpath -m "${DN_OUTPUT:?new experiment directory}")
proof=$(realpath "${DN_REPLAY:?directory containing replay-kits.sh and receipt.py}")
check=$(realpath "${DN_TRANSPORT:?check-transport.py file}")
: "${DN_WET_PROJECT:?verified wet fixture}" "${DN_INIT_PROJECT:?INIT fixture}" "${DN_NOR:?original Pro NOR seed}" "${DN_CONTROLLER:?model-matched controller}" "${JIELI_TOOLCHAIN:?}" "${AC79_SDK:?}"
export JIELI_TOOLCHAIN AC79_SDK
mkdir -p "$d"
cd "$src"
for id in "$@"; do
  plan=${id%%-*}; tile=${id##*-}
  flag=""; [[ $plan == dynamic ]] || flag="-DX0X_CORE_PLAN=$plan"
  MODEL=pro X0X_DEV_PADCAL=0 X0X_UI_SMALL_CANVAS=1 X0X_GEN_CACHE=0 DN_PLAN="$flag" DN_TILE="$tile" python3 -c 'import os; import tools.build as b; b.CFLAGS.extend(os.environ["DN_PLAN"].split()+"-DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_SPLIT_START=1".split()); b.CFLAGS.append("-DS1C_SPLIT_SPAN="+os.environ["DN_TILE"]+"u"); b.ORIGINAL_SYNTH_O2_UNITS.update(["s1c","s1u"]); raise SystemExit(b.main())' --board smk37 --nightly-version 0.0.0 --git-sha e00f689dcab38f396dc23325e0f8eef515925489 > "$d/$id-build.log" 2>&1 || continue
  cp build/x0x-smk37.fwsc "$d/$id.fwsc"; cp build/smk37/x0x.elf "$d/$id.elf"
  (
    for scene in wet dry; do
      fixture="$DN_WET_PROJECT"; [[ $scene != dry ]] || fixture="$DN_INIT_PROJECT"
      (
      MIDI='4400:923058;4403:923458;4406:923758;4409:923b58;4412:923e58;4415:924358' PROJECT="$fixture" SEED="$DN_NOR" bash "$proof/replay-kits.sh" "$src" "$d/$id.fwsc" "$DN_CONTROLLER" "$d/$id-$scene" "$d/$id.elf"
      python3 "$proof/receipt.py" "$d/$id.elf" "$d/$id-$scene" 1 > "$d/$id-$scene/receipt.json"
      python3 "$check" "$d/$id-$scene/run.log"
      ) > "$d/$id-$scene.log" 2>&1 &
    done
    wait
  ) &
done
wait
