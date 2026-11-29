#!/usr/bin/env bash
# Diagnostic only. No flash/device writes or publication.
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
matrix=$(dirname "$d"); diag=$(realpath "$matrix/../..")
s=$(realpath "${DN_SOURCE:?existing isolated, composed e00f689d checkout}")
o=$(realpath -m "${DN_OUTPUT:?diagnostic directory}")
e=$(realpath "${EMULATOR:?pinned ba83317a executable}")
c=$(realpath "${CONTROLLER:?stock controller matching model}")
m=${1:?model (pro or elite)}
v=${2:-control}
[[ $m == pro || $m == elite ]]
echo "fdd1504d8801a69a95c24226357f4b202bbaa345565c80a1bbf861f69a287017  $e" | sha256sum -c -
[[ $(git -C "$s" rev-parse HEAD) == e00f689dcab38f396dc23325e0f8eef515925489 ]]
mkdir -p "$o"
export DN_SOURCE="$s" DN_OUTPUT="$o" DN_START=${DN_START:-1} DN_TILE=256
export DN_EXTRA='-DDNBOX_S1_COMMIT_TILE=1 -DDNBOX_S1_PREFILL_LOWER=1'
case "$v" in
  control) ;;
  lazy-a) git -C "$s" apply "$d/patches/lazy-slot-a.patch"; DN_EXTRA+=" -DDNBOX_S1_LAZY_SLOT_A=1";;
  rng-fm) git -C "$s" apply "$d/patches/lazy-slot-a.patch" "$d/patches/split-rng.patch"; DN_EXTRA+=" -DDNBOX_S1_LAZY_SLOT_A=1 -DDNBOX_S1_SPLIT_RNG=1";;
  rng-prefill) git -C "$s" apply "$d/patches/lazy-slot-a.patch" "$d/patches/split-rng.patch"; git -C "$s" apply "$d/patches/split-rng-prefill.patch"; DN_EXTRA+=" -DDNBOX_S1_LAZY_SLOT_A=1 -DDNBOX_S1_SPLIT_RNG=1 -DDNBOX_S1_RNG_PREFILL=1";;
  ima) git -C "$s" apply "$d/variant-909/ima-pool-table.patch";;
  *) exit 2;;
esac
bash "$matrix/committed-tiles/build-repro.sh" "$m" "$v" | tee "$o/build.log"
b=''; [[ $m == pro ]] || b='-elite'
data="$s/build/smk37$b/fdata.img"
echo "867381277802511def492ff43db13cc3b59510bc32bc409a49329bda531b7b44  $data" | sha256sum -c -
bash "$d/build-codex-project.sh" "$s" "$data" "$o/project.objects"
echo "175ed972310cbbcb1a5df40a4c65209994d44545f87b368ffed1c54ca56e026d  $o/project.objects" | sha256sum -c -
j=${JIELI_TOOLCHAIN:?}/pi32v2
"$j/bin/clang" -target pi32v2 -isystem "$j/include" -I "$s/firmware/src" -I "$s/firmware/src/dsp" -I "$s/experiments/original_synth" \
    -DX0X_ORIGINAL_SYNTH=1 -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -S "$d/layout.c" -o "$o/layout.s"
bash "$diag/seed.sh" "$s" "$m" "$o/$v-$m.fwsc" "$o/seed.bin"
bash "$d/stage-replay.sh" "$s" "$o/$v-$m.fwsc" "$c" "$o/seed.bin" "$o/project.objects" "$e" "$o/run"
python3 "$d/full-receipt.py" "$o/$v-$m.elf" "$o/layout.s" "$o/run" | tee "$o/receipt.json"
