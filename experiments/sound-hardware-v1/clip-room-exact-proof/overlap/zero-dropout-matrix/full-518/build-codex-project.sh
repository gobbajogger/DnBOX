#!/usr/bin/env bash
set -euo pipefail
S=$(realpath "$1"); d=$(cd "$(dirname "$0")" && pwd); fdata=$(realpath "$2"); out=$(realpath -m "$3")
cd "$S"; export X0X_SUPERJ6_FACTORY=0
. tests/host/original_build.sh
ORIGINAL_SOURCES=$(printf '%s' "$ORIGINAL_SOURCES" | sed 's@firmware/src/app/s1_dry_part.c@firmware/src/app/s1c_part.c@; s@firmware/src/dsp/s1_dry_voice.c@firmware/src/dsp/s1c/s1c.c firmware/src/dsp/s1c/s1u.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1pack/s1pack.c@')
f=$(mktemp "$S/experiments/sound-hardware-v1/selected-native/.codex-XXXXXX.c"); bin=$(mktemp)
trap 'rm -f "$f" "$bin"' EXIT
python3 - "$d/codex-template.c" "$f" <<'PY'
from pathlib import Path
import sys
a,b=map(Path,sys.argv[1:])
s=a.read_text().replace('#include <assert.h>','#include <assert.h>\n#include "app/original_runtime.h"\n#include "chicago_fx2_compact.h"')
s=s.replace('assert(argc == 5);','assert(argc == 7);')
s=s.replace('    boot();','''    const int six_held = atoi(argv[6]);
    FILE *pack_file=fopen(argv[5],"rb"); assert(pack_file);
    static uint8_t pack[61440];
    assert(fread(pack,1,sizeof pack,pack_file)==sizeof pack);
    assert(fgetc(pack_file)==EOF && fclose(pack_file)==0);
    boot();
    assert(s1_part_set_pack(pack,sizeof pack)==694);
    uint8_t wet_cell[ORIGINAL_SOUND_BYTES];
    static original_runtime_part wet_reference;
    static original_chicago_fx2_compact arena;
    assert(original_chicago_fx2_compact_init(&arena));
    original_chicago_fx2_cold_owner arena_owner=original_chicago_fx2_compact_owner(&arena);
    assert(original_sound_init(wet_cell,ORIGINAL_SOUND_SYNTHONE,518));
    assert(original_runtime_init(&wet_reference,wet_cell,120,NULL,&arena_owner)==ORIGINAL_RUNTIME_OK);
    const float *parameters=wet_reference.dsp.synthone.e.t;
    engine_arp_cfg authored_arp; engine_arp_cfg_default(&authored_arp);
    for(unsigned parameter=60;parameter<=114;++parameter)
        (void)engine_arp_from_s1(&authored_arp,parameter,parameters[parameter]);
    authored_arp.on=!six_held;''')
s=s.replace('kind[voice], 0, &proj.sound','kind[voice], kind[voice]==ORIGINAL_SOUND_SYNTHONE ? 518 : 0, &proj.sound')
a='        assert(engine_bass_bank(voice) == (int)kind[voice]);'
assert s.count(a)==1
s=s.replace(a,a+'''
        if(kind[voice]==ORIGINAL_SOUND_SYNTHONE){
            assert(engine_bass_preset_index(voice)==518);
            assert(engine_arp_preset(voice,&authored_arp)==S1_EDIT_QUEUED);
            engine_render(buffer,256);
            engine_arp_settings arp;
            assert(engine_arp_settings_read(voice,&arp)&&arp.on==!six_held);
        }''')
s=s.replace('notes ? G_NOTE : G_REST','notes && !(six_held && kind[voice]==ORIGINAL_SOUND_SYNTHONE) ? G_NOTE : G_REST')
b.write_text(s)
PY
cc -std=c11 -O1 -DX0X_HOST -DX0X_SYNTHONE_PATCH=1 -DX0X_S1C=1 -D_POSIX_C_SOURCE=200809L -I. -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen $ORIGINAL_FLAGS "$f" $ORIGINAL_SOURCES -lm -o "$bin"
"$bin" 2 0 2 "$out" "$fdata" 1
sha256sum "$out"
