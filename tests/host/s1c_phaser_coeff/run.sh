#!/usr/bin/env bash
# Run with the 694-program factory pack and additional 213-program pack.
set -euo pipefail
factory=$(realpath "${1:?factory s1.pack}")
extra=$(realpath "${2:?extra-213.pack}")
tests=$(cd "$(dirname "$0")" && pwd)
candidate=$(git -C "$tests" rev-parse --show-toplevel)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "$candidate" archive HEAD firmware | tar -x -C "$work"
python3 "$tests/restore-parent.py" "$work"
parent=$work/firmware/src
unit=dsp/s1c
cat > "$work/candidate.c" <<SRC
#include "$candidate/firmware/src/$unit/s1c.c"
#if S1C_VOICE_WORKER
unsigned test_ready(void){return voice_job.ready;}
unsigned test_consumed(void){return phaser_job.consumed;}
void test_ring(void *dst){
    memcpy(dst,phaser_job.factors,sizeof phaser_job.factors);
    memcpy((char *)dst+sizeof phaser_job.factors,phaser_job.mask,sizeof phaser_job.mask);
}
#endif
SRC
cd "$work"
for mode in serial worker; do
    opt=(-O2 -std=c11 -DX0X_HOST -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=0 -DS1C_PHASE_SEPARATE=1
         -ffp-contract=off -fno-fast-math -ffunction-sections -fdata-sections)
    if [[ $mode == worker ]]; then opt+=(-DS1_VOICE_WORKER_TEST=1); fi
    cc "${opt[@]}" -I"$parent" -c "$parent/$unit/s1c.c" -o parent-engine.o
    cc "${opt[@]}" -I"$parent" -c "$parent/$unit/s1u.c" -o parent-units.o
    cc "${opt[@]}" -I"$candidate/firmware/src" -c candidate.c -o engine.o
    cc "${opt[@]}" -I"$candidate/firmware/src" -c "$candidate/firmware/src/$unit/s1u.c" -o units.o
    nm -g --defined-only engine.o units.o | awk 'NF==3 {print $3,"candidate_"$3}' > rename
    objcopy --redefine-syms rename engine.o
    objcopy --redefine-syms rename units.o
    sources=(parent-engine.o parent-units.o engine.o units.o "$parent"/dsp/synthone/sequencer/S1Sequencer.c
             "$parent/app/s1c_part.c" "$parent/$unit/s1c_front.c" "$parent/dsp/s1pack/s1pack.c")
    build_test() {
        cc "${opt[@]}" -I"$parent" -I"$parent/$unit" "$tests/$1.c" "${sources[@]}" -Wl,--gc-sections -lm -o "$1"
    }
    build_test catalog
    ./catalog "$factory"
    ./catalog "$extra"
    if [[ $mode == serial ]]; then
        build_test direct
        ./direct
    else
        PARENT_SERIAL=1 ./catalog "$factory"
        PARENT_SERIAL=1 ./catalog "$extra"
        # Only the fault binary gets hooks inside the real producer branches.
        python3 "$tests/fault-instrument.py" candidate.c "$candidate/firmware/src/$unit/s1c.c" fault-engine.c
        cc "${opt[@]}" -I"$candidate/firmware/src" -iquote "$candidate/firmware/src/$unit" -c fault-engine.c -o fault-engine.o
        objcopy --redefine-syms rename fault-engine.o
        sources[2]=fault-engine.o
        build_test fault
        for boundary in $(seq 0 8 248) 255 mid-bank blocked; do ./fault "$boundary" "$factory"; done
    fi
done
