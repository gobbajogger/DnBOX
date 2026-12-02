#!/bin/bash
set -eu
root=$(cd "$(dirname "$0")" && pwd)
cd "$root/src"
mkdir -p "$root/inputs"
f=docs/engineering-delivery/synth-one-realtime-handoff/fixture
sed -e 's/synthone ? preset : 0/synthone ? (voice ? atoi(getenv("PRESET_B")) : preset) : 0/' -e 's/engine_bass_preset_index(voice) == preset/engine_bass_preset_index(voice) == (voice ? atoi(getenv("PRESET_B")) : preset)/' "$f/project.c" >"$root/project-heavy.c"
sed '/assert(!seq.playing);/i\    assert(engine_bass_select_preset(1, ORIGINAL_SOUND_SYNTHONE, selector, \&proj.sound) == 0);\n    for (unsigned i = 0; i < 1000 \&\& engine_bass_preset_pending(1); ++i) engine_render(buffer, 256);\n    assert(!engine_bass_preset_pending(1));' docs/sound/synthone-idle-20261130/native/project.c >"$root/project-dual.c"
sh host/build_host.sh --generate-only
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
. tests/host/original_build.sh
flags="-std=c11 -O1 -DX0X_HOST -DX0X_SYNTHONE_PATCH=1 -DX0X_S1C=1 -DDNBOX_DIAG_S1_906_SPLIT=1 -DDNBOX_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_S1_906_BREAK2_SIZE=0xD000u -D_POSIX_C_SOURCE=200809L -I. -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen"
cc $flags $ORIGINAL_FLAGS "$root/project-heavy.c" $ORIGINAL_SOURCES -lm -o "$root/inputs/project-heavy" & p=$!
cc $flags $ORIGINAL_FLAGS "$root/project-dual.c" $ORIGINAL_SOURCES -lm -o "$root/inputs/project-dual" & q=$!
wait "$p"
wait "$q"
cd "$root"
PRESET_B=518 inputs/project-heavy 2 2 2 inputs/p607-518-six.objects s1-906.pack 1 607 85
PRESET_B=607 inputs/project-heavy 2 2 2 inputs/p518-607-six.objects s1-906.pack 1 518 85
PRESET_B=460 inputs/project-heavy 2 2 2 inputs/p867-460-six.objects s1-906.pack 1 867 85
cp inputs/p607-518-six.objects inputs/p607-518.objects
cp inputs/p867-460-six.objects inputs/p867-460.objects
cp inputs/p518-607-six.objects inputs/p518-607.objects
inputs/project-dual 1 s1-906.pack inputs/idle-dual.objects
