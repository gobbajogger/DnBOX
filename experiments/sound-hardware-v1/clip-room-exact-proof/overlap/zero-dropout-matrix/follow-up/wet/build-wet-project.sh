#!/usr/bin/env bash
set -euo pipefail
SRC=$(realpath "${1:?repository root}")
OUT=$(realpath -m "${2:?new output project}")
case "${S1_WET_CASE:-modulated}" in
  modulated) factory=607; name="After the storm";;
  static) factory=281; name="JEC Atmosquare Lead 2";;
  *) exit 2;;
esac
cd "$SRC"
# Only generates fixtures; does not change source or compile a firmware image.
sh host/build_host.sh --generate-only
work=$(mktemp -d)
f=$(mktemp experiments/sound-hardware-v1/selected-native/.wet-fixture-XXXXXX.c)
trap 'rm -rf -- "$work"; rm -f -- "$f"' EXIT
python3 tools/pack_synthone_factory.py "$work/s1.pack"
export X0X_SUPERJ6_FACTORY=0
. tests/host/original_build.sh
# original_build.sh defaults to the dry host backend. Replace precisely the S1
# units with the same compact ones used by the Elite/Pro firmware.
ORIGINAL_SOURCES=$(printf '%s' "$ORIGINAL_SOURCES" | sed 's@firmware/src/app/s1_dry_part.c@firmware/src/app/s1c_part.c@; s@firmware/src/dsp/s1_dry_voice.c@firmware/src/dsp/s1c/s1c.c firmware/src/dsp/s1c/s1u.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1pack/s1pack.c@')
python3 - "$f" "$factory" "$name" <<'PY'
import sys
from pathlib import Path
p=Path("experiments/sound-hardware-v1/selected-native/project.c")
s=p.read_text()
s=s.replace("#include <assert.h>","#include <assert.h>\n#include \"app/s1c_part.h\"")
s=s.replace("assert(argc == 5);","assert(argc == 6);")
s=s.replace("const int notes = kit < 0 || kit == 2;","""const int notes = 0;
    FILE *pack=fopen(argv[5],"rb");
    assert(pack);
    static unsigned char s1pack[65536];
    const size_t n=fread(s1pack,1,sizeof s1pack,pack);
    assert(feof(pack) && fclose(pack)==0);
    assert(s1_part_set_pack(s1pack,(uint32_t)n)==694);
    assert(!strcmp(s1_part_program_name(606),"After the storm"));""")
s=s.replace("engine_bass_select_preset(voice, kind[voice], 0, &proj.sound)","engine_bass_select_preset(voice, kind[voice], kind[voice]==2 ? 607 : 0, &proj.sound)")
s=s.replace("assert(project_save() == 0);","""assert(project_save() == 0);
    assert(project_load() == 0);
    assert(original_sound_s1_program(proj.sound.v[T_303][1])==607);""")
s=s.replace("606",str(int(sys.argv[2])-1)).replace("607",sys.argv[2]).replace("After the storm",sys.argv[3])
Path(sys.argv[1]).write_text(s)
PY
cc -std=c11 -O1 -DX0X_HOST -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -D_POSIX_C_SOURCE=200809L -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen $ORIGINAL_FLAGS "$f" $ORIGINAL_SOURCES -lm -o "$work/wet"
"$work/wet" 0 2 2 "$OUT" "$work/s1.pack"
sha256sum "$OUT"
