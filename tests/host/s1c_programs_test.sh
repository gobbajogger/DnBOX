#!/bin/sh
# Row 4 / #6: test every compact Synth One program using the authenticated repo banks.
set -eu
cd "$(dirname "$0")/../.."
out=${1:-build/host/s1c-programs}
mkdir -p "$out"
case "${S1_NO_FACTORY:-0}" in
  1) S1_PACK=; factory=-DX0X_S1_LEGACY_FDATA=0 ;;
  0) factory= ;;
  *) exit 2 ;;
esac
if [ -z "$factory" ] && [ -z "${S1_PACK:-}" ]; then
    S1_PACK="$out/s1.pack"
    python3 tools/pack_synthone_factory.py "$S1_PACK"
fi
if [ -z "$factory" ]; then test -s "$S1_PACK"; fi
export X0X_S1C=1
. tests/host/original_build.sh
backends=$(X0X_S1C=1 python3 -c 'import tools.build as b; print(" ".join(b.ORIGINAL_SYNTH_UNITS + b.ORIGINAL_SYNTH_BACKENDS))')
${CC:-cc} -std=c11 -O2 -ffunction-sections -fdata-sections -DX0X_HOST -DX0X_S1C=1 $factory -DX0X_SYNTHONE_PATCH=${X0X_SYNTHONE_PATCH:-1} $ORIGINAL_FLAGS \
    ${SAN_FLAGS:-} -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen \
    tests/host/s1c_programs_test.c $backends -Wl,--gc-sections -lm -o "$out/test"
"$out/test" "$S1_PACK"
