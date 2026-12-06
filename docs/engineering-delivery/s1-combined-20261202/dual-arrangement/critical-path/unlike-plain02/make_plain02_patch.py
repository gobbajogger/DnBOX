#!/usr/bin/env python3
"""Generate a unified diff from the exact pinned s1c.c without changing it."""
import argparse
import difflib
import hashlib
from pathlib import Path

P = 'firmware/src/dsp/s1c/s1c.c'
EXPECTED = 'df769fb8fcfa29dffc1331cdf3e6d553966a3ad6c507fc54d0c61b4fbbfb236a'


def one(src, a, b):
    if src.count(a) != 1:
        raise ValueError(f'expected one source anchor: {a!r}')
    return src.replace(a, b)


def variant(src):
    anchor = 'static float morph(uint32_t *ph, float hz, float pos, int bl, float sr)\n'
    src = one(src, anchor, '''/* Opt-in unlike-pair diagnostic: one extra oscillator leaf only. */
#if DNBOX_DIAG_S1_PLAIN02
#if !S1_GENERIC_MORPH_CACHE || !DNBOX_DIAG_S1_SAMPLE_GROUP || !DNBOX_DIAG_S1_FRAME_NOISE_LFO || !DNBOX_DIAG_S1_KIND0_TAG
#error "Plain 0+2 requires packed grouped frame-noise profile"
#endif
#ifdef X0X_HOST
unsigned s1c_plain02_frames, s1c_plain02_terms;
#endif
static __attribute__((noinline)) S1_GENERIC_CODE(osc_pair_plain02)
float osc_pair_plain02(const s1c *s, s1c_voice *v)
{
    uint32_t p0 = v->ph[0], p1 = v->ph[1];
    float t0 = (float)p0 * (1.0f / Q32), t1 = (float)p1 * (1.0f / Q32);
    /* Original unsigned-to-float conversion rounds before the predicate.
     * Round-to-nearest-even starts matching .5 and .125 at these midpoints. */
    const int low0 = p0 < UINT32_C(0x7fffffc0), low1 = p1 < UINT32_C(0x1ffffff0);
    const float q0 = 4.0f * t0;
    float y0 = low0 ? q0 - 1.0f : 3.0f - q0;
    float y1 = low1 ? -1.0f : 1.0f;
    const float z0 = low0 ? -1.0f : 1.0f, z1 = 2.0f * t1 - 1.0f;
    y0 += s->prepared_voice.osc_frac[0] * (z0 - y0);
    y1 += s->prepared_voice.osc_frac[1] * (z1 - y1);
    const float o0 = y0 * v->vamp * P(VOL1), o1 = y1 * v->vamp * P(VOL2);
    v->ph[0] = p0 + v->osc_step[0];
    v->ph[1] = p1 + v->osc_step[1];
    return fm_mac_add((1.0f - v->kbal) * o0, v->kbal, o1);
}
#define S1_PLAIN02_PARAM , int plain02
#define S1_PLAIN02_PASS(v) , (v)
#else
#define S1_PLAIN02_PARAM
#define S1_PLAIN02_PASS(v)
#endif

'''+anchor)
    src = one(src, 'int prepared, int steady_edge S1_FRAME_NOISE_PARAM)',
              'int prepared, int steady_edge S1_FRAME_NOISE_PARAM S1_PLAIN02_PARAM)')
    src = one(src, '''#if S1_GENERIC_MORPH_CACHE
        y = osc_pair(s, v, bl);''', '''#if S1_GENERIC_MORPH_CACHE
#if DNBOX_DIAG_S1_PLAIN02
    if (plain02) {
#ifdef X0X_HOST
        ++s1c_plain02_terms;
#endif
        /* Both leaves share the generic SRAM island; this relative call
         * is subject to the usual linker transfer-island audit. */
        y = osc_pair_plain02(s, v);
    } else
#endif
        y = osc_pair(s, v, bl);''')
    src = one(src, 'S1_FRAME_NOISE_PASS((prepared) || P(NOISEV) == 0.0f ? 1.0f : VLFO10(LNOISE)))',
              'S1_FRAME_NOISE_PASS((prepared) || P(NOISEV) == 0.0f ? 1.0f : VLFO10(LNOISE)) S1_PLAIN02_PASS(0))')
    src = one(src, '1, 1 S1_FRAME_NOISE_PASS(1.0f));',
              '1, 1 S1_FRAME_NOISE_PASS(1.0f) S1_PLAIN02_PASS(0));')
    src = one(src, '''    for (; v < end; ++v) {
        if (grouped''', '''#if DNBOX_DIAG_S1_PLAIN02
    /* The frame owner has already applied moving smoothers. Cache tags:
     * raw kind 0 stays 0 when BLE is off; plain kind 2 is (2 << 1).
     * Ordered comparisons reject NaNs, infinities and both signs of zero. */
    const float f0 = s->prepared_voice.osc_frac[0], f1 = s->prepared_voice.osc_frac[1];
    const int plain02 = grouped && !(s->prepared_voice.mode_flags & 2u) &&
        s->prepared_voice.osc_kind[0] == 0 && s->prepared_voice.osc_kind[1] == 4 &&
        f0 > 0.0f && f0 <= 1.0f && f1 > 0.0f && f1 <= 1.0f;
#ifdef X0X_HOST
    s1c_plain02_frames += (unsigned)plain02;
#endif
#endif
    for (; v < end; ++v) {
        if (grouped''')
    return one(src, 'voice_run_kernel_mode(s, v, 0, 0, noise_lfo);',
               'voice_run_kernel_mode(s, v, 0, 0, noise_lfo S1_PLAIN02_PASS(plain02));')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('/tmp/dnperf/packed-room-frame-noise'))
    src = (parser.parse_args().root/P).read_bytes()
    if hashlib.sha256(src).hexdigest() != EXPECTED:
        raise SystemExit('wrong pinned s1c source')
    txt = src.decode()
    print(''.join(difflib.unified_diff(txt.splitlines(True),variant(txt).splitlines(True),
                                    'a/'+P,'b/'+P)), end='')
