/* The compile command pins the actual source unit and matching private header. */
#ifdef LIBM_MODE
#undef S1C_FASTMATH
#endif
#include TEST_UNIT_SOURCE
__attribute__((visibility("default")))
void probe_phaser(s1u_phaser *p, float *l, float *r, float mix, float rate,
                  float width, float feedback, float sr)
{
    s1u_phaser_run(p, l, r, mix, rate, width, feedback, sr);
}
__attribute__((visibility("default")))
void probe_cache(s1u_phaser *p, float *l, float *r, float mix, float rate,
                 float width, float feedback, float sr, float coefficients[2])
{
#if CACHE_CANDIDATE
    s1u_phaser_run_cached(p, l, r, mix, rate, width, feedback, sr, coefficients);
#else
    (void)coefficients;
    s1u_phaser_run(p, l, r, mix, rate, width, feedback, sr);
#endif
}
__attribute__((visibility("default"))) float probe_cosine(float x) { return cosf(x); }
__attribute__((visibility("default"))) uint64_t probe_path(unsigned i) { (void)i; return 0; }
__attribute__((visibility("default"))) uint64_t probe_exp_count(unsigned reset)
{
    uint64_t count = phaser_test_exp_calls;
    if (reset) phaser_test_exp_calls = 0;
    return count;
}
