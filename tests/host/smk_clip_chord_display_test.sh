#!/bin/sh
# Run the real clip lifecycle + panel with mocked USB and captured draw calls.
# Reuse the existing knob harness extraction; render metrics come from generated production fonts.
set -eu
cd "$(dirname "$0")/../.."
SRC=${SRC:-firmware/src}
OUT=${OUT:-build/host/clip_chord}
export SRC OUT
sh tests/host/smk_clip_knob_test.sh --extract-only
python3 tools/gen_font.py "$OUT/felucca_font.h"
python3 - "$SRC" "$OUT" <<'PY'
import pathlib,sys
src,out=map(pathlib.Path,sys.argv[1:])
s=(src/'app/main_fm1.c').read_text()
a=s.index('/* ------- clip mode screen:')
b=s.index('static void ck_page_paint(',a)
(out/'chord_screen.inc').write_text(s[a:b])
g=(src/'gfx.c').read_text(); u=(src/'app/ui.c').read_text()
def fn(s,name):
 a=s.index(name); a=s.rfind('\n',0,a)+1; b=s.index('{',a); level=1; e=b+1
 while level:
  level += (s[e]=='{')-(s[e]=='}');e+=1
 return s[a:e]+'\n'
(out/'chord_font_types.inc').write_text(g[g.index('typedef struct {'):g.index('#include "felucca_font.h"')])
# In the production host build XDATA faces are resident and enabled.
font_live = ('#ifdef FONT_XDATA_LEN\nstatic uint8_t gfx_xdata_ok = 1;\n' +
             fn(g,'static inline const felucca_font_t *font_live(') +
             '#else\n#define font_live(f) (f)\n#endif\n')
(out/'chord_metrics.inc').write_text(font_live+fn(g,'static inline uint32_t font_offset(')+
 fn(g,'static inline uint32_t font_advance(')+fn(g,'static inline uint32_t font_bitmap_width(')+
 fn(g,'static uint32_t glyph(')+fn(g,'static int32_t text_w(')+
 fn(u,'*caps(const felucca_font_t *').replace('UI_DRAW ', '', 1)+fn(u,'static int32_t vc('))
PY
# CK_RATE_T / ck_arp_pick live in smk_clip_arp_share.c (size share); same link as smk-clip-keys.
# Match the existing BOARD_SMK37 host fixture with an explicit Pro identity.
${CC:-cc} '-DSMK_MODEL="SMK-37 Pro"' -std=gnu99 -O1 -Wall -Wextra -Wno-unused-function -Wno-unused-variable -Wno-unknown-attributes \
  -I"$SRC" -Ifirmware/hal -I"$OUT" -o "$OUT/smk_clip_chord_display_test" \
  tests/host/smk_clip_chord_display_test.c firmware/src/app/smk_clip_arp_share.c
"$OUT/smk_clip_chord_display_test"
