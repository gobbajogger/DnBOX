from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text()
def rx(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rx('/* Both generic oscillators in one call:', '''#if DNBOX_DIAG_S1_GROUP_FIELDS
#if !DNBOX_DIAG_S1_GROUP_NOISE || !DNBOX_DIAG_S1_SAMPLE_GROUP || !S1_GENERIC_MORPH_CACHE || !DNBOX_DIAG_S1_INLINE_OSC_PAIR || !DNBOX_DIAG_S1_INLINE_DISPATCH
#error "Share frame fields only in the single generic render group"
#endif
typedef struct {
    float osc_volume[2], frac[2], sub, fm, filter_mix;
    int kind[2], filter_type;
    unsigned mode;
} s1_group_fields;
#endif
/* Both generic oscillators in one call:''')
rx('static inline __attribute__((always_inline)) float osc_pair(const s1c *s, s1c_voice *v, int bl)', '''static inline __attribute__((always_inline)) float osc_pair(const s1c *s, s1c_voice *v, int bl
#if DNBOX_DIAG_S1_GROUP_FIELDS
                                                           , const s1_group_fields *frame
#endif
)''')
rx('''    const float vol[2] = {P(VOL1), P(VOL2)};
#pragma clang loop unroll(full)
    for (int i = 0; i < 2; ++i)
        o[i] = morph_decoded(&v->ph[i], v->osc_dt[i], s->prepared_voice.osc_kind[i],
                             s->prepared_voice.osc_frac[i], bl, v->osc_step[i]) * v->vamp * vol[i];''', '''#if DNBOX_DIAG_S1_GROUP_FIELDS
#pragma clang loop unroll(full)
    for (int i = 0; i < 2; ++i)
        o[i] = morph_decoded(&v->ph[i], v->osc_dt[i], frame->kind[i],
                             frame->frac[i], bl, v->osc_step[i]) * v->vamp * frame->osc_volume[i];
#else
    const float vol[2] = {P(VOL1), P(VOL2)};
#pragma clang loop unroll(full)
    for (int i = 0; i < 2; ++i)
        o[i] = morph_decoded(&v->ph[i], v->osc_dt[i], s->prepared_voice.osc_kind[i],
                             s->prepared_voice.osc_frac[i], bl, v->osc_step[i]) * v->vamp * vol[i];
#endif''')
rx('                                                                        , float noise_vol, float noise_level\n#endif','''                                                                        , float noise_vol, float noise_level
#endif
#if DNBOX_DIAG_S1_GROUP_FIELDS
                                                                        , const s1_group_fields *frame
#endif''')
a=s.index('static inline __attribute__((always_inline)) float voice_run_kernel_mode')
b=s.index('#if DNBOX_DIAG_STEADY_VOICE\n#if DNBOX_DIAG_S1_GROUP_NOISE\n#define voice_run_kernel',a)
t=s[a:b]
old='''    const unsigned mode = prepared ? 0u : s->prepared_voice.mode_flags;
    int mono = (int)(mode & 1u);
    int ft = prepared ? 0 : s->prepared_voice.filter_type;'''
assert t.count(old)==1
t=t.replace(old,'''#if DNBOX_DIAG_S1_GROUP_FIELDS
    const unsigned mode = prepared ? 0u : frame->mode;
    int mono = (int)(mode & 1u);
    int ft = prepared ? 0 : frame->filter_type;
    const float sub_v = prepared ? P(SUBV) : frame->sub;
    const float fm_v = prepared ? P(FMV) : frame->fm;
    const float filter_mix = prepared ? P(FMIX) : frame->filter_mix;
#else
''' + old + '''
    const float sub_v = P(SUBV), fm_v = P(FMV), filter_mix = P(FMIX);
#endif''')
# Only the S1_GENERIC_MORPH_CACHE native branch gets the frame; all other profiles
# retain the original expressions through aliases for their compilation path.
u=t.index('    /* Held attack')
marker='''#if !DNBOX_DIAG_STEADY_VOICE || !S1_GENERIC_MORPH_CACHE
    const float sub_v = P(SUBV), fm_v = P(FMV), filter_mix = P(FMIX);
#endif
'''
t=t[:u]+marker+t[u:].replace('P(SUBV)','sub_v').replace('P(FMV)','fm_v').replace('P(FMIX)','filter_mix')
assert t.count('y = osc_pair(s, v, bl);')==1
t=t.replace('y = osc_pair(s, v, bl);','''y = osc_pair(s, v, bl
#if DNBOX_DIAG_S1_GROUP_FIELDS
                     , frame
#endif
        );''')
s=s[:a]+t+s[b:]
rx('''#if DNBOX_DIAG_S1_GROUP_NOISE
#define voice_run_kernel(s, v, prepared) voice_run_kernel_mode(s, v, prepared, 0, P(NOISEV), (prepared) ? 1.0f : VLFO10(LNOISE))''','''#if DNBOX_DIAG_S1_GROUP_FIELDS
#define voice_run_kernel(s, v, prepared) voice_run_kernel_mode(s, v, prepared, 0, P(NOISEV), (prepared) ? 1.0f : VLFO10(LNOISE), NULL)
#elif DNBOX_DIAG_S1_GROUP_NOISE
#define voice_run_kernel(s, v, prepared) voice_run_kernel_mode(s, v, prepared, 0, P(NOISEV), (prepared) ? 1.0f : VLFO10(LNOISE))''')
rx('''#if DNBOX_DIAG_S1_GROUP_NOISE
    return voice_run_kernel_mode(s, v, 1, 1, 0.0f, 1.0f);''','''#if DNBOX_DIAG_S1_GROUP_FIELDS
    return voice_run_kernel_mode(s, v, 1, 1, 0.0f, 1.0f, NULL);
#elif DNBOX_DIAG_S1_GROUP_NOISE
    return voice_run_kernel_mode(s, v, 1, 1, 0.0f, 1.0f);''')
rx('''    const float level = volume != 0.0f ? VLFO10(LNOISE) : 1.0f;
#endif
    for (; v < end; ++v) {''','''    const float level = volume != 0.0f ? VLFO10(LNOISE) : 1.0f;
#endif
#if DNBOX_DIAG_S1_GROUP_FIELDS
    const s1_group_fields frame = {
        {P(VOL1), P(VOL2)}, {s->prepared_voice.osc_frac[0],s->prepared_voice.osc_frac[1]},
        P(SUBV), P(FMV), P(FMIX), {s->prepared_voice.osc_kind[0],s->prepared_voice.osc_kind[1]},
        s->prepared_voice.filter_type,s->prepared_voice.mode_flags,
    };
#endif
    for (; v < end; ++v) {''')
rx('''#if DNBOX_DIAG_S1_GROUP_NOISE
        const float term = voice_run_kernel_mode(s, v, 0, 0, volume, level);''','''#if DNBOX_DIAG_S1_GROUP_FIELDS
        const float term = voice_run_kernel_mode(s, v, 0, 0, volume, level, &frame);
#elif DNBOX_DIAG_S1_GROUP_NOISE
        const float term = voice_run_kernel_mode(s, v, 0, 0, volume, level);''')
p.write_text(s)
