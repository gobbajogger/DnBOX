typedef struct { int unused; } s1c;
typedef struct { int unused; } s1c_voice;
#if DNBOX_DIAG_S1_SETUP_SRAM && defined(__PI32V2__) && !defined(DNBOX_S1_GENERIC_XIP)
#define S1_GENERIC_CODE(name) __attribute__((noinline, section(".text.s1_generic_sram." #name)))
#define S1_GENERIC_ENTRY(name) FM1_RENDER_ENTRY(name)
#else
#define S1_GENERIC_CODE(name)
#define S1_GENERIC_ENTRY(name) (name)
#endif
#if DNBOX_DIAG_S1_OUTLINE_KR && DNBOX_DIAG_STEADY_VOICE
/* One control body for both renderers. Mode is internal: 0/1 generic
 * poly/mono, 2 prepared; the caller retains its original control captures. */
static __attribute__((noinline)) S1_GENERIC_CODE(voice_update_shared_controls)
void voice_update_shared_controls(s1c *s, s1c_voice *v, int mode, int ft)
{
    const int prepared = mode >> 1, mono = mode & 1;
#else
static inline __attribute__((always_inline)) void voice_update_controls(s1c *s, s1c_voice *v,
                                                                        int prepared, int mono, int ft)
{
#endif
    (void)s; (void)v; (void)prepared; (void)mono; (void)ft;
}
#if DNBOX_DIAG_S1_OUTLINE_KR && DNBOX_DIAG_STEADY_VOICE
/* Keep control-rate register pressure out of prepared non-tick samples. */
static __attribute__((noinline, minsize)) void voice_update_prepared_controls(s1c *s, s1c_voice *v)
{
    voice_update_shared_controls(s, v, 2, 0);
}
#endif
static void test_dispatch(s1c *s, s1c_voice *v, int prepared, int mono, int ft)
{
#if DNBOX_DIAG_S1_OUTLINE_KR && DNBOX_DIAG_STEADY_VOICE
        if (prepared) voice_update_prepared_controls(s, v);
        else voice_update_shared_controls(s, v, mono, ft);
#elif DNBOX_DIAG_STEADY_VOICE
        voice_update_controls(s, v, prepared, mono, ft);
#else
        voice_update_controls(s, v, 0, mono, ft);
#endif
}
