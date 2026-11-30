#!/usr/bin/env bash
set -euo pipefail
d=$(realpath -m "${DN_OUTPUT:?output directory}"); s=$(realpath "${DN_SOURCE:?composed source}"); mkdir -p "$d"
model="$1"; variant="$2"; m=''; [[ $model == pro ]] || m=-elite
cd "$s"
: "${JIELI_TOOLCHAIN:?}" "${AC79_SDK:?}"; export JIELI_TOOLCHAIN AC79_SDK
MODEL="$model" X0X_UI_SMALL_CANVAS=1 X0X_DEV_PADCAL=0 X0X_GEN_CACHE=0 python3 -c 'import os, tools.build as b; b.CFLAGS.extend(os.environ.get("DN_EXTRA","").split()); b.CFLAGS.extend("-DX0X_CORE_PLAN=3 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_WORK_SPLIT=1".split()); b.CFLAGS.append("-DDNBOX_S1_SPLIT_START="+os.environ.get("DN_START","1")); b.CFLAGS.append("-DS1C_SPLIT_SPAN="+os.environ.get("DN_TILE","112")+"u"); b.ORIGINAL_SYNTH_O2_UNITS.update(["s1c","s1u"]); b.ORIGINAL_SYNTH_OZ_UNITS.update(b.Path(u).stem for u in (*b.ORIGINAL_SYNTH_UNITS,*b.ORIGINAL_SYNTH_BACKENDS) if "miami" in b.Path(u).stem); b.ORIGINAL_SYNTH_OZ_UNITS.update(os.environ["DN_EXTRA_OZ"].split()); raise SystemExit(b.main())' --board smk37 --nightly-version 0.0.0 --git-sha e00f689dcab38f396dc23325e0f8eef515925489
cp "build/x0x-smk37$m.fwsc" "$d/$variant-$model.fwsc"
cp "build/smk37$m/x0x.elf" "$d/$variant-$model.elf"
