#!/bin/bash
set -euo pipefail
d=$(realpath "${DNBOX_LAB:?restored lab}")
s="$d/source"
sdk=$(realpath "${AC79_SDK:?SDK location}")
variant="${1:?control or candidate}"
stage="${2:?discover blank or verified}"
P=docs/engineering-delivery/native-ble-prototype/integrated-good
case "$variant" in control|candidate) ;; *) exit 2 ;; esac
case "$stage" in discover|blank|verified) ;; *) exit 2 ;; esac
cd "$s"
flags="$d/$variant-$stage-flags.txt"
cp "$d/sine-flags.txt" "$flags"
if [ "$variant" = candidate ]; then printf '\n-DDNBOX_DIAG_MEASURED_JOB_MIX=1\n' >>"$flags"; fi
if [ "$stage" = discover ]; then printf '\n-DDNBOX_DIAG_DOMAIN_DISCOVERY=1\n' >>"$flags"; fi
export JIELI_TOOLCHAIN="$d/dropin" AC79_SDK="$sdk" X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_FITTAB_IN_APP=1 X0X_FITTAB_RODATA=1
export DNBOX_LOCAL_S1_906_PACK="$d/fixture/s1-906.pack" DNBOX_LOCAL_FIVE_BREAKS="$d/fixture"
export DNBOX_NATIVE_RADIO_OBJECT="$d/radio-object/deferred.o" DNBOX_NATIVE_RADIO_SHA256="$(sha256sum "$d/radio-object/deferred.o"|cut -d' ' -f1)"
export DNBOX_PERM_STAGE="$stage" X0X_GEN_CACHE="$d/cache" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$d/isa"
export DNBOX_PERM_BLANK="$d/source/build/lane-$variant-blank/smk37/x0x.elf"
python3 docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp/build-diagnostic.py pro --profile "lane-$variant-$stage" --flags "$flags" --settings "$P/recovered-restack/matched-settings.json"
