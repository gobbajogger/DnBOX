"""Generate isolated stock-relative host proof C; do not touch canonical source."""
from pathlib import Path
import re
import os
source = (Path(os.environ["DNBOX_DSP_SRC"]) / "fxbus.c").read_text()
s = source
old = ('static void fx_delay(fxbus_t *f, const float *in, float *out, float *out_r, int n)\n'
       '{')
assert s.count(old) == 1
s = s.replace(old, 'static int fx_delay_impl(fxbus_t *f, const float *in, float *out, float *out_r, int n, int prepare)\n{')
a = s.index('static int fx_delay_impl(')
b = s.index('/* Soft-knee glue', a)
part = s[a:b]
assert part.count('            return;') == 1
part = part.replace('            return;', '            return 0; /* caller must not add anything, including +0 */')
old = '        out[i] += y * lvl;\n        if (out_r)\n            out_r[i] += y2 * lvl;'
assert part.count(old) == 1
part = part.replace(old, '''        if (prepare) {
            /* Direct assignment preserves the rounded return, including -0. */
            out[i] = y * lvl;
            if (out_r) out_r[i] = y2 * lvl;
        } else {
            out[i] += y * lvl;
            if (out_r) out_r[i] += y2 * lvl;
        }''')
assert part.count('    f->dl_signal = (uint8_t)signal;\n}') == 1
part = part.replace('    f->dl_signal = (uint8_t)signal;\n}',
                    '    f->dl_signal = (uint8_t)signal;\n    return 1;\n}')
part += '''static void fx_delay(fxbus_t *f, const float *in, float *out, float *out_r, int n)
{
    (void)fx_delay_impl(f, in, out, out_r, n, 0);
}

'''
s = s[:a] + part + s[b:]
a = s.index('FM1_DELAY_CODE(fxbus_process_st) void fxbus_process_st(')
b = s.index('    if (f->dist_mode >= 1)', a)
tail = s[b:]
assert tail.endswith('}\n')
tail = '''static void fxbus_finish_st(fxbus_t *f, float *out_l, float *out_r, int n)
{
''' + tail
s = s[:a] + tail + '\n' + s[a:b] + '''    fxbus_finish_st(f, out_l, out_r, n);
}

/* Host proof only. Re-order recurrence, never the floating-point mix. */
int prepared_fxbus_delay_wet(fxbus_t *f, const float *dly, float *wet_l, float *wet_r, int n)
{
    return fx_delay_impl(f, dly, wet_l, wet_r, n, 1);
}

void prepared_fxbus_finish_st(fxbus_t *f, const float *dry_l, const float *dry_r,
                              const float *rev, const float *wet_l, const float *wet_r,
                              int contributed, float *out_l, float *out_r, int n)
{
    __builtin_memcpy(out_l, dry_l, (unsigned)n * sizeof(float));
    __builtin_memcpy(out_r, dry_r, (unsigned)n * sizeof(float));
    FM1_RENDER_ENTRY(fx_reverb)(f, rev, out_l, out_r, n);
    if (contributed) {
        for (int i = 0; i < n; ++i) {
            out_l[i] += wet_l[i];
            out_r[i] += wet_r[i];
        }
    }
    fxbus_finish_st(f, out_l, out_r, n);
}
'''
# Prefix stock public names so the harness links an entirely independent stock TU.
for name in {'x0x_fx_beats', 'fxbus_nparams', 'fxbus_param', 'fxbus_param_si',
             'fxbus_get', 'fxbus_set', 'fxbus_set_bpm', 'fxbus_init', 'fxbus_process',
             'fxbus_process_st'}:
    s = re.sub(r'\b' + name + r'\b', 'candidate_' + name, s)
Path('fxbus-candidate.c').write_text(s)
