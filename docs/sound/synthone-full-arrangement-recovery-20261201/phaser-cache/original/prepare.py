#!/usr/bin/env python3
"""Source-only preparation. It never launches a compiler or emulator."""
from pathlib import Path
import difflib
import hashlib
import json
import subprocess

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'phase-floor-native-source'
REV = '271f496044bbb7162da0dc0b20111c51a4375a7c'
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=BASE, text=True).strip() == REV
assert not subprocess.check_output(['git', 'diff', 'HEAD', '--', 'firmware'], cwd=BASE)
names = ('s1c.c', 's1u.c', 's1u.h')
rel = Path('firmware/src/dsp/s1c')
source = {name: (BASE / rel / name).read_text() for name in names}
assert hashlib.sha256(source['s1c.c'].encode()).hexdigest() == '36eeca125f42aab3405372ee1fd3607c0524bda64da9f2e92dd202a6a01068c1'
assert hashlib.sha256(source['s1u.c'].encode()).hexdigest() == '8f04a00338f2fe78e2d50f64d9aed16d0e301abf8628a33a2af259738158da2f'
result = dict(source)

def replace(name, old, new):
    assert result[name].count(old) == 1, (name, old[:80])
    result[name] = result[name].replace(old, new)

replace('s1u.h',
    'void s1u_phaser_run(s1u_phaser *p, float *l, float *r, float mix, float rate, float width_hz, float feedback, float sr);',
    '''void s1u_phaser_run(s1u_phaser *p, float *l, float *r, float mix, float rate, float width_hz, float feedback, float sr);
#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
/* Private per-render cache: initialize coefficients[0] negative, and reuse
 * only while width and sample rate remain identical. NULL keeps fallback. */
void s1u_phaser_run_cached(s1u_phaser *p, float *l, float *r, float mix, float rate,
                          float width_hz, float feedback, float sr, float coefficients[2]);
#endif''')
signature = 'void s1u_phaser_run(s1u_phaser *p, float *l, float *r, float pm, float rate, float width, float fbk, float sr)'
replace('s1u.c', signature,
    '''#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
FM1_RENDER_CODE(s1u_phaser_run_cached)
void s1u_phaser_run_cached(s1u_phaser *p, float *l, float *r, float pm, float rate,
                          float width, float fbk, float sr, float coefficients[2])
#else
''' + signature + '\n#endif')
replace('s1u.c', '    float g = expf(-3.14159f * width / sr), f4 = g * g, f5 = -2.0f * g;',
    '''    float f4, f5;
#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
    if (coefficients && coefficients[0] >= 0.0f) {
        f4 = coefficients[0]; f5 = coefficients[1];
    } else
#endif
    {
        float g = expf(-3.14159f * width / sr);
        f4 = g * g; f5 = -2.0f * g;
#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
        if (coefficients) { coefficients[0] = f4; coefficients[1] = f5; }
#endif
    }''')
replace('s1u.c', '\n/* ---- bit-crush ---- */',
    '''
#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
FM1_RENDER_CODE(s1u_phaser_run)
''' + signature + '''
{
    s1u_phaser_run_cached(p, l, r, pm, rate, width, fbk, sr, 0);
}
#endif

/* ---- bit-crush ---- */''')
replace('s1c.c', 'FM1_RENDER_CODE(s1c_render) void s1c_render(s1c *s, float *outl, float *outr, unsigned n)',
    '''#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
static inline __attribute__((always_inline)) int phaser_output_disjoint(const s1c *s, const float *out, unsigned n)
{
    /* Called only for 1..256 valid output frames. Unsigned distances avoid
     * overflowing endpoint additions or comparing unrelated pointers. */
    const uintptr_t at = (uintptr_t)out, state = (uintptr_t)s;
    return at - state >= sizeof *s && state - at >= n * sizeof *out;
}
#endif

FM1_RENDER_CODE(s1c_render) void s1c_render(s1c *s, float *outl, float *outr, unsigned n)''')
replace('s1c.c', '    const float crush_log = wet_coeffs_fixed && n ? log2f(P(BCSR)) : 0.0f;',
    '''    const float crush_log = wet_coeffs_fixed && n ? log2f(P(BCSR)) : 0.0f;
    /* Width is smoothed. Reuse only an exact current fixed point, and keep
     * output writes from changing that control through engine-state aliasing.
     * The first actual active sample initializes the two local coefficients. */
    float phaser_coefficients[2] = {-1.0f, 0.0f};
    float *phaser_cache = wet_coeffs_fixed && n - 1u < 256u && P(PHMIX) != 0.0f &&
        phaser_output_disjoint(s, outl, n) && phaser_output_disjoint(s, outr, n)
        ? phaser_coefficients : 0;''')
replace('s1c.c', '            s1u_phaser_run(&s->ph, &L, &R, P(PHMIX), P(PHRATE), P(PHW), P(PHFB), s->sr);',
    '''#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
            s1u_phaser_run_cached(&s->ph, &L, &R, P(PHMIX), P(PHRATE), P(PHW), P(PHFB), s->sr, phaser_cache);
#else
            s1u_phaser_run(&s->ph, &L, &R, P(PHMIX), P(PHRATE), P(PHW), P(PHFB), s->sr);
#endif''')

patch = ''
identities = {'status': 'SOURCE_ONLY_UNCOMPILED', 'reference_commit': REV, 'files': {}}
for name in names:
    for variant, text in (('base', source[name]), ('candidate', result[name])):
        path = HERE / variant / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    path = str(rel / name)
    patch += f'diff --git a/{path} b/{path}\n'
    patch += ''.join(difflib.unified_diff(source[name].splitlines(True), result[name].splitlines(True), fromfile=f'a/{path}', tofile=f'b/{path}'))
    identities['files'][name] = {
        'reference': hashlib.sha256(source[name].encode()).hexdigest(),
        'candidate': hashlib.sha256(result[name].encode()).hexdigest(),
    }
for variant in ('base', 'candidate'):
    # A private adjacent header makes quoted s1u.h resolve to the actual variant.
    (HERE / variant / 's1c.h').write_bytes((BASE / rel / 's1c.h').read_bytes())
(HERE / 'candidate.patch').write_text(patch)
identities['patch_sha256'] = hashlib.sha256(patch.encode()).hexdigest()
identities['unchanged_s1c_h_sha256'] = hashlib.sha256((BASE / rel / 's1c.h').read_bytes()).hexdigest()
(HERE / 'identities.json').write_text(json.dumps(identities, indent=2) + '\n')
print(json.dumps(identities, indent=2))
