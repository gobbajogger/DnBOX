#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=/tmp/dnperf/packed-room-frame-noise
opts=(
  -DX0X_HOST=1
  -DX0X_S1C=1
  -DDNBOX_S1_SKIP_FIXED=1
  -DDNBOX_S1_SILENT_ADVANCE=1
  -DDNBOX_DIAG_STEADY_VOICE=1
  -DDNBOX_DIAG_LOWCUT_KERNEL=1
  -DDNBOX_DIAG_PREPARED_MAC=1
  -DDNBOX_DIAG_PREPARED_LEAVES=1
  -DDNBOX_DIAG_FMAC=1
  -DDNBOX_DIAG_S1_INLINE_DISPATCH=1
  -DDNBOX_DIAG_S1_INLINE_OSC_PAIR=1
  -DDNBOX_DIAG_S1_STEADY_EDGE=1
  -DDNBOX_S1_WORK_SPLIT=1
  -DDNBOX_S1_PREFILL_LOWER=1
  -DDNBOX_S1_COMMIT_TILE=1
  -DDNBOX_DIAG_S1_ROOM_SPAN=1
  -DDNBOX_DIAG_S1_KIND0_TAG=1
  -DDNBOX_DIAG_S1_SAMPLE_GROUP=1
  -DDNBOX_DIAG_S1_ROOM_DIRECT_STATE=1
  -DDNBOX_ROOM_LFO_TILE=8u
  -DDNBOX_DIAG_S1_XL_CALL_ONCE=1
  -DDNBOX_DIAG_S1_ROOM_LFO_TILE=1
  -DDNBOX_DIAG_S1_FIXED_WET_COEFFS=1
  -DDNBOX_DIAG_S1_ROOM_INLINE_HP=1
  -DDNBOX_DIAG_S1_EDGEFREE=1
  -DDNBOX_DIAG_S1_BLEP_KIND0=1
  -DDNBOX_DIAG_S1_INTEDGE=1
  -DDNBOX_DIAG_S1_DROP_FP_EDGEFREE=1
  -DDNBOX_DIAG_S1_PHASER_UNROLL4=1
  -DDNBOX_DIAG_S1_PHASER_GUARD_TILE=1
  -DDNBOX_DIAG_S1_FRAME_NOISE_LFO=1
  -DDNBOX_DIAG_S1_DIRECT_KIND0=1
  -DDNBOX_DIAG_S1_GENERIC_ENV_COLD=1
  -DDNBOX_DIAG_S1_KIND0_Q32_RANGE=1
  -DDNBOX_DIAG_S1_ATTACK_DRIVE=1
  -DDNBOX_DIAG_S1_ATTACK_LOCAL_BOUND=1
  -DDNBOX_DIAG_S1_SQUARE_SUB_SIGN=1
)
d="$(mktemp -d "$PWD/.bank.XXXXXX")"
trap 'rm -rf "$d"' EXIT
mkdir -p "$d/inc/dsp/s1c"
patch -s "$root/firmware/src/dsp/s1c/s1c.c" -o "$d/inc/dsp/s1c/s1c.c" < plain02.patch
python3 - "$d/check.c" <<'PY'
import sys
from pathlib import Path
text=Path('/tmp/dnperf/osc-endpoint-loop-owner/check.c').read_text()
assert text.count('    return fclose(out)!=0;') == 1
text=text.replace('        double power=0;', '''#if DNBOX_DIAG_S1_PLAIN02
        const unsigned terms_before = s1c_plain02_terms;
#endif
        double power=0;''')
text=text.replace('        assert(power >= 0.0);', '''#if DNBOX_DIAG_S1_PLAIN02
        if (owner.program == 866 || owner.program == 899 || owner.program == 656)
            fprintf(stderr, "catalog #%u plain02: %u voice terms\\n",
                    owner.program+1, s1c_plain02_terms-terms_before);
        if (owner.program == 866) assert(s1c_plain02_terms>terms_before);
        if (owner.program == 899 || owner.program == 656)
            assert(s1c_plain02_terms==terms_before);
#endif
        assert(power >= 0.0);''')
text=text.replace('    return fclose(out)!=0;', '''#if DNBOX_DIAG_S1_PLAIN02
    fprintf(stderr, "plain02 engagement: %u frames, %u terms\\n", s1c_plain02_frames, s1c_plain02_terms);
    assert(s1c_plain02_terms && s1c_plain02_frames);
#endif
    return fclose(out)!=0;''')
Path(sys.argv[1]).write_text(text)
PY
for e in 0 1; do
    for v in 0 1; do
        inc=()
        if ((v)); then inc=(-I"$d/inc"); fi
        cc -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
          -Wno-attributes \
          -DDNBOX_DIAG_S1_PLAIN02="$v" -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$e" \
          "${opts[@]}" "${inc[@]}" -I"$root/firmware/src" -I"$root/firmware/src/dsp/s1c" \
          -include "$root/firmware/src/dsp/s1c/s1c_config.h" "$d/check.c" \
          "$root/firmware/src/app/s1c_part.c" "$root/firmware/src/dsp/s1pack/s1pack.c" \
          "$root/firmware/src/dsp/s1c/s1c_front.c" "$root/firmware/src/dsp/s1c/s1u.c" \
          -Wl,--gc-sections -lm -o "$d/bin"
        "$d/bin" /tmp/dnperf/s1-906.pack /dev/stdout | sha256sum >"$d/$e-$v.sha"
    done
    cmp "$d/$e-0.sha" "$d/$e-1.sha"
    printf 'directed=%s ' "$e"; cat "$d/$e-1.sha"
done
