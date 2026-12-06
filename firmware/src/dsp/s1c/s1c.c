/* SPDX-License-Identifier: GPL-3.0-only */
/* Compact Synth One-style engine, written from scratch for DnBOX from the instrument's documented
 * behaviour (control laws, envelope, voice allocation, arpeggiator, FX order). Judged by A/B only.
 * Host prototype: libm math; the device build maps these calls to fm_* helpers. */
#define SDBL_IMPL
#include "s1c.h"
#include "../../../hal/fm_mac.h"
#include "s1u.h"
#include "../../x0x_cold.h"
#include <string.h>
#ifndef S1C_NO_SEQ
#define S1C_NO_SEQ 0
#endif
#if !S1C_NO_SEQ
#include "sdbl.h"
#endif
#if S1C_NO_SEQ
#define ARP_ON(s) 0      /* the shared firmware arp (engine_arp) plays the notes */
#else
#define ARP_ON(s) ((s)->t[ARPON] == 1.0f)
#endif
#ifdef S1C_FASTMATH
#if __has_include("../fastmath.h")
#include "../fastmath.h"  /* firmware single-precision helpers (not newlib's fastmath.h): the device links no libm */
#else
#include "fastmath.h"
#endif
#define expf fm_expf
#define exp2f fm_exp2f
#define log2f fm_log2f
#define powf fm_powf
#define sinf fm_sinf
#define cosf fm_cosf
#define tanf fm_tanf
#define sqrtf fm_sqrtf
#define fabsf fm_fabsf
#define log10f(x) (fm_log2f(x) * 0.301029996f)
#else
#include <math.h>
#define fm_floorf floorf
#endif
/* 16-bit float (1 sign, 5 exponent, 10 mantissa; tiny values flush to 0): delay storage whose
 * error follows the signal down into quiet tails, unlike fixed point */
typedef union { float f; uint32_t u; } s1c_fb;
#define h16_put S1_SETUP_ENTRY(s1u_h16_put)
#define h16_get S1_SETUP_ENTRY(s1u_h16_get)
#ifndef S1C_DL_WET
#define S1C_DL_WET 1.0f
#endif
/* phase increment in q32 for a cycles-per-sample value (any sign/size: wrapped to [0, 1)) */
#if DNBOX_DIAG_S1_NATIVE_FLOOR
__attribute__((always_inline))
#endif
static uint32_t ph_inc(float dt)
{
#if DNBOX_DIAG_S1_NATIVE_FLOOR
    /* The native floor can retain a negative zero; either sign converts
     * to the same integer phase increment. Keep the legacy fallback. */
    if (__builtin_expect((((s1c_fb){.f = dt}).u << 1) < UINT32_C(0x9e000000), 1))
        dt -= fm_floor_whole(dt);
    else
#endif
        dt -= fm_floorf(dt);
    return (uint32_t)(int32_t)(dt * 2147483520.0f) << 1;
}

#if DNBOX_DIAG_S1_NOKR_DRY_TILE
#define S1_NOKR_LOCAL_INLINE __attribute__((always_inline))
#else
#define S1_NOKR_LOCAL_INLINE
#endif

/* A clamped oscillator only steps 0..0.5 cycles. Its integer part is
 * zero, so discard the redundant floor call, not any phase bits. FM
 * carrier uses the unrestricted function because modulation can cross 0. */
static S1_NOKR_LOCAL_INLINE uint32_t ph_inc_bounded(float dt) { return (uint32_t)(int32_t)(dt * 2147483520.0f) << 1; }

enum { I1, I2, BAL, SEMI1, SEMI2, VOL1, VOL2, SUBV, SUBOCT, SUBSQ, FMV, FMA, NOISEV, L1I, L1A, L1R,
       CUT, RES, FMIX, FENV, MONO, GLIDE, FA, FD, FS, FR, AA, AD, AS, AR, DET2, DETM, MVOL, BCD, BCSR,
       PANA, PANF, RVON, RVFB, RVHP, RVMIX, DLON, DLFB, DLT, DLMIX, L2I, L2A, L2R, LCUT, LRES, LMIX,
       LRVMIX, LDEC, LNOISE, LFM, LDET, LFENV, LPITCH, LBC, LTREM, ARPDIR, ARPINT, ARPON, ARPOCT,
       ARPRATE, ARPSEQ, ARPSTEPS, SEQP, SEQOB = SEQP + 16, SEQON = SEQOB + 16, FTYPE = SEQON + 16,
       PHMIX, PHRATE, PHFB, PHW, LEGATO, WIDEN, CMR, CRR, CWR, CMT, CRT, CWT, CMA, CRA, CWA, CMREL,
       CRREL, CWREL, CMG, CRG, CWG, DICT, DIRES, TSYNC, PB = S1C_P_PB, PBMIN, PBMAX, A4, PORT,
       PITCH_SCALE, BLE, TMULT, TRANS, KTRK };   /* 145, the retired oversampling ID, stores the derived pitch factor */

_Static_assert((int)MVOL == (int)S1C_P_MVOL && (int)BCSR == (int)S1C_P_BCSR && (int)PANA == (int)S1C_P_PANA &&
               (int)RVMIX == (int)S1C_P_RVMIX && (int)DLMIX == (int)S1C_P_DLMIX && (int)PHMIX == (int)S1C_P_PHMIX &&
               (int)PHW == (int)S1C_P_PHW && (int)WIDEN == (int)S1C_P_WIDEN, "public ids");
#if DNBOX_DIAG_S1_SETUP_SRAM
#define S1_SETUP_LOCAL_INLINE inline __attribute__((always_inline))
#else
#define S1_SETUP_LOCAL_INLINE
#endif
static const uint8_t smooth_bits[19] = {0xe7,0x5c,0xef,0x7f,0xfd,0x5f,0,0,0,0,0,0,0,0,0xf0,0x02,0,0x80,0x23};
static S1_SETUP_LOCAL_INLINE int smoothed(unsigned i) { return (smooth_bits[i >> 3] >> (i & 7)) & 1; }
#if S1C_FAST
static uint8_t s1c_sm[64]; static unsigned s1c_nsm;   /* ids of the smoothed parameters */
#endif
#if !S1C_BUSFX && !S1C_RVB
static const uint16_t rv_len44[8] = {2473, 2767, 3217, 3557, 3907, 4127, 2143, 1933};
/* per-line random delay drift: depth (s), segment rate (Hz), seed - the Costello network's pitch movement */
static const float rv_dev[8] = {0.0010f, 0.0011f, 0.0017f, 0.0006f, 0.0010f, 0.0011f, 0.0017f, 0.0006f};
static const float rv_hz[8] = {3.100f, 3.500f, 1.110f, 3.973f, 2.341f, 1.897f, 0.891f, 3.221f};
static const uint16_t rv_seed0[8] = {1966, 29491, 22937, 9830, 20643, 22937, 29491, 14417};
static float rv_target(const s1c *s, int n)
{
    return ((float)rv_len44[n] / 44100.0f + (float)s->rv_seed[n] * rv_dev[n] / 32768.0f) * s->sr / (S1C_RV_SCALE * S1C_RV_DEC);
}
static void rv_next(s1c *s, int n)
{
    int32_t v = s->rv_seed[n];
    if (v < 0) v += 65536;
    v = (v * 15625 + 1) & 0xFFFF;
    if (v >= 32768) v -= 65536;   /* 16-bit LCG */
    s->rv_seed[n] = v;
    s->rv_cnt[n] = (int32_t)(s->sr / S1C_RV_DEC / rv_hz[n] + 0.5f);
    s->rv_inc[n] = (rv_target(s, n) - s->rv_del[n]) / (float)s->rv_cnt[n];
}

#endif
#define TWO_PI 6.28318530718f
#define Q32 4294967296.0f
#if S1C_CSM
static const int8_t s1c_smap[150] = {0,1,2,-1,-1,3,4,5,-1,-1,6,7,8,-1,9,-1,10,11,12,13,-1,14,15,16,17,18,19,20,21,22,23,-1,25,-1,26,27,28,29,30,31,32,33,34,35,36,-1,37,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,38,39,40,41,-1,42,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,43,44,24,-1,-1,-1,45};
static const uint8_t s1c_smid[46] = {0,1,2,5,6,7,10,11,12,14,16,17,18,19,21,22,23,24,25,26,27,28,29,30,PITCH_SCALE,32,34,35,36,37,38,39,40,41,42,43,44,46,116,117,118,119,121,143,144,149};
#define S1C_PITCH_CURRENT s1c_smap[PITCH_SCALE]
#define P(i) (s1c_smap[i] >= 0 ? s->c[s1c_smap[i]] : s->t[i])
#else
#define S1C_PITCH_CURRENT PITCH_SCALE
#define P(i) (s->c[i])
#endif
#define S1C_NOISE_MUL 1664525u
static inline S1_NOKR_LOCAL_INLINE uint32_t noise_next(uint32_t seed) { return seed * S1C_NOISE_MUL + 1013904223u; }
static S1_SETUP_LOCAL_INLINE float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static float note_hz(const s1c *s, int n) { n = n < 0 ? 0 : n > 127 ? 127 : n; return s->t[A4] * exp2f((n - 69) / 12.0f); }
static __attribute__((noinline)) float lfo01_code(const s1c *s, int k)
{
    return k == 1 ? s->lfo[0].o01 : k == 2 ? s->lfo[1].o01 : k == 3 ? 0.5f * (s->lfo[0].o01 + s->lfo[1].o01) : 0.0f;
}
static __attribute__((noinline)) float lfo10_code(const s1c *s, int k)
{
    return k == 1 ? s->lfo[0].o10 : k == 2 ? s->lfo[1].o10 : k == 3 ? 0.5f * (s->lfo[0].o10 + s->lfo[1].o10) : 1.0f;
}

static inline float lfo01(const s1c *s, float sel) { return lfo01_code(s, (int)sel); }
static inline float lfo10(const s1c *s, float sel) { return lfo10_code(s, (int)sel); }

/* ---- envelope: one-pole ADSR, attack aims at 1 with tau*0.6 and turns to decay at 0.99 ---- */
enum { E_CLEAR = S1U_E_CLEAR, E_ATK = S1U_E_ATK, E_DEC = S1U_E_DEC, E_REL = S1U_E_REL };
static float pole(float t, float sr) { return t <= 0.0f ? 0.0f : expf(-1.0f / (t * sr)); }
#define env_step s1u_env_step
static X0X_COLD __attribute__((noinline)) void voice_release(s1c *s, s1c_voice *v, int step)
{
    v->stage = 2; v->gate = 0.0f;
    v->sustained = 0;
#if DNBOX_DIAG_LOWCUT_KERNEL
    v->fold_stage = 0;
#endif
    if (step) {
        env_step(&v->ea, 0.0f, P(AA), P(AD), P(AS), P(AR), s->sr);
        env_step(&v->ef, 0.0f, P(FA), P(FD), P(FS), P(FR), s->sr);
    }
}
static void voice_start(s1c_voice *v, int note, int vel, float hz)
{
    float a = vel / 127.0f;
    v->freq = hz; v->vamp = a * a; v->stage = 1; v->gate = 1.0f; v->root = (int8_t)note;
    v->sustained = 0;
#if S1C_KR > 1
    v->kc = 0;
#endif
#if DNBOX_DIAG_LOWCUT_KERNEL
    v->fold_stage = 0;
#endif
}
static void voice_clear(s1c_voice *v) { v->gate = 0.0f; v->stage = 0; v->amp = 0.0f; v->root = -1; }

/* ---- note handling (6-voice poly with the instrument's stealing order, or one mono voice) ---- */
static void key_on(s1c *s, int note, int vel)
{
    float hz = note_hz(s, note + (int)s->t[TRANS]);
    if (s->t[MONO] > 0.0f) {
        s1c_voice *v = &s->v[0];
        s->monof = hz;
        if (s->t[LEGATO] == 0.0f) voice_release(s, v, 1);
        voice_start(v, note, vel, hz);
        return;
    }
    int idx = -1, i;
    for (i = 0; i < S1C_VOICES; i++) if (s->v[i].root == note) { idx = i; break; }
    if (idx < 0) {
        for (i = 0; i < S1C_VOICES; i++) {
            int m = (s->play_idx + i) % S1C_VOICES;
            if (s->v[m].root == -1) { idx = m; break; }
        }
        if (idx < 0) {
            int next = (s->play_idx + 1) % S1C_VOICES;
            /* Preserve existing round-robin priority unless it would cut a
             * gated key when a released voice is still available instead. */
            for (i = 0; i < S1C_VOICES; i++) {
                int m = (next + i) % S1C_VOICES;
                if (s->v[m].stage == 2 && s->v[m].gate <= 0.0f) { idx = m; break; }
            }
            if (idx < 0) idx = next;
        }
    }
    s->play_idx = (uint8_t)idx;
    voice_start(&s->v[idx], note, vel, hz);
}

static inline __attribute__((always_inline)) void voice_note_off(s1c *s, s1c_voice *v, int step)
{
    if (s->damper && v->stage == 1) v->sustained = 1;
    else if (v->stage) voice_release(s, v, step);
}

static void key_off(s1c *s, int note)
{
    int i;
    if (s->t[MONO] > 0.0f) {
        s1c_voice *v = &s->v[0];
        if (s->damper && v->root != note) return;
        if (ARP_ON(s) || !s->nheld) voice_note_off(s, v, 0);
        else {
            int h = s->held[0][0], vel = s->held[0][1];
            v->root = (int8_t)h; v->vamp = (vel / 127.0f) * (vel / 127.0f);
            s->monof = v->freq = note_hz(s, h + (int)s->t[TRANS]);
            if (s->t[LEGATO] == 0.0f) voice_release(s, v, 1);
            v->stage = 1; v->gate = 1.0f; v->sustained = 0;
        }
        return;
    }
    for (i = 0; i < S1C_VOICES; i++)
        if (s->v[i].root == note) { voice_note_off(s, &s->v[i], 1); return; }
}
void s1c_start(s1c *s, int note, int vel)
{
    int i, n = s->nheld;
    if (note < 0 || note > 127) return;
    for (i = 0; i < n; i++) if (s->held[i][0] == note) { for (int j = i; j < n - 1; j++) { s->held[j][0] = s->held[j + 1][0]; s->held[j][1] = s->held[j + 1][1]; } n--; break; }
    if (n == 8) n--;
    for (i = n; i > 0; i--) { s->held[i][0] = s->held[i - 1][0]; s->held[i][1] = s->held[i - 1][1]; }  /* no memmove on the device */
    s->held[0][0] = (int8_t)note; s->held[0][1] = (int8_t)vel; s->nheld = (uint8_t)(n + 1);
    if (!ARP_ON(s)) key_on(s, note, vel);
}
void s1c_stop(s1c *s, int note)
{
    int i, n = s->nheld;
    for (i = 0; i < n; i++) if (s->held[i][0] == note) { for (int j = i; j < n - 1; j++) { s->held[j][0] = s->held[j + 1][0]; s->held[j][1] = s->held[j + 1][1]; } s->nheld--; break; }
    if (!ARP_ON(s)) key_off(s, note);
}
void s1c_stop_all(s1c *s)
{
    int i;
    s->damper = 0;
    s->nheld = 0;
    if (s->t[MONO] > 0.0f) s1c_stop(s, 60);
    else for (i = 0; i < 128; i++) s1c_stop(s, i);
}
void s1c_damper(s1c *s, int down)
{
    s->damper = down != 0;
    if (down) return;
    const int step = !(s->t[MONO] > 0.0f);
    for (unsigned i = 0; i < S1C_VOICES; ++i) {
        s1c_voice *v = &s->v[i];
        if (v->stage == 1 && v->sustained) voice_release(s, v, step);
    }
}
void s1c_reset_seq(s1c *s) { s->nlast = 0; }

/* ---- arpeggiator / step sequencer ---- */
#if !S1C_NO_SEQ
static void seq_off_all(s1c *s) { while (s->nlast) key_off(s, s->last[--s->nlast]); }
static void sequencer(s1c *s)
{
    const float *p = s->t;
    int on = p[ARPON] == 1.0f, n = s->nheld;
    int first_any = !s->prev_held && n, first_none = !n && s->prev_held;
    s->prev_held = (uint8_t)n;
    if (on && (first_any || first_none)) { s->beat.m = 0; s->beat.e = 0; s->beat_step = 0; seq_off_all(s); }
    if (!on && !s->nlast) return;
    /* beat clock in (soft) double precision, like the instrument: the step lands on the same sample */
    if (p[ARPRATE] != s->beat_rate) { s->beat_rate = p[ARPRATE]; s->beat_inc = sd_fdiv(p[ARPRATE] / 60.0f, (uint32_t)s->sr); }
    s->beat = sd_add(s->beat, s->beat_inc);
    int wrapped = sd_ge(s->beat, sd_from_u(s->beat_step + 1, p[TMULT]));
    if (wrapped) s->beat_step++;
    if (!(first_any || wrapped)) return;
    seq_off_all(s);
    if (!on || !n) return;
    int step = (int)s->beat_step, i;
    if (p[ARPSEQ] == 1.0f) {
        int steps = p[ARPSTEPS] > 16 ? 16 : (int)p[ARPSTEPS];
        int k = step % steps, nn = (int)p[SEQP + k], ob = (int)p[SEQOB + k];
        nn = nn < 0 ? nn - ob * 12 : nn + ob * 12;
        if ((int)p[SEQON + k] != 1) return;
        for (i = 0; i < n && s->nlast < 8; i++) {
            int note = s->held[i][0] + nn;
            if (note >= 0 && note < 128) { key_on(s, note, s->held[i][1]); s->last[s->nlast++] = (int8_t)note; }
        }
        return;
    }
    /* arpeggio over the held notes (oldest first) and octaves: up, up-down without repeated ends, down */
    int L = ((int)p[ARPOCT] + 1) * n, dir = (int)p[ARPDIR], count = dir == 1 ? L + (L > 2 ? L - 2 : 0) : L;
    if (count <= 0) return;
    i = (int)(step % (uint32_t)count);
    int idx = dir == 2 ? L - 1 - i : i < L ? i : 2 * L - 2 - i;
    const int8_t *h = s->held[n - 1 - idx % n];
    int note = h[0] + idx / n * (int)p[ARPINT];
    if (note >= 0 && note < 128) { key_on(s, note, h[1]); s->last[s->nlast++] = (int8_t)note; }
}

/* ---- oscillators ---- */
#endif

static inline __attribute__((always_inline)) float blep(float t, float dt)
{
    if (t < dt) { t /= dt; return t + t - t * t - 1.0f; }
    if (t > 1.0f - dt) { t = (t - 1.0f) / dt; return t * t + t + t + 1.0f; }
    return 0.0f;
}
/* the four morph shapes: triangle, square, 1/8 pulse, saw; polyBLEP when band-limiting is on */
static inline __attribute__((always_inline)) float shape(int k, float t, float dt, int bl, float b)
{
    if (k == 0) return t < 0.5f ? 4.0f * t - 1.0f : 3.0f - 4.0f * t;
    if (k == 3) return 2.0f * t - 1.0f - (bl ? b : 0.0f);
    float w = k == 1 ? 0.5f : 0.125f, y = t < w ? -1.0f : 1.0f;
    if (bl) { float u = t + 1.0f - w; if (u >= 1.0f) u -= 1.0f; y += blep(u, dt) - b; }
    return y;
}
/* Both band-limited shapes of a morph in one call. */
#if DNBOX_DIAG_S1_INTEDGE
static X0X_COLD __attribute__((noinline)) float shape_morph(int k, float f, float t, float dt)
#else
static S1_GENERIC_CODE(shape) float shape_morph(int k, float f, float t, float dt)
#endif
{
#if DNBOX_DIAG_S1_COLD_K0_LEAF
    if (k == 0) {
        float y = shape(0, t, dt, 1, 0.0f);
        if (f > 0.0f) {
            const float b = blep(t, dt);
            const float z = shape(1, t, dt, 1, b);
            y += f * (z - y);
        }
        return y;
    }
#else
    if (k == 0 && !(f > 0.0f))
        return t < 0.5f ? 4.0f * t - 1.0f : 3.0f - 4.0f * t;
#endif
    float b = blep(t, dt);
    if (k == 2) {
        /* Pulse and saw use the same phase-edge correction. Keep the morph
         * arithmetic even at f == 1: returning the saw changes rounding. */
        float u = t + 1.0f - 0.125f;
        if (u >= 1.0f) u -= 1.0f;
        float y = t < 0.125f ? -1.0f : 1.0f;
        y += blep(u, dt) - b;
        if (f > 0.0f) {
            float z = 2.0f * t - 1.0f - b;
            y += f * (z - y);
        }
        return y;
    }
    /* One copy of the band-limited shape, evaluated for k and, when morphing, k + 1. */
    float r[2];
    const int n = f > 0.0f ? 2 : 1;
#pragma clang loop unroll(disable)
    for (int i = 0; i < n; ++i)
        r[i] = shape(k + i, t, dt, 1, b);
    float y = r[0];
    if (f > 0.0f) y += f * (r[1] - y);
    return y;
}
static inline __attribute__((always_inline)) void morph_decode(float pos, int *kind, float *fraction)
{
    if (pos > 1.0f) pos -= (int)pos;
    float f = pos * 3.0f; int k = (int)f; if (k > 2) k = 2;
    *kind = k;
    *fraction = f - k;
}
/* Adjacent plain waveforms share threshold tests. Preserve the original
 * interpolation even for fraction == 1, and return the primary shape
 * directly at fraction <= 0 to retain the original arithmetic. */
static inline __attribute__((always_inline)) float shape_morph_plain(int k, float f, float t)
{
    float y, z;
    switch (k) {
    case 0: {
        const int low = t < 0.5f;
        const float q = 4.0f * t;
        y = low ? q - 1.0f : 3.0f - q;
        z = low ? -1.0f : 1.0f;
        break;
    }
    case 1:
        y = t < 0.5f ? -1.0f : 1.0f;
        z = t < 0.125f ? -1.0f : 1.0f;
        break;
    case 2:
        y = t < 0.125f ? -1.0f : 1.0f;
        z = 2.0f * t - 1.0f;
        break;
    default:
        y = shape(k, t, 0.0f, 0, 0.0f);
        z = shape(k + 1, t, 0.0f, 0, 0.0f);
        break;
    }
    if (f > 0.0f) y += f * (z - y);
    return y;
}
#if DNBOX_DIAG_S1_INTEDGE
#ifdef X0X_HOST
unsigned s1c_intedge_ticks;
#endif
static inline __attribute__((always_inline)) int intedge_quiet(uint32_t phase, uint32_t step, int k, float f)
{
    /* step is ph_inc_bounded(dt) at every caller. At most 1024 phase
     * units cover conversion, rounded shift, width and truncation errors.
     * Leave unexpected/large phase steps and kind 0 to their prior path. */
    if ((unsigned)(k - 1) >= 2u || step > (UINT32_C(1) << 28)) return 0;
    const uint32_t radius = step + 1024u, width = radius * 2u;
    if (phase + radius <= width) return 0;
    if (k == 1 && phase + radius - UINT32_C(0x80000000) <= width) return 0;
    if (k == 2 || f > 0.0f)
        if (phase + radius - UINT32_C(0x20000000) <= width) return 0;
    return 1;
}
#endif
static inline __attribute__((always_inline)) float morph_decoded(uint32_t *ph, float dt, int k, float f, int bl, uint32_t step)
{
#if DNBOX_DIAG_S1_K1_INTEGER_PLAIN && DNBOX_DIAG_S1_INTEDGE
    /* Kind 1 morphs square to 1/8 duty pulse. At a quiet point the
     * only intermediate region has exact endpoint levels -1 and +1.
     * Thresholds are the inclusive RN-even preimages of 1/8 and 1/2
     * under uint32 -> binary32 -> exact power-of-two scaling. */
    const uint32_t p = *ph;
    if (k == 1 && (!bl || intedge_quiet(p, step, 1, f))) {
        *ph = p + step;
#ifdef X0X_HOST
        if (bl) __atomic_add_fetch(&s1c_intedge_ticks, 1u, __ATOMIC_RELAXED);
#endif
        if (p >= UINT32_C(0x7fffffc0)) return 1.0f;
        if (p < UINT32_C(0x1ffffff0) || !(f > 0.0f)) return -1.0f;
        return -1.0f + f * 2.0f;
    }
#endif
    float t = (float)*ph * (1.0f / Q32);
    float y;
    if (bl) {
#if DNBOX_DIAG_S1_INTEDGE
        if (intedge_quiet(*ph, step, k, f)) {
#ifdef X0X_HOST
            __atomic_add_fetch(&s1c_intedge_ticks, 1u, __ATOMIC_RELAXED);
#endif
            y = shape_morph_plain(k, f, t);
        } else
#endif
#if DNBOX_DIAG_S1_INTEDGE
            y = FM1_XIP_ENTRY(shape_morph)(k, f, t, dt);
#else
            y = shape_morph(k, f, t, dt);
#endif
    }
    else
        y = shape_morph_plain(k, f, t);
    *ph += step;
    return y;
}
static inline __attribute__((always_inline)) float morph_body(uint32_t *ph, float dt, float pos, int bl, uint32_t step)
{
    int k; float f;
    morph_decode(pos, &k, &f);
    return morph_decoded(ph, dt, k, f, bl, step);
}
#if DNBOX_DIAG_STEADY_VOICE && DNBOX_DIAG_LOWCUT_KERNEL && DNBOX_S1_SKIP_FIXED && S1C_FAST && S1C_CSM && S1C_NO_SEQ
#define S1_GENERIC_MORPH_CACHE 1
#endif

#if S1_GENERIC_MORPH_CACHE
enum { R_LPITCH=3, R_LDET=6, R_LFM=9, R_LMIX=12, R_LRES=15, R_LCUT=18,
       R_LFENV=21, R_LDEC=24, R_LNOISE=27 };
#define VROUTE(id) ((s->prepared_voice.mode_flags >> R_##id) & 7u)
#define VLFO01(id) lfo01_code(s, VROUTE(id))
#define VLFO10(id) lfo10_code(s, VROUTE(id))
#else
#define VROUTE(id) ((int)P(id))
#define VLFO01(id) lfo01(s, P(id))
#define VLFO10(id) lfo10(s, P(id))
#endif

static S1_GENERIC_CODE(morph) float morph_step(uint32_t *ph, float dt, float pos, int bl, uint32_t step)
{
    return morph_body(ph, dt, pos, bl, step);
}
/* Both generic oscillators in one call: the same per-oscillator expressions,
 * mixed exactly as the voice kernel mixes them. */
#if S1_GENERIC_MORPH_CACHE
#if DNBOX_DIAG_S1_INLINE_OSC_PAIR && DNBOX_DIAG_S1_INLINE_DISPATCH
static inline __attribute__((always_inline)) float osc_pair(const s1c *s, s1c_voice *v, int bl)
#else
static S1_GENERIC_CODE(osc_pair) float osc_pair(const s1c *s, s1c_voice *v, int bl)
#endif
#else
static S1_GENERIC_CODE(osc_pair) float osc_pair(s1c_voice *v, float pos1, float pos2,
                                                 float vol1, float vol2, int bl)
#endif
{
#if DNBOX_DIAG_S1_OSC_PAIR_SCALAR && S1_GENERIC_MORPH_CACHE
    /* Preserve each oscillator's phase update and two multiplies before
     * the ordered balance MAC. Avoid taking both outputs through an array. */
    const float vol0 = P(VOL1), vol1 = P(VOL2);
    const float o0 = morph_decoded(&v->ph[0], v->osc_dt[0],
        s->prepared_voice.osc_kind[0], s->prepared_voice.osc_frac[0],
        bl, v->osc_step[0]) * v->vamp * vol0;
    const float o1 = morph_decoded(&v->ph[1], v->osc_dt[1],
        s->prepared_voice.osc_kind[1], s->prepared_voice.osc_frac[1],
        bl, v->osc_step[1]) * v->vamp * vol1;
    return fm_mac_add((1.0f - v->kbal) * o0, v->kbal, o1);
#else
    float o[2];
#if S1_GENERIC_MORPH_CACHE
    const float vol[2] = {P(VOL1), P(VOL2)};
#pragma clang loop unroll(full)
    for (int i = 0; i < 2; ++i)
        o[i] = morph_decoded(&v->ph[i], v->osc_dt[i], s->prepared_voice.osc_kind[i],
                             s->prepared_voice.osc_frac[i], bl, v->osc_step[i]) * v->vamp * vol[i];
#else
    const float pos[2] = {pos1, pos2}, vol[2] = {vol1, vol2};
#pragma clang loop unroll(disable)
    for (int i = 0; i < 2; ++i)
        o[i] = morph_body(&v->ph[i], v->osc_dt[i], pos[i], bl, v->osc_step[i]) * v->vamp * vol[i];
#endif
    return fm_mac_add((1.0f - v->kbal) * o[0], v->kbal, o[1]);
#endif
}
static float morph(uint32_t *ph, float hz, float pos, int bl, float sr)
{
    float dt = hz / sr;
    return morph_step(ph, dt, pos, bl, ph_inc_bounded(dt));
}
static float sine_q(uint32_t ph) { return sinf((float)ph * (TWO_PI / Q32)); }

/* ---- filters ---- */
#if S1C_HFR || S1C_DLAA
static void bq_lp(s1c_bq *q, float f, float sr)
{
    float c = tanf(3.14159265f * f / sr), a = 1.0f / (1.0f + 1.41421356f * c + c * c);
    q->b0 = c * c * a; q->b1 = 2.0f * c * c * a; q->b2 = c * c * a;
    q->a1 = 2.0f * (c * c - 1.0f) * a; q->a2 = (1.0f - 1.41421356f * c + c * c) * a;
}
static void bq_hp(s1c_bq *q, float f, float sr)
{
    float c = tanf(3.14159265f * f / sr), a = 1.0f / (1.0f + 1.41421356f * c + c * c);
    q->b0 = a; q->b1 = -2.0f * a; q->b2 = a;
    q->a1 = 2.0f * (c * c - 1.0f) * a; q->a2 = (1.0f - 1.41421356f * c + c * c) * a;
}
static float bq_run(const s1c_bq *q, float *z, float x)
{
    float y = q->b0 * x + z[0];
    z[0] = q->b1 * x - q->a1 * y + z[1]; z[1] = q->b2 * x - q->a2 * y;
    return y;
}
static float hfr_noise(s1c *s) { s->rnd = noise_next(s->rnd); return (float)(int32_t)s->rnd * (1.0f / 2147483648.0f); }
static float bq_norm(s1c *s, const s1c_bq *q)   /* 1 / rms of high-passed uniform noise (load time) */
{
    float z[2] = {0.0f, 0.0f}, e = 0.0f;
    for (int i = 0; i < 4096; i++) { float y = bq_run(q, z, hfr_noise(s)); if (i >= 512) e += y * y; }
    return e > 0.0f ? sqrtf(3584.0f / e) : 0.0f;
}
#endif

#define ladder s1u_ladder
#define ladder_a s1u_ladder_a
#define hp2 S1_SETUP_ENTRY(s1u_hp2)
static float moog(float *h, float in, float cut, float res, float sr)
{
    /* four one-pole stages with resonance feedback, run twice per sample (2x oversampled) */
    float x = cut * (2.0f / sr), o = 0.0f;
    if (x > 1.0f) x = 1.0f;
    float A = 1.0f - x * (1.56874466f + x * (-1.73140822f + x * (1.55879259f + x * (-0.711601815f + x * 0.118475673f))));
    float fb = res * (3.98720139f + x * (3.68178143f - x * 3.93633599f));
    for (int k = 0; k < 2; k++) {
        float tmp = h[3], v = in - fb * 0.5f * (h[3] + h[4]);
        float z1 = v + A * (h[0] - v), z2 = z1 + A * (h[1] - z1), z3 = z2 + A * (h[2] - z2), z4 = z3 + A * (h[3] - z3);
        h[0] = z1; h[1] = z2; h[2] = z3; h[3] = z4; h[4] = tmp;
        o += z4;
    }
    return 0.5f * o;
}
static float buthp(float *y, float in, float f, float sr)
{
    float c = tanf(3.14159265f * f / sr), a1 = 1.0f / (1.0f + 1.41421356f * c + c * c);
    float a4 = 2.0f * (c * c - 1.0f) * a1, a5 = (1.0f - 1.41421356f * c + c * c) * a1;
    float t = in - a4 * y[0] - a5 * y[1], o = t * a1 - 2.0f * a1 * y[0] + a1 * y[1];
    y[1] = y[0]; y[0] = t;
    return o;
}
static float butbp(float *y, float in, float f, float bw, float sr)
{
    float c = 1.0f / tanf(3.14159265f * bw / sr), d = 2.0f * cosf(TWO_PI * f / sr), a1 = 1.0f / (1.0f + c);
    float a4 = -c * d * a1, a5 = (c - 1.0f) * a1;
    float t = in - a4 * y[0] - a5 * y[1], o = t * a1 - a1 * y[1];
    y[1] = y[0]; y[0] = t;
    return o;
}

/* ---- one voice sample ---- */
static float voice_run(s1c *s, s1c_voice *v)
{
    int mono = P(MONO) > 0.0f;
    float base = mono ? s->monos : v->freq, half = 0.5f * s->sr;
    float plfo = 1.0f + lfo01(s, P(LPITCH)) * 0.0594630944f;
    float k = P(PITCH_SCALE) * plfo;
    float f1 = clampf(base * exp2f((int)P(SEMI1) / 12.0f) * k, 0.0f, half);
    float det = P(DET2) * (v->freq / 261.6255653f);
    if ((int)P(LDET)) det *= lfo01(s, P(LDET));
    float f2 = clampf(base * exp2f((int)P(SEMI2) / 12.0f) * k + det, 0.0f, half);
    float fs = clampf(base * k / (2.0f * (1.0f + P(SUBOCT))), 0.0f, half);
    float ff = clampf(base * k, 0.0f, half);
    float idx = P(FMA) * lfo10(s, P(LFM)); idx = clampf(idx, 0.0f, 15.0f);
    float dec = clampf(P(AD) * lfo10(s, P(LDEC)), 0.005f, 2.0f);
    float bal = clampf(P(BAL) + lfo01(s, P(LMIX)), 0.0f, 1.0f);
    float res = clampf(P(RES) * lfo10(s, P(LRES)), 0.0f, 0.98f);
    v->amp = env_step(&v->ea, v->gate, P(AA), dec, P(AS), P(AR), s->sr);
    v->fenv = env_step(&v->ef, v->gate, P(FA), P(FD), P(FS), P(FR), s->sr);
    float cut = P(CUT) * lfo10(s, P(LCUT)), em = P(FENV) * lfo10(s, P(LFENV));
    cut = clampf(cut - cut * em * (1.0f - v->fenv), 64.0f, 22050.0f);
    int bl = P(BLE) > 0.0f;
    float o1 = morph(&v->ph[0], f1, P(I1), bl, s->sr) * v->vamp * P(VOL1);
    float o2 = morph(&v->ph[1], f2, P(I2), bl, s->sr) * v->vamp * P(VOL2);
    float y = (1.0f - bal) * o1 + bal * o2;
    float sub = sine_q(v->ph[2]);
    v->ph[2] += ph_inc_bounded(fs / s->sr);
    y += P(SUBSQ) != 0.0f ? (sub > 0.0f ? P(SUBV) : -P(SUBV)) : sub * v->vamp * P(SUBV) * 3.0f;
    if (P(FMV) != 0.0f) {
        float mod = sine_q(v->mph) * ff * idx;
        v->mph += ph_inc_bounded(ff / s->sr);
        y += sine_q(v->cph) * v->vamp * P(FMV);
        v->cph += ph_inc((ff + mod) / s->sr);
    }
    if (P(NOISEV) != 0.0f) {
        s->rnd = noise_next(s->rnd);
        y += ((float)(int32_t)s->rnd * (1.0f / 2147483648.0f)) * v->vamp * P(NOISEV) * lfo10(s, P(LNOISE));
    }
    float pitch = log2f(f1 > 0.0f ? f1 : 261.0f), kt = 1.0f - clampf((pitch - 6.0f) / 5.0f, 0.0f, 1.0f);
    float kf = 1.0f - P(KTRK);
    y *= v->amp * ((1.0f - kf) * kt * kt + kf);
    int ft = (int)P(FTYPE);
    float fo = ft == 0 ? moog(v->lp, y, cut, res, s->sr)
             : ft == 1 ? butbp(v->bq, y, cut, 0.0625f * s->sr * (exp2f(clampf(1.0f - res, 0.0f, 1.0f)) - 1.0f), s->sr)
             : buthp(v->bq, y, cut, s->sr);
    return fm_mac_add(y, P(FMIX), fo - y);   /* filter mix glides in from dry at start-up */
}

#if S1C_KR > 1 || S1C_FAST
#define sine_t s1u_sin
#endif
#if S1C_KR > 1
#if DNBOX_DIAG_PREPARED_LEAVES
#if !DNBOX_DIAG_STEADY_VOICE
#error "Prepared DSP leaves require the guarded full-rate voice kernel"
#endif
static inline float release_env(s1u_env *e, float gate, float sustain)
{
    e->prev = gate;
    return e->y = (1.0f - e->a) * (gate * sustain) + e->a * e->y;
}

static inline S1_NOKR_LOCAL_INLINE float prepared_fold_wrap(float dt)
{
#if DNBOX_DIAG_S1_NATIVE_FLOOR
    /* Folded admission bounds kff at 512 Hz and kidx at 15, with 44.1 kHz
     * rendering. The interpolated sine stays in [-1, 1], so |dt| < 1. */
    return dt - fm_floor_whole(dt);
#else
    return dt < 0.0f ? dt + 1.0f : dt;
#endif
}

static inline uint32_t prepared_phase_inc(float dt)
{
#if !DNBOX_DIAG_S1_NATIVE_FLOOR
    /* This range has only two possible floor values. Keep the original
     * phase wrapping and two-rounding conversion for every other value. */
    if (dt >= 0.0f && dt < 1.0f) return ph_inc_bounded(dt);
    if (dt < 0.0f && dt >= -1.0f) return ph_inc_bounded(dt + 1.0f);
#endif
    return ph_inc(dt);
}
#endif
#if DNBOX_DIAG_STEADY_VOICE
static inline float prepared_pulse_saw(uint32_t *phase, uint32_t step, float blend)
{
    float t = (float)*phase * (1.0f / Q32);
    float pulse = t < 0.125f ? -1.0f : 1.0f;
    float saw = 2.0f * t - 1.0f - 0.0f;
    *phase += step;
#if DNBOX_DIAG_PREPARED_MAC
    return fm_mac_add(pulse, blend, saw - pulse);
#else
    return pulse + blend * (saw - pulse);
#endif
}
#endif
#if DNBOX_DIAG_LOWCUT_KERNEL
static inline __attribute__((always_inline)) float prepared_ladder_fold(float h[5], float x, float pole, float feedback)
{
    /* Four full-rate poles at A². The preceding terminal state compensates
     * the low-frequency group delay of the two held-input substeps. */
    float out = h[3];
    float input = fm_mac_sub(x, feedback, out);
    float a = fm_mac_add(input, pole, h[0] - input);
    float b = fm_mac_add(a, pole, h[1] - a);
    float c = fm_mac_add(b, pole, h[2] - b);
    float d = fm_mac_add(c, pole, out - c);
    h[0] = a; h[1] = b; h[2] = c; h[3] = d;
    h[4] = (out + d) * 0.5f;
    return out;
}
#endif
/* Cheap voice: pitch, LFO, key-tracking and filter coefficients at control rate (every S1C_KR
 * samples), sines from a 256-point table, the filter envelope still per sample in the cutoff. */
#if DNBOX_DIAG_S1_STEADY_EDGE
#if !DNBOX_DIAG_STEADY_VOICE || !DNBOX_DIAG_LOWCUT_KERNEL || !DNBOX_DIAG_PREPARED_LEAVES || !DNBOX_DIAG_PREPARED_MAC || !S1C_NO_SEQ
#error "The steady edge requires prepared envelope drives and fixed per-span controls"
#endif
#endif
#if DNBOX_DIAG_S1_STAGED_LIVENESS
#if !(DNBOX_DIAG_S1_STEADY_EDGE && DNBOX_DIAG_LOWCUT_KERNEL && DNBOX_DIAG_STEADY_VOICE)
#error "Staged liveness requires both prepared voice leaves"
#endif
/* Keep later loads out of the current stage's register set. The empty
 * barrier preserves the DSP operations and the program order of stores. */
#define S1C_STAGE_FENCE(y) ((y) = fm_stage_fence(y))
#define S1C_EDGE_FENCE(y) do { \
    if (DNBOX_DIAG_S1_OUTLINE_KR && prepared && !steady_edge) S1C_STAGE_FENCE(y); \
} while (0)
#define S1C_STEADY_FENCE(y) do { if (steady_edge) S1C_STAGE_FENCE(y); } while (0)
#else
#define S1C_STAGE_FENCE(y) ((void)0)
#define S1C_STEADY_FENCE(y) ((void)0)
#define S1C_EDGE_FENCE(y) ((void)0)
#endif

#if DNBOX_DIAG_S1_BP_POSITIVE_COS && defined(S1C_FASTMATH)
static inline __attribute__((always_inline)) float bp_positive_cos(float angle)
{
    /* Positive normals in [1/128, 3] satisfy
     * floor(0.5 + angle/(2*pi)) == +0, under the separate binary32
     * operations used by both fm_mac_add definitions. The three
     * positive-constant subtracts consequently leave angle unchanged.
     * Preserve the original half-pi shift, pi check and polynomial. */
    const uint32_t bits = ((s1c_fb){.f = angle}).u;
    if (bits - UINT32_C(0x3c000000) <= UINT32_C(0x04400000)) {
        float r = angle + 0.5f * FM_PI;
        if (r >= FM_PI) r -= FM_TWO_PI;
        return fm_sin_pi(r);
    }
    return fm_cosf(angle);
}
#define S1_BP_COS bp_positive_cos
#else
#define S1_BP_COS cosf
#endif

#if DNBOX_DIAG_S1_BP_COS_CACHE && defined(X0X_HOST)
static unsigned bp_hits, bp_misses;
#endif
static inline __attribute__((always_inline)) void voice_update_controls(s1c *s, s1c_voice *v,
                                                                        int prepared, int mono, int ft)
{
    (void)prepared;
    v->kc = S1C_KR;
#if DNBOX_DIAG_LOWCUT_KERNEL
    v->folded_pole = 0.0f;
#endif
    float osc1_hz = 0.0f;
#if S1_GENERIC_MORPH_CACHE
    if (prepared || !(s->prepared_voice.mode_flags & 0x80000000u) || !(v->fold_stage & 0x80u)) {
#endif
    float base = mono ? s->monos : v->freq, half = 0.5f * s->sr;
#if DNBOX_DIAG_STEADY_VOICE
#if DNBOX_DIAG_PREPARED_MAC
    float plfo = prepared ? fm_mac_add(1.0f, s->lfo[0].o01, 0.0594630944f)
                          : 1.0f + VLFO01(LPITCH) * 0.0594630944f;
#else
    float plfo = 1.0f + (prepared ? s->lfo[0].o01 : VLFO01(LPITCH)) * 0.0594630944f;
#endif
    float k = P(PITCH_SCALE) * plfo;
    const float *ratio = s->prepared_voice.semitone;
    osc1_hz = clampf(base * ratio[0] * k, 0.0f, half);
    float det = P(DET2) * (v->freq / 261.6255653f);
    if (!prepared && VROUTE(LDET)) det *= VLFO01(LDET);
#if DNBOX_DIAG_PREPARED_MAC
    float osc2_hz = clampf(prepared ? fm_mac_add(det, base * ratio[1], k) : base * ratio[1] * k + det, 0.0f, half);
#else
    float osc2_hz = clampf(base * ratio[1] * k + det, 0.0f, half);
#endif
#else
    float plfo = 1.0f + VLFO01(LPITCH) * 0.0594630944f, k = P(PITCH_SCALE) * plfo;
    int sem1=(int)P(SEMI1), sem2=(int)P(SEMI2);
    osc1_hz = clampf(base * (sem1?exp2f(sem1 / 12.0f):1.0f) * k, 0.0f, half);
    float det = P(DET2) * (v->freq / 261.6255653f);
    if (VROUTE(LDET)) det *= VLFO01(LDET);
    float osc2_hz = clampf(base * (sem2?exp2f(sem2 / 12.0f):1.0f) * k + det, 0.0f, half);
#endif
    float sub_hz = clampf(base * k / (2.0f * (1.0f + P(SUBOCT))), 0.0f, half);
    v->kff = clampf(base * k, 0.0f, half);
    /* These frequencies only move on this voice's control tick. */
    v->osc_dt[0] = osc1_hz / s->sr;
    v->osc_dt[1] = osc2_hz / s->sr;
    v->osc_step[0] = ph_inc_bounded(v->osc_dt[0]);
    v->osc_step[1] = ph_inc_bounded(v->osc_dt[1]);
    v->sub_step = ph_inc_bounded(sub_hz / s->sr);
    v->fm_step = ph_inc_bounded(v->kff / s->sr);
#if S1_GENERIC_MORPH_CACHE
        if (!prepared) v->fold_stage |= 0x80u;
    }
#endif
#if DNBOX_DIAG_STEADY_VOICE
    float group = 0.5f * (s->lfo[0].o10 + s->lfo[1].o10);
    v->kidx = clampf(P(FMA) * (prepared ? group : VLFO10(LFM)), 0.0f, 15.0f);
    v->kbal = clampf(P(BAL) + (prepared ? 0.0f : VLFO01(LMIX)), 0.0f, 1.0f);
    float resonance = clampf(P(RES) * (prepared ? 1.0f : VLFO10(LRES)), 0.0f, 0.98f);
    float kf = prepared ? 1.0f : 1.0f - P(KTRK);
#else
    v->kidx = clampf(P(FMA) * VLFO10(LFM), 0.0f, 15.0f);
    v->kbal = clampf(P(BAL) + VLFO01(LMIX), 0.0f, 1.0f);
    float resonance = clampf(P(RES) * VLFO10(LRES), 0.0f, 0.98f);
    float kf = 1.0f - P(KTRK);
#endif
    if (kf == 1.0f) v->kkey = 1.0f;
    else {
        float pitch = log2f(osc1_hz > 0.0f ? osc1_hz : 261.0f);
        float kt = 1.0f - clampf((pitch - 6.0f) / 5.0f, 0.0f, 1.0f);
        v->kkey = (1.0f - kf) * kt * kt + kf;
    }
#if DNBOX_DIAG_STEADY_VOICE
    float cutoff = P(CUT) * (prepared ? group : VLFO10(LCUT));
    float env_amount = P(FENV) * (prepared ? 1.0f : VLFO10(LFENV));
#else
    float cutoff = P(CUT) * VLFO10(LCUT);
    float env_amount = P(FENV) * VLFO10(LFENV);
#endif
#if DNBOX_DIAG_PREPARED_MAC && DNBOX_DIAG_STEADY_VOICE
    float cut = clampf(prepared ? fm_mac_sub(cutoff, cutoff * env_amount, 1.0f - v->fenv)
                                : cutoff - cutoff * env_amount * (1.0f - v->fenv), 64.0f, 22050.0f);
#else
    float cut = clampf(cutoff - cutoff * env_amount * (1.0f - v->fenv), 64.0f, 22050.0f);
#endif
    if (ft == 0) {
        float x = cut * (2.0f / s->sr); if (x > 1.0f) x = 1.0f;
        v->kA = ladder_a(x);
#if DNBOX_DIAG_PREPARED_MAC && DNBOX_DIAG_STEADY_VOICE
        if (prepared)
            v->kfb = resonance * fm_mac_add(3.98720139f, x, fm_mac_sub(3.68178143f, x, 3.93633599f));
        else
#endif
            v->kfb = resonance * (3.98720139f + x * (3.68178143f - x * 3.93633599f));
#if DNBOX_DIAG_LOWCUT_KERNEL
        if (prepared && v->kA >= 0.9f && v->kA <= 1.0f && v->kfb >= 0.0f && v->kfb <= 1.25f &&
            v->kff > 0.0f && v->kff <= 512.0f)
            v->folded_pole = v->kA * v->kA;
#endif
    } else if (ft == 1) {
#if DNBOX_DIAG_STEADY_VOICE
        /* Bandpass never admits the prepared lowpass path. Reuse its
         * scratch fields for the last exact bandwidth input and result. */
        if (s->prepared_voice.blend[0] != resonance) {
            float bw = 0.0625f * s->sr * (exp2f(clampf(1.0f - resonance, 0.0f, 1.0f)) - 1.0f);
            s->prepared_voice.blend[1] = 1.0f / tanf(3.14159265f * bw / s->sr);
            s->prepared_voice.blend[0] = resonance;
        }
        float cc = s->prepared_voice.blend[1];
#else
        float bw = 0.0625f * s->sr * (exp2f(clampf(1.0f - resonance, 0.0f, 1.0f)) - 1.0f);
        float cc = 1.0f / tanf(3.14159265f * bw / s->sr);
#endif
        const float angle = TWO_PI * cut / s->sr;
        float d;
#if DNBOX_DIAG_S1_BP_COS_CACHE
        /* Key the exact input. Positive finite angles only; the boot/reset
         * zero cannot match and exceptional inputs never enter the cache. */
        if (angle > 0.0f && angle < 3.2f) {
            if (s->bp_last_angle == angle) {
                d = s->bp_last_d;
#if defined(X0X_HOST)
                ++bp_hits;
#endif
            } else {
                d = 2.0f * S1_BP_COS(angle);
                s->bp_last_d = d;
                s->bp_last_angle = angle;
#if defined(X0X_HOST)
                ++bp_misses;
#endif
            }
        } else
#endif
        d = 2.0f * S1_BP_COS(angle);
        float a1 = 1.0f / (1.0f + cc);
        v->ka1 = a1; v->ka4 = -cc * d * a1; v->ka5 = (cc - 1.0f) * a1;
    } else {
        float cc = tanf(3.14159265f * cut / s->sr), a1 = 1.0f / (1.0f + 1.41421356f * cc + cc * cc);
        v->ka1 = a1; v->ka4 = 2.0f * (cc * cc - 1.0f) * a1; v->ka5 = (1.0f - 1.41421356f * cc + cc * cc) * a1;
    }
}

#if DNBOX_DIAG_S1_LATE_FOLD
#if !(DNBOX_DIAG_S1_OUTLINE_KR && DNBOX_DIAG_STEADY_VOICE && DNBOX_DIAG_LOWCUT_KERNEL && DNBOX_S1_COMMIT_TILE)
#error "Late folded admission requires a committed prepared voice and its outlined control tick"
#endif
#if defined(__PI32V2__) && !DNBOX_DIAG_S1_SETUP_SRAM
#error "Late folded admission requires its protected control closure"
#endif
#if DNBOX_DIAG_S1_PLANNED_SERIAL && !DNBOX_DIAG_S1_DYNAMIC_SERIAL
#error "The static serial voice plan assumes the fold stage remains fixed across the span"
#endif
_Static_assert(sizeof(((s1c *)0)->prepared_voice) == 44, "Late folded span fits the existing padding");
static S1_SETUP_LOCAL_INLINE int prepared_attack_stable(const s1u_env *env, unsigned frames);
#ifdef X0X_HOST
unsigned s1c_late_fold_admits;
int s1c_disable_late_fold;
#endif
static __attribute__((noinline, minsize)) S1_SETUP_CODE(voice_admit_late_fold)
void voice_admit_late_fold(s1c *s, s1c_voice *v, unsigned frames)
{
#ifdef X0X_HOST
    if (s1c_disable_late_fold) return;
#endif
    if (v->gate != 1.0f || v->ea.prev != 1.0f || v->ef.prev != 1.0f ||
        v->kbal != clampf(P(BAL), 0.0f, 1.0f) ||
        !prepared_attack_stable(&v->ea, frames) || !prepared_attack_stable(&v->ef, frames))
        return;
    const float amp_target = v->ea.mode == E_ATK ? 1.0f : v->gate * P(AS);
    const float filter_target = v->ef.mode == E_ATK ? 1.0f : v->gate * P(FS);
    v->amp_drive = (1.0f - v->ea.a) * amp_target;
    v->filter_drive = (1.0f - v->ef.a) * filter_target;
    v->fold_stage = v->stage;
#ifdef X0X_HOST
    __atomic_fetch_add(&s1c_late_fold_admits, 1u, __ATOMIC_RELAXED);
#endif
}
#endif

#if DNBOX_DIAG_S1_KR16
#if !(DNBOX_DIAG_S1_OUTLINE_KR && DNBOX_DIAG_S1_LATE_FOLD && DNBOX_DIAG_STEADY_VOICE && DNBOX_DIAG_LOWCUT_KERNEL)
#error "Adaptive KR16 requires the outlined committed folded renderer"
#endif
_Static_assert(S1C_KR == 8, "The longer interval must preserve the original eight-sample grid");
#define S1_MAX_KR 16u
#ifdef X0X_HOST
unsigned s1c_kr16_ticks;
int s1c_kr16_disable;
#endif
#else
#define S1_MAX_KR S1C_KR
#endif

#if DNBOX_DIAG_S1_OUTLINE_KR && DNBOX_DIAG_STEADY_VOICE
/* Keep control-rate register pressure out of prepared non-tick samples. */
static __attribute__((noinline, minsize)) void voice_update_prepared_controls(s1c *s, s1c_voice *v)
{
    voice_update_controls(s, v, 1, 0, 0);
#if DNBOX_DIAG_S1_LATE_FOLD
    /* The current edge sample keeps its renderer. The next sample may use
     * the prepared leaf, with the same bound as block-entry admission. */
    const unsigned frames = s->prepared_voice.late_fold_frames;
    if (frames && v->stage == 1 && v->fold_stage != 1 && v->folded_pole > 0.0f)
        voice_admit_late_fold(s, v, frames);
#endif
#if DNBOX_DIAG_S1_KR16
    if (s->prepared_voice.kr16 && v->fold_stage == 1 && v->stage == 1 &&
        v->folded_pole > 0.0f && v->freq <= 450.0f &&
        v->ef.a >= 0.999f && v->ef.a <= 1.0f && v->fenv >= 0.0f && v->fenv <= 1.0f) {
        v->kc = S1_MAX_KR;
#ifdef X0X_HOST
        __atomic_fetch_add(&s1c_kr16_ticks, 1u, __ATOMIC_RELAXED);
#endif
    }
#endif
}
#endif

#if DNBOX_DIAG_STEADY_VOICE
static inline __attribute__((always_inline)) float voice_run_kernel_mode(s1c *s, s1c_voice *v,
                                                                        int prepared, int steady_edge)
#else
static float voice_run_kr(s1c *s, s1c_voice *v)
#endif
{
#if DNBOX_DIAG_STEADY_VOICE
    (void)steady_edge;
#endif
#if DNBOX_DIAG_STEADY_VOICE
#if S1_GENERIC_MORPH_CACHE
    const unsigned mode = prepared ? 0u : s->prepared_voice.mode_flags;
    int mono = (int)(mode & 1u);
    int ft = prepared ? 0 : s->prepared_voice.filter_type;
#else
    int mono = prepared ? 0 : P(MONO) > 0.0f;
    int ft = prepared ? 0 : (int)P(FTYPE);
#endif
#else
    int mono = P(MONO) > 0.0f, ft = (int)P(FTYPE);
#endif
    /* Held attack and decay use the same recurrence as the generic envelope.
     * Keep threshold changes in sample order and take the generic edge path. */
#if DNBOX_DIAG_S1_STEADY_EDGE
    if (steady_edge) {
        /* Span admission proved these drives cannot change before the next
         * block. Preserve the different held and release recurrences. */
        if (v->stage == 2) {
            v->ea.prev = v->ef.prev = v->gate;
            v->amp = v->ea.y = v->amp_drive + v->ea.a * v->ea.y;
            v->fenv = v->ef.y = v->filter_drive + v->ef.a * v->ef.y;
        } else {
            v->amp = v->ea.y = fm_mac_add(v->amp_drive, v->ea.a, v->ea.y);
            v->fenv = v->ef.y = fm_mac_add(v->filter_drive, v->ef.a, v->ef.y);
        }
    } else
#endif
#if S1_GENERIC_MORPH_CACHE
    if (!prepared && (v->fold_stage & 0x7fu) == 3u) {
        v->amp = v->ea.y = fm_mac_add(v->amp_drive, v->ea.a, v->ea.y);
        v->fenv = v->ef.y = v->filter_drive + v->ef.a * v->ef.y;
    } else
#endif
    if (v->gate == 1.0f && v->ea.prev == 1.0f && v->ef.prev == 1.0f &&
        (v->ea.mode == E_ATK || v->ea.mode == E_DEC) &&
        (v->ef.mode == E_ATK || v->ef.mode == E_DEC)) {
        int ea_atk = v->ea.mode == E_ATK, ef_atk = v->ef.mode == E_ATK;
        v->amp = v->ea.y = fm_mac_add((1.0f - v->ea.a) * (ea_atk ? 1.0f : P(AS)), v->ea.a, v->ea.y);
        if (ea_atk && v->ea.y > 0.99f) {
            v->ea.mode = E_DEC;
#if DNBOX_DIAG_STEADY_VOICE
            v->ea.a = pole(clampf(P(AD) * (prepared ? 1.0f : VLFO10(LDEC)), 0.005f, 2.0f), s->sr);
#else
            v->ea.a = pole(clampf(P(AD) * VLFO10(LDEC), 0.005f, 2.0f), s->sr);
#endif
        }
#if DNBOX_DIAG_PREPARED_MAC && DNBOX_DIAG_STEADY_VOICE
        if (prepared)
            v->fenv = v->ef.y = fm_mac_add((1.0f - v->ef.a) * (ef_atk ? 1.0f : P(FS)), v->ef.a, v->ef.y);
        else
#endif
            v->fenv = v->ef.y = (1.0f - v->ef.a) * (ef_atk ? 1.0f : P(FS)) + v->ef.a * v->ef.y;
        if (ef_atk && v->ef.y > 0.99f) {
            v->ef.mode = E_DEC;
            v->ef.a = pole(P(FD), s->sr);
        }
#if DNBOX_DIAG_PREPARED_LEAVES
    } else if (v->gate == 0.0f && v->ea.prev == 0.0f && v->ef.prev == 0.0f &&
               v->ea.mode == E_REL && v->ef.mode == E_REL) {
        v->amp = release_env(&v->ea, v->gate, P(AS));
        v->fenv = release_env(&v->ef, v->gate, P(FS));
#endif
    } else {
#if DNBOX_DIAG_STEADY_VOICE
        float decay = clampf(P(AD) * (prepared ? 1.0f : VLFO10(LDEC)), 0.005f, 2.0f);
        v->amp = env_step(&v->ea, v->gate, P(AA), decay, P(AS), P(AR), s->sr);
#else
        v->amp = env_step(&v->ea, v->gate, P(AA), clampf(P(AD) * VLFO10(LDEC), 0.005f, 2.0f), P(AS), P(AR), s->sr);
#endif
        v->fenv = env_step(&v->ef, v->gate, P(FA), P(FD), P(FS), P(FR), s->sr);
    }
#if DNBOX_DIAG_S1_STEADY_EDGE
    if (--v->kc <= 0 && !steady_edge) {
#else
    if (--v->kc <= 0) {
#endif
#if DNBOX_DIAG_S1_OUTLINE_KR && DNBOX_DIAG_STEADY_VOICE
        if (prepared) voice_update_prepared_controls(s, v);
        else
#endif
#if DNBOX_DIAG_STEADY_VOICE
            voice_update_controls(s, v, prepared, mono, ft);
#else
            voice_update_controls(s, v, 0, mono, ft);
#endif
    }
#if S1_GENERIC_MORPH_CACHE
    int bl = prepared ? P(BLE) > 0.0f : (int)(mode & 2u);
#else
    int bl = P(BLE) > 0.0f;
#endif
    float y;
#if DNBOX_DIAG_STEADY_VOICE
    if (prepared) {
        float osc1 = prepared_pulse_saw(&v->ph[0], v->osc_step[0], s->prepared_voice.blend[0]);
        float osc2 = prepared_pulse_saw(&v->ph[1], v->osc_step[1], s->prepared_voice.blend[1]);
        float o1 = osc1 * v->vamp * P(VOL1), o2 = osc2 * v->vamp * P(VOL2);
        y = fm_mac_add((1.0f - v->kbal) * o1, v->kbal, o2);
    } else
#endif
#if S1_GENERIC_MORPH_CACHE
        y = osc_pair(s, v, bl);
#else
        y = osc_pair(v, P(I1), P(I2), P(VOL1), P(VOL2), bl);
#endif
#if DNBOX_DIAG_PREPARED_LEAVES
#define VOICE_SINE(phase) s1u_sin_inline(phase)      /* s1u_sin is this same table read */
#else
#define VOICE_SINE(phase) sine_t(phase)
#endif
    S1C_STEADY_FENCE(y);
    S1C_EDGE_FENCE(y);
#if DNBOX_DIAG_S1_SQUARE_SUB_SIGN && S1_GENERIC_MORPH_CACHE && DNBOX_DIAG_PREPARED_LEAVES
    if (mode & 4u) {
        const uint32_t phase = v->ph[2];
        v->ph[2] += v->sub_step;
        /* The shared sine's signed zero crossings are exact. Even with
         * separate binary32 rounding the final positive fraction is >0. */
        y += phase - 1u < UINT32_C(0x7fffffff) ? P(SUBV) : -P(SUBV);
    } else
#endif
    {
    float sub = VOICE_SINE(v->ph[2]);
    v->ph[2] += v->sub_step;
#if DNBOX_DIAG_STEADY_VOICE
#if DNBOX_DIAG_PREPARED_MAC
    if (prepared)
        y = fm_mac_add(y, sub * v->vamp * P(SUBV), 3.0f);
    else
#endif
#if S1_GENERIC_MORPH_CACHE
    y += (mode & 4u) ?
#else
    y += !prepared && P(SUBSQ) != 0.0f ?
#endif
 (sub > 0.0f ? P(SUBV) : -P(SUBV)) : sub * v->vamp * P(SUBV) * 3.0f;
    }
    if (prepared || P(FMV) != 0.0f) {
#else
    y += P(SUBSQ) != 0.0f ? (sub > 0.0f ? P(SUBV) : -P(SUBV)) : sub * v->vamp * P(SUBV) * 3.0f;
    }
    if (P(FMV) != 0.0f) {
#endif
        S1C_STEADY_FENCE(y);
        S1C_EDGE_FENCE(y);
        /* At zero modulation index the two oscillators advance by the same
         * step. This includes FM patches that still mix the carrier. */
        uint32_t carrier_step = v->fm_step;
        if (!(v->kidx == 0.0f && v->kff > 0.0f && v->kff <= 0.5f * s->sr)) {
            float mod = VOICE_SINE(v->mph) * v->kff;
#if DNBOX_DIAG_PREPARED_MAC && DNBOX_DIAG_STEADY_VOICE
            float dt = (prepared ? fm_mac_add(v->kff, mod, v->kidx) : v->kff + mod * v->kidx) / s->sr;
#else
            float dt = (v->kff + mod * v->kidx) / s->sr;
#endif
#if DNBOX_DIAG_PREPARED_LEAVES
            carrier_step = prepared ? prepared_phase_inc(dt) : ph_inc(dt);
#else
            carrier_step = ph_inc(dt);
#endif
        }
        v->mph += v->fm_step;
        float carrier = VOICE_SINE(v->cph) * v->vamp;
#if DNBOX_DIAG_PREPARED_MAC && DNBOX_DIAG_STEADY_VOICE
        if (prepared) y = fm_mac_add(y, carrier, P(FMV));
        else
#endif
            y += carrier * P(FMV);
        v->cph += carrier_step;
    }
#undef VOICE_SINE
    S1C_STEADY_FENCE(y);
#if DNBOX_DIAG_STEADY_VOICE
    if (prepared || P(NOISEV) != 0.0f) {
        s->rnd = noise_next(s->rnd);
        float level = prepared ? 1.0f : VLFO10(LNOISE);
        float noise = ((float)(int32_t)s->rnd * (1.0f / 2147483648.0f)) * v->vamp;
#if DNBOX_DIAG_PREPARED_MAC
        if (prepared) y = fm_mac_add(y, noise, P(NOISEV));
        else
#endif
            y += noise * P(NOISEV) * level;
    }
#else
    if (P(NOISEV) != 0.0f) {
        s->rnd = noise_next(s->rnd);
        y += ((float)(int32_t)s->rnd * (1.0f / 2147483648.0f)) * v->vamp * P(NOISEV) * VLFO10(LNOISE);
    }
#endif
    y *= v->amp * v->kkey;
    S1C_STEADY_FENCE(y);
    float fo;
#if DNBOX_DIAG_LOWCUT_KERNEL
    if (!steady_edge && prepared && v->folded_pole > 0.0f && s->prepared_voice.active == 2)
        fo = prepared_ladder_fold(v->lp, y, v->folded_pole, v->kfb);
    else
#endif
#if DNBOX_DIAG_INLINE_PREPARED_LADDER && DNBOX_DIAG_STEADY_VOICE && !DNBOX_DIAG_LOWCUT_KERNEL
    if (prepared) fo = s1u_ladder_inline(v->lp, y, v->kA, v->kfb);
    else
#endif
#if DNBOX_DIAG_S1_STEADY_EDGE
    if (steady_edge) fo = s1u_ladder_inline(v->lp, y, v->kA, v->kfb);
    else
#endif
#if DNBOX_DIAG_STEADY_VOICE
    if (ft == 0) fo = prepared ? ladder(v->lp, y, v->kA, v->kfb)
                               : s1u_ladder_inline(v->lp, y, v->kA, v->kfb);   /* s1u_ladder's body */
#else
    if (ft == 0) fo = ladder(v->lp, y, v->kA, v->kfb);
#endif
    else if (ft == 2) fo = hp2(v->bq, y, v->ka1, v->ka4, v->ka5);
    else {
        float t = y - v->ka4 * v->bq[0] - v->ka5 * v->bq[1];
        fo = t * v->ka1 - v->ka1 * v->bq[1];
        v->bq[1] = v->bq[0]; v->bq[0] = t;
    }
    return fm_mac_add(y, P(FMIX), fo - y);
}
#if DNBOX_DIAG_STEADY_VOICE
#define voice_run_kernel(s, v, prepared) voice_run_kernel_mode(s, v, prepared, 0)
#if DNBOX_DIAG_LOWCUT_KERNEL
#ifdef X0X_HOST
volatile uint32_t s1c_half_frames;
#endif

static __attribute__((noinline, minsize)) float voice_run_prepared_edge(s1c *s, s1c_voice *v)
{
    return voice_run_kernel(s, v, 1);
}

#if DNBOX_DIAG_S1_STEADY_EDGE
#ifdef X0X_HOST
static unsigned s1c_steady_edge_frames;
#endif

#if DNBOX_DIAG_NATIVE_BLE
static __attribute__((noinline, section(".text.voice_run_prepared_steady_edge"))) float voice_run_prepared_steady_edge(s1c *s, s1c_voice *v)
#else
static __attribute__((noinline)) float voice_run_prepared_steady_edge(s1c *s, s1c_voice *v)
#endif
{
#ifdef X0X_HOST
    __atomic_fetch_add(&s1c_steady_edge_frames, 1u, __ATOMIC_RELAXED);
#endif
    return voice_run_kernel_mode(s, v, 1, 1);
}
#endif

#if DNBOX_DIAG_S1_PREPARED_BLOCK_SHARE
#if !DNBOX_DIAG_S1_PREPARED_BLOCK || !DNBOX_S1_WORK_SPLIT || !DNBOX_S1_PREFILL_LOWER || !DNBOX_S1_COMMIT_TILE
#error "Shared prepared rendering requires the serial prepared block"
#endif
typedef struct { uint32_t mul, add; } s1c_noise_jump;
static uint32_t voice_run_prepared_block(const s1c *s, s1c_voice *v, float *samples,
                                        unsigned count, uint32_t predecessor, s1c_noise_jump stride);

/* Both entries move together in the guarded island. A direct relative call
 * therefore reaches the block in SRAM, or in XIP when the guard is disabled. */
static __attribute__((noinline)) float voice_run_prepared(s1c *s, s1c_voice *v)
{
#ifdef X0X_HOST
    __atomic_fetch_add(&s1c_half_frames, 1u, __ATOMIC_RELAXED);
#endif
    float sample;
    const s1c_noise_jump one = {S1C_NOISE_MUL, noise_next(0)};
    s->rnd = voice_run_prepared_block(s, v, &sample, 1u, s->rnd, one);
    return sample;
}
#else
static __attribute__((noinline)) float voice_run_prepared(s1c *s, s1c_voice *v)
{
#ifdef X0X_HOST
    __atomic_fetch_add(&s1c_half_frames, 1u, __ATOMIC_RELAXED);
#endif
    --v->kc;
    v->amp = v->ea.y = fm_mac_add(v->amp_drive, v->ea.a, v->ea.y);
    v->fenv = v->ef.y = fm_mac_add(v->filter_drive, v->ef.a, v->ef.y);

    const uint32_t p0 = v->ph[0], p1 = v->ph[1];
    v->ph[0] = p0 + v->osc_step[0];
    v->ph[1] = p1 + v->osc_step[1];
    const float t0 = (float)p0 * 0x1p-32f, t1 = (float)p1 * 0x1p-32f;
    float mix = s->prepared_voice.osc_offset;
    const float pulse0 = s->prepared_voice.pulse_gain[0];
    const float pulse1 = s->prepared_voice.pulse_gain[1];
    mix += t0 < 0.125f ? -pulse0 : pulse0;
    mix += t1 < 0.125f ? -pulse1 : pulse1;
    mix = fm_mac_add(mix, s->prepared_voice.osc_gain[0], t0);
    mix = fm_mac_add(mix, s->prepared_voice.osc_gain[1], t1);
    S1C_STAGE_FENCE(mix);
    mix = fm_mac_add(mix, s->prepared_voice.sub_gain, s1u_sin_inline(v->ph[2]));
    v->ph[2] += v->sub_step;

    S1C_STAGE_FENCE(mix);
    float mod = s1u_sin_inline(v->mph) * v->kff;
    float dt = fm_mac_add(v->kff, mod, v->kidx) / 44100.0f;
    dt = prepared_fold_wrap(dt);
    v->mph += v->fm_step;
    mix = fm_mac_add(mix, P(FMV), s1u_sin_inline(v->cph));
    v->cph += v->kidx == 0.0f ? v->fm_step : ph_inc_bounded(dt);

    s->rnd = noise_next(s->rnd);
    mix = fm_mac_add(mix, P(NOISEV), (float)(int32_t)s->rnd * 0x1p-31f);
    const float dry = (mix * v->vamp) * v->amp;
    const float filtered = prepared_ladder_fold(v->lp, dry, v->folded_pole, v->kfb);
    return fm_mac_add(dry, P(FMIX), filtered - dry);
}
#endif
#else
static __attribute__((noinline)) float voice_run_prepared(s1c *s, s1c_voice *v)
{
    return voice_run_kernel(s, v, 1);
}
#endif

#if DNBOX_DIAG_S1_INLINE_DISPATCH
static __attribute__((noinline)) S1_GENERIC_CODE(voice_run_generic) float voice_run_generic(s1c *s, s1c_voice *v
#if DNBOX_DIAG_S1_SAMPLE_GROUP
        , int grouped, float sum
#endif
)
{
#if DNBOX_DIAG_S1_SAMPLE_GROUP
    /* The nongrouped path returns the original raw voice term. The
     * grouped path traverses the existing serial slot order for one frame.
     * Keep one native generic kernel, not a duplicated pair body. */
    const s1c_voice *end = v + (grouped ? S1C_VOICES : 1u);
    for (; v < end; ++v) {
        if (grouped && (v->root == -1 || !v->stage)) continue;
        const float term = voice_run_kernel(s, v, 0);
        if (!grouped) return term;
        sum += term;
    }
    return sum;
#else
    return voice_run_kernel(s, v, 0);
#endif
}

/* Keep the generic state machine's register frame off prepared calls. */
static inline __attribute__((always_inline)) float voice_run_kr(s1c *s, s1c_voice *v)
#else
static float voice_run_kr(s1c *s, s1c_voice *v)
#endif
{
    if (s->prepared_voice.active) {
#if DNBOX_DIAG_LOWCUT_KERNEL
#if DNBOX_DIAG_S1_STEADY_EDGE
        if (s->prepared_voice.active != 2 || v->kc <= 1 || v->fold_stage != v->stage)
            return FM1_RENDER_ENTRY(voice_run_prepared_edge)(s, v);
        if (v->folded_pole <= 0.0f)
            return FM1_RENDER_ENTRY(voice_run_prepared_steady_edge)(s, v);
#else
        if (s->prepared_voice.active != 2 || v->kc <= 1 || v->fold_stage != v->stage || v->folded_pole <= 0.0f)
            return FM1_RENDER_ENTRY(voice_run_prepared_edge)(s, v);
#endif
#endif
#ifdef __PI32V2__
        extern uintptr_t s1_hot_delta;
        typedef float (*prepared_voice_fn)(s1c *, s1c_voice *);
        prepared_voice_fn run = (prepared_voice_fn)((uintptr_t)voice_run_prepared + s1_hot_delta);
        return run(s, v);
#else
        return voice_run_prepared(s, v);
#endif
    }
#if DNBOX_DIAG_S1_INLINE_DISPATCH
    return S1_GENERIC_ENTRY(voice_run_generic)(s, v
#if DNBOX_DIAG_S1_SAMPLE_GROUP
        , 0, 0.0f
#endif
    );
#else
    return voice_run_kernel(s, v, 0);
#endif
}
#endif
#define voice_run voice_run_kr
#if DNBOX_DIAG_S1_PLANNED_SERIAL || DNBOX_DIAG_S1_DYNAMIC_SERIAL
#if !(DNBOX_DIAG_S1_STEADY_EDGE && DNBOX_S1_WORK_SPLIT && DNBOX_S1_PREFILL_LOWER && DNBOX_S1_COMMIT_TILE)
#error "The planned serial dispatcher requires prepared voices and committed split"
#endif

enum { S1C_PLAN_EDGE = 1, S1C_PLAN_MARKED = 2, S1C_PLAN_DYNAMIC_EDGE = 3 };

/* Prepared spans have no sequencer events or mono-mode changes. Stage
 * persists through both voice kernels and committed checkpoints. The dynamic
 * plan reads fold_stage at each sample so late admission remains visible. */
static __attribute__((noinline, minsize)) uint32_t prepared_serial_plan(const s1c *s)
{
    if (!s->prepared_voice.active) return 0;
    uint32_t plan = 0;
    for (unsigned i = 0; i < S1C_VOICES; ++i) {
        const s1c_voice *v = &s->v[i];
        if (v->root < 0 || !v->stage) continue;
#if DNBOX_DIAG_S1_DYNAMIC_SERIAL
        const unsigned route = s->prepared_voice.active == 2 ? v->stage : S1C_PLAN_DYNAMIC_EDGE;
#else
        const unsigned route = s->prepared_voice.active == 2 && v->fold_stage == v->stage ?
                               S1C_PLAN_MARKED : S1C_PLAN_EDGE;
#endif
        plan |= (uint32_t)route << (2 * i);
    }
    return plan;
}

static __attribute__((noinline)) S1_SETUP_CODE(render_serial_plan)
float render_serial_plan(s1c *s, s1c_voice *v, uint32_t plan, float y)
{
    for (; plan; plan >>= 2, ++v) {
        unsigned route = plan & 3u;
        if (!route) continue;
#if DNBOX_DIAG_S1_DYNAMIC_SERIAL
        if (route != S1C_PLAN_DYNAMIC_EDGE && v->kc > 1 && v->fold_stage == route)
#else
        if (route == S1C_PLAN_MARKED && v->kc > 1)
#endif
        {
            if (v->folded_pole <= 0.0f)
                y += voice_run_prepared_steady_edge(s, v);
            else
                y += voice_run_prepared(s, v);
        }
        else
            y += voice_run_prepared_edge(s, v);
    }
    return y;
}
#endif

#endif
/* ---- FX ---- */
typedef s1u_cc s1c_cc;
#define comp_coef S1_SETUP_ENTRY(s1u_comp_coef)
#if S1C_FAST
#define comp(st, x, k) FM1_RENDER_ENTRY(s1u_comp)(st, x, k, cu)   /* gain law at quarter rate */
#else
#define comp(st, x, k) FM1_RENDER_ENTRY(s1u_comp)(st, x, k, 1)
#endif
#if !S1C_BUSFX
#ifdef S1C_OPT_A
#ifndef S1C_DLB
#define S1C_DLB 2.0f
#endif
/* option A storage formats, simulated on the host: 8-bit float (1/4/3) delay, 16-bit float reverb */
static float q8(float x)
{
    s1c_fb b; b.f = x;
    uint32_t a = (b.u & 0x7FFFFFFFu) + 0x80000u, e = a >> 23;   /* keep 3 mantissa bits */
    if (e < 127 - 14) return 0.0f;
    if (e > 127 + 2) a = (127u + 2u) << 23 | 0x700000u;
    b.u = (b.u & 0x80000000u) | (a & 0xFFF00000u);
    return b.f;
}
#ifdef S1C_DL8
#define DL_Q(x) q8(x)
#else
#define DL_Q(x) h16_get(h16_put(x))
#endif
#define RV_Q(x) h16_get(h16_put(x))
#else
#define DL_Q(x) (x)
#define RV_Q(x) (x)
#endif
static float dl_read(const s1c_dline *d, float del) /* del in line samples, linear interpolation */
{
    float pos = (float)d->w - del;
    while (pos < 0.0f) pos += (float)d->len;
    int i = (int)pos; float f = pos - (float)i;
    int j = i + 1 == d->len ? 0 : i + 1;
    return (float)d->buf[i] * (1.0f / 2048.0f) * (1.0f - f) + (float)d->buf[j] * (1.0f / 2048.0f) * f;
}
#ifdef S1C_ADPCM
int s1c_dlfmt = 1;               /* host sim: 0 = 16-bit float, 1 = IMA ADPCM, 2 = 8-bit block float (16) */
static const float s1c_dlbytes[3] = {2.0f, 0.547f, 1.0625f};
/* IMA ADPCM, 4 bits per sample, one encoder per line; the device decoder reads the same
 * reconstruction sequentially from 64-sample keyframed blocks, so the host stores it directly. */
static const int16_t ima_step[89] = {7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,
 143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,
 2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,
 20350,22385,24623,27086,29794,32767};
static const int8_t ima_idx[8] = {-1,-1,-1,-1,2,4,6,8};
static float adpcm_q(s1c_dline *d, float x)
{
    float v = x * 2048.0f; int s = v > 32767.0f ? 32767 : v < -32768.0f ? -32768 : (int)v;
    int step = ima_step[d->ai], diff = s - d->ap, code = 0, dq = step >> 3;
    if (diff < 0) { code = 8; diff = -diff; }
    if (diff >= step) { code |= 4; diff -= step; dq += step; }
    if (diff >= step >> 1) { code |= 2; diff -= step >> 1; dq += step >> 1; }
    if (diff >= step >> 2) { code |= 1; dq += step >> 2; }
    d->ap += code & 8 ? -dq : dq;
    if (d->ap > 32767) d->ap = 32767; else if (d->ap < -32768) d->ap = -32768;
    d->ai += ima_idx[code & 7]; if (d->ai < 0) d->ai = 0; else if (d->ai > 88) d->ai = 88;
    return (float)d->ap * (1.0f / 2048.0f);
}
static float dl_store(s1c_dline *d, float x)
{
    if (s1c_dlfmt == 1) return adpcm_q(d, x);
    if (s1c_dlfmt == 0) return h16_get(h16_put(x));
    /* block float: when a 16-sample block completes, requantise it to 8-bit mantissas of its peak */
    if (++d->bn == 16) {
        int i, j = d->w; float pk = fabsf(x);
        for (i = 1; i < 16; i++) { j = j ? j - 1 : d->len - 1; float a = fabsf((float)d->buf[j] * (1.0f / 2048.0f)); if (a > pk) pk = a; }
        d->bn = 0;
        if (pk > 0.0f) {
            float sc = exp2f(__builtin_ceilf(log2f(pk))) / 127.0f; j = d->w;
            for (i = 1; i < 16; i++) { j = j ? j - 1 : d->len - 1; d->buf[j] = (S1C_SAMPLE)(__builtin_roundf((float)d->buf[j] * (1.0f / 2048.0f) / sc) * sc * 2048.0f); }
            x = __builtin_roundf(x / sc) * sc;
        }
    }
    return x;
}
#endif
static float dl_tick(s1c_dline *d, float in, float del, float fb)
{
#ifdef S1C_ADPCM
    float v = dl_store(d, in + d->prev * fb) * 2048.0f;
#else
    float v = DL_Q(in + d->prev * fb) * 2048.0f;
#endif
    d->buf[d->w] = (S1C_SAMPLE)(v > 32767.0f ? 32767.0f : v < -32768.0f ? -32768.0f : v);
    float o = dl_read(d, del);
    if (++d->w == d->len) d->w = 0;
    d->prev = o;
    return o;
}
/* decimated lines: the feedback tap stays at the true period; the output tap is read
 * earlier by the decimation latency (box input + linear output = 1.5 ticks - 0.5 samples) */
static float dl_tick_c(s1c_dline *d, float in, float del, float fb, float c)
{
#ifdef S1C_ADPCM
    float v = dl_store(d, in + d->prev * fb) * 2048.0f;
#else
    float v = DL_Q(in + d->prev * fb) * 2048.0f;
#endif
    d->buf[d->w] = (S1C_SAMPLE)(v > 32767.0f ? 32767.0f : v < -32768.0f ? -32768.0f : v);
    d->prev = dl_read(d, del);
    float o = dl_read(d, del - c > 0.0f ? del - c : 0.0f);
    if (++d->w == d->len) d->w = 0;
    return o;
}

#if S1C_EXT && S1C_DL_H16
/* Device memory model (smallest): exact-size half-float lines carved from a caller-owned pool. */
static inline __attribute__((always_inline)) float xl_read(const s1c_dline *d, float del)
{
    float pos = (float)d->w - del;
    const float len = (float)d->len;
    /* Live edits can put a tap many turns behind the retained line. All
     * integers up to 2^24 convert exactly, and subtracting the whole turns
     * preserves the fractional position used for interpolation. */
    if (pos < -len && pos >= -0x1p24f) {
        const unsigned whole = (unsigned)-pos;
        const unsigned line = (unsigned)d->len;
        const unsigned turns = line == 16u ? whole & ~15u : (whole / line) * line;
        pos += (float)turns;
    }
    while (pos < 0.0f) pos += len;
    int i = (int)pos; float f = pos - (float)i;
    int j = i + 1 == d->len ? 0 : i + 1;
    const uint16_t *b = (const uint16_t *)d->buf;
    return s1u_h16_get(b[i]) * (1.0f - f) + s1u_h16_get(b[j]) * f;
}
static S1_SETUP_CODE(xl_tick) float xl_tick(s1c_dline *d, float in, float del, float fb)
{
    ((uint16_t *)d->buf)[d->w] = s1u_h16_put(in + d->prev * fb);
    float o = xl_read(d, del);
    if (++d->w == d->len) d->w = 0;
    d->prev = o;
    return o;
}
#define DL_TICK(d, in, del, fb) S1_SETUP_ENTRY(xl_tick)(d, in, del, fb)
#elif S1C_EXT
/* Device memory model: exact-size lines carved from a caller-owned pool. h16 lines keep the host's
 * 16-bit fixed storage; 8-bit block-float lines keep a mantissa per sample and an exponent per 16
 * writes, the block being written stays full precision in stg (same values the host sim produces). */
static float xl_smp(const s1c_dline *d, int i, int fmt)
{
    if (fmt != 2) return (float)d->buf[i];
    int b = i >> 4;
    if (b == (d->w >> 4) && (i & 15) < d->bn) return (float)d->stg[i & 15];
    int e = d->ex[b];
    if (e == -128) return 0.0f;
    float v = (float)d->m[i] * (exp2f((float)e) / 127.0f) * 2048.0f;
    return (float)(int16_t)(v > 32767.0f ? 32767.0f : v < -32768.0f ? -32768.0f : v);
}
static float xl_read(const s1c_dline *d, float del, int fmt)
{
    float pos = (float)d->w - del;
    while (pos < 0.0f) pos += (float)d->len;
    int i = (int)pos; float f = pos - (float)i;
    int j = i + 1 == d->len ? 0 : i + 1;
    return xl_smp(d, i, fmt) * (1.0f / 2048.0f) * (1.0f - f) + xl_smp(d, j, fmt) * (1.0f / 2048.0f) * f;
}
static float xl_tick(s1c_dline *d, float in, float del, float fb, int fmt)
{
    float x = in + d->prev * fb;
    if (fmt == 2) {
        int p = d->w;
        if (++d->bn == 16) {
            int base = p & ~15, i; float pk = fabsf(x);
            for (i = 0; i < 15; i++) { float a = fabsf((float)d->stg[i] * (1.0f / 2048.0f)); if (a > pk) pk = a; }
            d->bn = 0;
            if (pk > 0.0f) {
                float e = __builtin_ceilf(log2f(pk)), sc = exp2f(e) / 127.0f;
                for (i = 0; i < 15; i++) d->m[base + i] = (int8_t)__builtin_roundf((float)d->stg[i] * (1.0f / 2048.0f) / sc);
                d->m[p] = (int8_t)__builtin_roundf(x / sc);
                d->ex[base >> 4] = (int8_t)e;
            } else {
                for (i = 0; i < 16; i++) d->m[base + i] = 0;
                d->ex[base >> 4] = -128;
            }
        } else {
            float v = x * 2048.0f;
            d->stg[d->bn - 1] = (int16_t)(v > 32767.0f ? 32767.0f : v < -32768.0f ? -32768.0f : v);
        }
    } else {
        float v = h16_get(h16_put(x)) * 2048.0f;
        d->buf[d->w] = (int16_t)(v > 32767.0f ? 32767.0f : v < -32768.0f ? -32768.0f : v);
    }
    float o = xl_read(d, del, fmt);
    if (++d->w == d->len) d->w = 0;
    d->prev = o;
    return o;
}
#define DL_TICK(d, in, del, fb) xl_tick(d, in, del, fb, s->dfmt)
#else
#define DL_TICK(d, in, del, fb) dl_tick(d, in, del, fb)
#endif
#if !S1C_RVB
static void reverb(s1c *s, float il, float ir, float *ol, float *or_)
{
    float fbk = P(RVFB), jp = 0.0f, al = 0.0f, ar = 0.0f;
    int n;
    for (n = 0; n < 8; n++) jp += s->rv_fs[n];
    jp *= 0.25f;
    S1C_SAMPLE *b = s->rv;
    for (n = 0; n < 8; n++) {
        int len = s->rv_len[n], w = s->rv_w[n];
        float x = ((n & 1) ? jp + ir : jp + il) - s->rv_fs[n];
        float v = x * 4096.0f;
        b[w] = (S1C_SAMPLE)(v > 32767.0f ? 32767.0f : v < -32768.0f ? -32768.0f : v);
        if (++w == len) w = 0;
        s->rv_w[n] = w;
        /* fractional read behind the write head, linear interpolation */
        float rp = (float)w - s->rv_del[n];
        if (rp < 0.0f) rp += (float)len;
        int i0 = (int)rp; float fr = rp - (float)i0;
        int i1 = i0 + 1 == len ? 0 : i0 + 1;
        float rd = ((float)b[i0] + fr * (float)(b[i1] - b[i0])) * (1.0f / 4096.0f);
        s->rv_del[n] += s->rv_inc[n];
        if (--s->rv_cnt[n] <= 0) rv_next(s, n);
        /* shorter lines: same decay per second (gain ^ (1/scale)), same damping per second */
        float g = s->rv_g * rd;
        float y = (s->rv_fs[n] - g) * s->rv_damp + g;
        s->rv_fs[n] = y;
        if (n & 1) ar += y; else al += y;
        b += len;
    }
    (void)fbk;
    *ol = al * 0.35f; *or_ = ar * 0.35f;
}
#endif

#endif
#if S1C_RVB
/* Option B reverb: 4-line feedback delay network in 16-bit floats (about 7 KB at 48 kHz).
 * Decay per second and HF loss per second follow the original 8-line network's feedback and
 * damping; output gain, decay scale and colour are fitted per program. */
static const uint16_t rvb_len48[4] = {RVB_L0, RVB_L1, RVB_L2, RVB_L3};
#ifndef S1C_RVB_BFP
#error "S1C_RVB uses the s1u 8-bit block-float reverb (define S1C_RVB_BFP)"
#endif
static const uint16_t rva_off[5] = {0, S1C_RVA(RVB_L0), S1C_RVA(RVB_L0) + S1C_RVA(RVB_L1),
    S1C_RVA(RVB_L0) + S1C_RVA(RVB_L1) + S1C_RVA(RVB_L2), S1C_RVA_WORDS};
float s1c_rvb_fit[3] = {1.0f, 1.0f, 1.0f};   /* host tools: fit applied at s1c_init */
#define FITV(s) ((s)->rv.fit)
#if DNBOX_DIAG_S1_ROOM_COMMITTED
#define rvb_compact(s, il, ir, ol, or_) s1u_rvb_run(&(s)->rv, (s)->t[RVFB], il, ir, ol, or_, (s)->sr / (float)S1C_RVB_DEC, room_committed_only)
#else
#define rvb_compact(s, il, ir, ol, or_) s1u_rvb_run(&(s)->rv, (s)->t[RVFB], il, ir, ol, or_, (s)->sr / (float)S1C_RVB_DEC)
#endif
#endif
static void param_dirty(s1c *s)
{
#if S1C_BUSFX || S1C_RVB
    (void)s;
#else
    float fb = P(RVFB);
    s->rv_g = fb > 0.0f ? powf(fb, 1.0f / (float)S1C_RV_SCALE) : 0.0f;
#endif
}

#if S1C_LIVE_DELAY
static int dly_value_valid(unsigned id, float v)
{
    if (id == DLT) return v >= 16.0f / 44100.0f && v <= 2.5f;   /* frontend range */
    return v >= 0.0f && v <= (id == DLFB ? 0.9f : 1.0f);
}
#endif

static float pitch_scale(const s1c *s)
{
    float bend = s->t[PB] - 8192.0f;
    float semitones = bend < 0.0f ? bend * s->t[PBMIN] * (-1.0f / 8192.0f)
                                 : bend * s->t[PBMAX] * (1.0f / 8191.0f);
    return s->t[DETM] * exp2f(semitones * (1.0f / 12.0f));
}

void s1c_set(s1c *s, unsigned id, float v)
{
    if (id >= 150 || id == PITCH_SCALE) return;
#if S1C_LIVE_DELAY
    if (id >= DLON && id <= DLMIX) {
        if (!dly_value_valid(id, v)) return;
        if (s->ddec <= 0 && s->t[id] != v) {
            /* Repair each invalid target even when an earlier edit in this
             * block has already requested a new partition. */
            if (!dly_value_valid(id, s->t[id])) {
#if S1C_CSM
                if (s1c_smap[id] >= 0) s->c[s1c_smap[id]] = 0.0f;
#else
                s->c[id] = 0.0f;
#endif
            }
            s->ddec = 0;
        }
    }
    if ((id == DLT || id == DLON || id == PANA || id == PHMIX) && s->t[id] != v) {
        s->dly_dirty = s->ddec > 0;
        s->dly_wait = 0;
    }
#endif
    if (id == A4 && v != s->t[A4]) {
        if (!(v > 0.0f)) return;
        float ratio = v / s->t[A4];
        s->monof *= ratio;
        s->monos *= ratio;
        for (unsigned i = 0; i < S1C_VOICES; ++i) {
            s->v[i].freq *= ratio;
#if S1C_KR > 1
            s->v[i].kc = 0;
#endif
        }
    }
    s->t[id] = v;
#if !S1C_CSM
    if (!smoothed(id)) s->c[id] = v;
#endif
    if (id == DETM || (id >= PB && id <= PBMAX)) {
        const float previous = s->t[PITCH_SCALE];
        s->t[PITCH_SCALE] = pitch_scale(s);
        /* Bend takes effect at the next voice update. The detune control keeps its glide. */
        if (id != DETM && previous > 0.0f)
            s->c[S1C_PITCH_CURRENT] *= s->t[PITCH_SCALE] / previous;
    }
    if (id == PORT) s->port_c2 = exp2f(-1.0f / (s->sr * v));   /* 0.5^(1 / (sr v)) */
}
void s1c_init(s1c *s, float sr, const float init[150])
{
#if DNBOX_DIAG_S1_SINE_RAM
    s1u_sin_init();
#endif
    int i;
#if !S1C_BUSFX
    int n, off = 0;
#endif
    memset(s, 0, sizeof *s);
#if S1C_FAST
    s1c_nsm = 0; for (i = 0; i < 150; i++) if (smoothed((unsigned)i)) s1c_sm[s1c_nsm++] = (uint8_t)i;
#endif
    s->sr = sr; s->rnd = 0x1234567u;
#if S1C_CSM
    for (i = 0; i < 150; i++) s->t[i] = init ? init[i] : 0.0f;   /* NULL: the caller sets every target */
#else
    for (i = 0; i < 150; i++) { s->t[i] = init[i]; s->c[i] = smoothed((unsigned)i) ? 0.0f : init[i]; }
#endif
    if (!init) s->t[PB] = 8192.0f;
    if (!(s->t[A4] > 0.0f)) s->t[A4] = 440.0f;
    s->t[PITCH_SCALE] = pitch_scale(s);
    s->port_c2 = init ? powf(0.5f, 1.0f / (sr * init[PORT])) : 0.0f;
    for (i = 0; i < S1C_VOICES; i++) s->v[i].root = -1;
#if !S1C_BUSFX
#if S1C_EXT
    s->dfmt = s1c_dlfmt == 1 ? 2 : s1c_dlfmt;      /* device lines: h16 or 8-bit block float */
#else
    for (i = 0; i < 4; i++) { s->dl[i].buf = s->dbuf[i]; s->dl[i].len = S1C_DLY_LEN; }
#endif
#ifdef S1C_OPT_A
    s->ddec = 0;
#else
    s->ddec = 1;
#endif
#if !S1C_RVB
    for (n = 0; n < 8; n++) {
        s->rv_len[n] = (int32_t)(((float)rv_len44[n] / 44100.0f + rv_dev[n] * 1.125f) * sr / (S1C_RV_SCALE * S1C_RV_DEC)) + 4;
        off += s->rv_len[n];
        s->rv_seed[n] = rv_seed0[n];
        s->rv_del[n] = rv_target(s, n);
        rv_next(s, n);
    }
    (void)off;
    float d = 2.0f - cosf(3.14159265f), damp = d - sqrtf(d * d - 1.0f);
    s->rv_damp = powf(damp, 1.0f / (float)S1C_RV_SCALE);
#else
    (void)n; (void)off;
#endif
#endif
#if S1C_RVB
    s1u_rvb_init(&s->rv, rvb_len48, rva_off, sr);
    memcpy(s->rv.fit, s1c_rvb_fit, sizeof s->rv.fit);
#endif
#if S1C_KR > 1
#endif
    s->mono_prev = 0;
    s->lfo_c2 = powf(0.5f, 1.0f / (0.0053125f * sr));
    s->monof = 261.625579833984375f * (s->t[A4] / 440.0f);   /* middle C before any note */
#if WAP_L0
    { static const int16_t wap_len[3] = {WAP_L0, WAP_L1, WAP_L2}; s->wid.len = wap_len; }
#endif
    s->wlen = (int32_t)(0.05f * sr);
    if (s->wlen > S1C_WIDEN_MAX) s->wlen = S1C_WIDEN_MAX;
}

#if S1C_EXT
#define ENV_PUT(q, i, v) (s->env[(q) * s->e_cap + (i)] = h16_put(v))
#define ENV_GET(q, i) h16_get(s->env[(q) * s->e_cap + (i)])
#ifndef S1C_EXT_EB
#define S1C_EXT_EB 16
#endif
#if !S1C_LIVE_DELAY
/* Carve the delay lines and HF envelope rings from the pool: the lowest decimation whose exact line
 * lengths (2T, 2T unless mono, T; +3, block-aligned) and rings fit. Clears every line. */
static void dly_partition(s1c *s)
{
#if S1C_DL_H16
    const int fmt = 0; int nl, dd, i;
#else
    int fmt = s->dfmt, nl, dd, i;
#endif
    float dt = s->t[DLT] > P(DLT) ? s->t[DLT] : P(DLT);
    float Tt = dt * s->sr * s->t[DLON];
    s->dmono = s->t[PANA] == 0.0f && s->t[PHMIX] == 0.0f;
    nl = s->dmono ? 2 : 3;
    for (dd = 1; dd < 4096; dd++) {
        float T = Tt / (float)dd;
        int la = ((int)(2.0f * T) + 3 + 15) & ~15, lc = ((int)T + 3 + 15) & ~15;
#if S1C_HFR
        int el = (int)(2.0f * T) / S1C_EXT_EB + 6;
#else
        int el = 0;
#endif
        int samples = la * (nl - 1) + lc;
        int bytes = (fmt == 2 ? samples + samples / 16 : 2 * samples) + 3 * el * 2;
        if (bytes <= s->pool_bytes || dd == 4095) {
            uint8_t *p = s->pool; int lens[4] = {la, nl == 3 ? la : 0, 0, lc};
            memset(s->pool, 0, (size_t)s->pool_bytes);
#if S1C_HFR
            s->env = (uint16_t *)p; s->e_cap = el; s->e_len = el; p += 3 * el * 2;
#endif
            for (i = 0; i < 4; i++) {
                s1c_dline *d = &s->dl[i];
                memset(d, 0, sizeof *d);
                d->len = lens[i] ? lens[i] : 16;
                if (!lens[i]) continue;
                if (fmt == 2) { d->m = (int8_t *)p; p += lens[i]; d->ex = (int8_t *)p; p += lens[i] / 16; }
                else { d->buf = (int16_t *)(void *)p; p += 2 * lens[i]; }
            }
            break;
        }
    }
    s->ddec = dd; s->dk = 0; s->da[0] = s->da[1] = s->d0[0] = s->d0[1] = s->d1[0] = s->d1[1] = 0.0f;
#if S1C_HFR
    s->dd_set = 0; s->e_w = s->e_bn = 0;
    for (i = 0; i < 3; i++) s->e_bacc[i] = s->e_out[i] = 0.0f;
#endif
}
#else
static int dly_length(float ticks)
{
    return ((int)ticks + 3 + 15) & ~15;
}

typedef struct { int stride, long_len, short_len, mono; } s1c_delay_layout;

static int dly_span_valid(float frames)
{
    /* Leaves room for two taps, 16-sample alignment and the stride estimate. */
    return frames >= 0.0f && frames <= 0x1p21f;
}

static X0X_COLD s1c_delay_layout dly_layout(const s1c *s, float frames, int mono, int min_stride)
{
    /* Bound both float-to-int conversions before computing the candidate. */
    if (!s->pool || ((uintptr_t)s->pool & 1u) || s->pool_bytes < 32 * (3 - mono) ||
        !dly_span_valid(frames)) return (s1c_delay_layout){0};
    int stride = (int)((mono ? 6.0f : 10.0f) * frames / (float)s->pool_bytes);
    if (stride < min_stride) stride = min_stride;
    for (; stride <= 4095; ++stride) {
        const float ticks = frames / (float)stride;
        int long_len = dly_length(2.0f * ticks), short_len = dly_length(ticks);
        if (2 * (long_len * (2 - mono) + short_len) <= s->pool_bytes)
            return (s1c_delay_layout){stride, long_len, short_len, mono};
    }
    return (s1c_delay_layout){0};
}

static int dly_fits(const s1c *s, float frames)
{
    return 2.0f * frames < (float)((s->dl[0].len - 1) * s->ddec) &&
           frames < (float)((s->dl[3].len - 1) * s->ddec);
}

/* The packed lines can contain delayed audio even when neither tap currently
 * emits it. A bank is idle only when its history and interpolation are zero. */
static int dly_silent(const s1c *s)
{
    for (unsigned i = 0; i < 2; ++i)
        if (s->da[i] != 0.0f || s->d0[i] != 0.0f || s->d1[i] != 0.0f) return 0;
    for (unsigned i = 0; i < 4; ++i) {
        const s1c_dline *d = &s->dl[i];
        if (!d->buf) continue;
        if (d->prev != 0.0f) return 0;
        for (int j = 0; j < d->len; ++j)
            if (((const uint16_t *)d->buf)[j] & 0x7fffu) return 0;
    }
    return 1;
}

/* Rebuild from newest to oldest with the time of the latest stored word
 * unchanged. Average overlapping source intervals on stride growth so a
 * transient between new sample positions still reaches the delayed signal. */
static X0X_COLD __attribute__((noinline)) void dly_resample(uint16_t *out, int len, int stride, const s1c_dline *old, int old_stride)
{
    const uint16_t *in = (const uint16_t *)old->buf;
    int at = old->w, n = old->len;
    if (stride == old_stride) {
        for (int j = len; j > 0;) {
            if (at == 0) at = old->len;
            out[--j] = n-- > 0 ? in[--at] : 0;
        }
        return;
    }
    const float inverse = 1.0f / (float)stride;
    float value = 0.0f;
    int available = 0;
    for (int j = len; j > 0;) {
        float sum = 0.0f;
        for (int remain = stride; remain > 0;) {
            if (available == 0) {
                if (n-- <= 0) break;
                if (at == 0) at = old->len;
                value = h16_get(in[--at]);
                available = old_stride;
            }
            const int used = available < remain ? available : remain;
            sum += value * (float)used;
            remain -= used;
            available -= used;
        }
        out[--j] = h16_put(sum * inverse);
    }
}

static X0X_COLD __attribute__((noinline)) void dly_move(s1c *s, s1c_delay_layout layout, int grow)
{
    const int old_stride = s->ddec, stride = layout.stride;
    const int lens[4] = {layout.long_len, layout.mono ? 0 : layout.long_len, 0, layout.short_len};
    uint8_t *bank = grow ? s->dly_spare : s->pool;
    uint16_t *next = (uint16_t *)bank + lens[0] + lens[1] + lens[3];
    if (!grow) memset(bank, 0, (size_t)s->pool_bytes);
    /* Move right before left so a new stereo line can read old mono history. */
    for (int i = 3; i >= 0; --i) {
        s1c_dline *d = &s->dl[i];
        if (!lens[i]) {
            d->buf = NULL;
            d->len = 16;
            d->prev = 0.0f;
            continue;
        }
        next -= lens[i];
        const s1c_dline *old = i == 1 && s->dmono ? &s->dl[0] : d;
        if (grow) {
            /* Mono expansion gives both long lines the same old history. */
            if (i == 0 && s->dmono && !layout.mono)
                memcpy(next, s->dl[1].buf, (size_t)lens[i] * sizeof *next);
            else
                dly_resample(next, lens[i], stride, old, old_stride);
        }
        d->prev = grow ? old->prev : 0.0f;
        d->buf = (int16_t *)next;
        d->len = lens[i];
        d->w = 0;
    }
    if (grow && old_stride != stride) {
        if (old_stride == 1) {
            s->d0[0] = s->d1[0] = s->dl[0].prev * (1.0f / S1C_DL_WET);
            s->d0[1] = s->d1[1] = s->dl[3].prev * (1.0f / S1C_DL_WET);
        } else {
            const float phase = (float)s->dk / (float)old_stride;
            for (unsigned i = 0; i < 2; ++i) {
                const float output = s->d0[i] + (s->d1[i] - s->d0[i]) * phase;
                s->d0[i] = s->d1[i] = output;
            }
        }
    }
    if (grow) {
#if DNBOX_DIAG_S1_SHARED_DELAY
        if (s->dly_shared) {
            /* All reads of the old history are complete. Publish the rebuilt
             * lines in the owner arena, before any wet frames or worker copy. */
            size_t bytes = (size_t)(lens[0] + lens[1] + lens[3]) * sizeof *next;
            memcpy(s->pool, bank, bytes);
            for (unsigned i = 0; i < 4; ++i)
                if (lens[i])
                    s->dl[i].buf = (int16_t *)(s->pool + ((uint8_t *)s->dl[i].buf - bank));
        } else
#endif
        {
            s->dly_spare = s->pool;
            s->pool = bank;
        }
    } else {
        s->dk = 0;
        s->da[0] = s->da[1] = s->d0[0] = s->d0[1] = s->d1[0] = s->d1[1] = 0.0f;
    }
    s->dmono = layout.mono;
    s->ddec = stride;
}

static void dly_partition(s1c *s)
{
    const float time = s->t[DLT] > P(DLT) ? s->t[DLT] : P(DLT);
    const int mono = s->t[PANA] == 0.0f && s->t[PHMIX] == 0.0f;
    s->ddec = -1;   /* Unusable pool or targets: bypass until edited or rebound. */
    for (unsigned id = DLON; id <= DLMIX; ++id)
        if (!dly_value_valid(id, s->t[id])) return;
    const float frames = time * s->sr;
    if (!dly_span_valid(frames)) return;
    const s1c_delay_layout layout = dly_layout(s, frames * s->t[DLON], mono, 1);
    if (layout.stride) dly_move(s, layout, 0);
}

static X0X_COLD __attribute__((noinline)) void dly_retime(s1c *s, unsigned frames)
{
    if (!s->dly_spare || s->ddec <= 0) return;
    if (s->t[DLON] == 0.0f && P(DLON) == 0.0f) {
        s->dly_dirty = 0;
        return;
    }
    const float target = s->t[DLT] * s->sr;
    const float current = P(DLT) * s->sr;
    const float span = target > current ? target : current;
    const int mono = s->t[PANA] == 0.0f && s->t[PHMIX] == 0.0f;
    const int grow = !dly_fits(s, span) || (s->dmono && !mono);
    /* When reverting to centered pan during growth, preserve both histories. */
    const s1c_delay_layout layout = grow ? dly_layout(s, span, mono && s->dmono, s->ddec)
                                         : dly_layout(s, target, mono, 1);
    if (!layout.stride) {
        if (grow) s->ddec = -1;
        return;
    }
    if (!grow) {
        if (layout.stride >= s->ddec && mono == s->dmono) {
            s->dly_dirty = 0;
            return;
        }
        /* Check at most once per 128 rendered samples while waiting to
         * recover a smaller stride and the single-channel history. */
        if (s->dly_wait) {
            s->dly_wait = frames < s->dly_wait ? (uint8_t)(s->dly_wait - frames) : 0;
            return;
        }
        s->dly_wait = frames < 128 ? (uint8_t)(128 - frames) : 0;
        if (2.0f * span >= (float)((layout.long_len - 1) * layout.stride) ||
            span >= (float)((layout.short_len - 1) * layout.stride) ||
            (mono && (P(PANA) > 0x1p-24f || P(PHMIX) > 0x1p-24f)) || !dly_silent(s)) return;
    }
    dly_move(s, layout, grow);
    s->dly_dirty = (uint8_t)grow;
}

int s1c_attach_delay_spare(s1c *s, uint16_t spare[S1C_DLY_WORDS])
{
    if (spare) {
        const uintptr_t base = (uintptr_t)s->pool, other = (uintptr_t)spare;
        const uintptr_t gap = base > other ? base - other : other - base;
        if (!base || ((base | other) & 1u) || s->pool_bytes < 96 ||
            (unsigned)s->pool_bytes > S1C_DLY_WORDS * sizeof *spare ||
            gap < (unsigned)s->pool_bytes) return 0;
    }
    s->dly_spare = (uint8_t *)spare;
#if DNBOX_DIAG_S1_SHARED_DELAY
    s->dly_shared = 0;
#endif
    return 1;
}
#if DNBOX_DIAG_S1_SHARED_DELAY
int s1c_attach_delay_scratch(s1c *s, uint16_t scratch[S1C_DLY_WORDS])
{
    if (!s1c_attach_delay_spare(s, scratch)) return 0;
    s->dly_shared = scratch != NULL;
    return 1;
}
#endif
#endif
void s1c_attach(s1c *s, void *rvb, uint16_t *wbuf, uint8_t *pool, int pool_bytes)
{
    s1u_rvb_attach(&s->rv, rvb);
    s->wid.buf = wbuf; s->pool = pool; s->pool_bytes = pool_bytes & ~3;
    memset(wbuf, 0, S1C_WAP_WORDS * 2);
    s->ddec = 0;
#if S1C_LIVE_DELAY
    s->dly_spare = NULL;
    s->dly_dirty = s->dly_wait = 0;
#if DNBOX_DIAG_S1_SHARED_DELAY
    s->dly_shared = 0;
#endif
#endif
}
#else
#define ENV_PUT(q, i, v) (s->env[q][i] = (v))
#define ENV_GET(q, i) s->env[q][i]
#endif

#define DNBOX_S1_ROOM_MONO_INPUT 1
/* Experimental second-core assist for stable polyphonic spans. */
#if DNBOX_S1_WORK_SPLIT && S1C_FAST && S1C_KR > 1 && S1C_CSM && S1C_NO_SEQ
#include "../../app/plat.h"
#if DNBOX_S1_PREFILL_LOWER && DNBOX_S1_COMMIT_TILE && !S1C_HFR
#define S1C_SPLIT_NOISE 1
#else
#define S1C_SPLIT_NOISE 0
#endif
static s1c_split *split_area;
#if DNBOX_S1_LAZY_PEER
static int (*split_claim)(void);
void s1c_split_arm(void *area, unsigned bytes, int (*claim)(void))
{
    split_area = bytes >= sizeof(s1c_split) ? area : 0;
    split_claim = claim;
}
#endif
void s1c_split_enable(void *area, unsigned bytes)
{
    split_area = bytes >= sizeof(s1c_split) ? area : 0;
#if DNBOX_S1_LAZY_PEER
    split_claim = 0;
#endif
}
static int split_lfo_active(const s1c *s)
{
    /* Every voice-local route reads the same two LFOs. The private seed and
     * the retained tile checkpoints already advance both in sample order. */
    return (int)P(LCUT) || (int)P(LRES) || (int)P(LMIX) || (int)P(LDEC) ||
           (int)P(LFM) || (int)P(LDET) || (int)P(LFENV) || (int)P(LPITCH) ||
           (S1C_SPLIT_NOISE && P(NOISEV) != 0.0f && (int)P(LNOISE));
}
#if S1C_SPLIT_NOISE
/* The held slots each draw once per frame. Compose their LCG steps once so
 * a core can skip the other core's draws with one multiply and add. */
#if !DNBOX_DIAG_S1_PREPARED_BLOCK_SHARE
typedef struct { uint32_t mul, add; } s1c_noise_jump;
#endif

static S1_NOKR_LOCAL_INLINE s1c_noise_jump split_noise_jump(const s1c *s, unsigned first, unsigned end)
{
    s1c_noise_jump jump = {1u, 0u};
    for (unsigned j = first; j < end; ++j) {
        if (s->v[j].stage) {
            jump.mul *= S1C_NOISE_MUL;
            jump.add = noise_next(jump.add);
        }
    }
    return jump;
}

static inline S1_NOKR_LOCAL_INLINE uint32_t noise_skip(uint32_t seed, s1c_noise_jump jump)
{
    return seed * jump.mul + jump.add;
}
#endif
#if DNBOX_DIAG_S1_NOKR_DRY_TILE
#if !(DNBOX_S1_PREFILL_LOWER && DNBOX_S1_COMMIT_TILE && DNBOX_S1_LAZY_PEER && S1C_SPLIT_NOISE && DNBOX_DIAG_STEADY_VOICE && DNBOX_DIAG_LOWCUT_KERNEL && DNBOX_DIAG_S1_STEADY_EDGE && DNBOX_DIAG_S1_INLINE_DISPATCH)
#error "Dry tiles require the committed prepared renderer and its scalar fallback"
#endif
#if DNBOX_DIAG_S1_PREPARED_BLOCK || DNBOX_DIAG_S1_QUARTER_CONTINUOUS || S1C_HFR
#error "Dry tiles require the full-rate oscillator and owner-local voice RNG"
#endif
#if defined(__PI32V2__) && !DNBOX_DIAG_S1_SETUP_SRAM
#error "Dry tiles require guarded setup relocation"
#endif
#ifdef X0X_HOST
int s1c_disable_nokr_dry_tile;
unsigned s1c_nokr_dry_frames, s1c_nokr_steady_frames, s1c_nokr_edge_frames;
#endif

/* A non-control folded sample does not read the LFO state. Keep each
 * independent recurrence in its own smaller register frame. */
static __attribute__((noinline)) S1_SETUP_CODE(nokr_dry_voice)
uint32_t nokr_dry_voice(const s1c *restrict s, s1c_voice *restrict v,
                        float *restrict sum, unsigned count, uint32_t predecessor,
                        s1c_noise_jump stride)
{
    float mix[S1C_KR];
    uint32_t p0 = v->ph[0], p1 = v->ph[1], p2 = v->ph[2];
    const float pulse0 = s->prepared_voice.pulse_gain[0], pulse1 = s->prepared_voice.pulse_gain[1];
    for (unsigned f = 0; f < count; ++f) {
        const float t0 = (float)p0 * 0x1p-32f, t1 = (float)p1 * 0x1p-32f;
        float y = s->prepared_voice.osc_offset;
        y += t0 < 0.125f ? -pulse0 : pulse0;
        y += t1 < 0.125f ? -pulse1 : pulse1;
        y = fm_mac_add(y, s->prepared_voice.osc_gain[0], t0);
        y = fm_mac_add(y, s->prepared_voice.osc_gain[1], t1);
        mix[f] = fm_mac_add(y, s->prepared_voice.sub_gain, s1u_sin_inline(p2));
        p0 += v->osc_step[0];
        p1 += v->osc_step[1];
        p2 += v->sub_step;
    }
    v->ph[0] = p0; v->ph[1] = p1; v->ph[2] = p2;
    fm_stage_memory_fence();
    uint32_t mod_phase = v->mph, carrier = v->cph;
    uint32_t draw = noise_next(predecessor);
    for (unsigned f = 0; ; ) {
        const float mod = s1u_sin_inline(mod_phase) * v->kff;
        float dt = fm_mac_add(v->kff, mod, v->kidx) / 44100.0f;
        dt = prepared_fold_wrap(dt);
        mod_phase += v->fm_step;
        float y = fm_mac_add(mix[f], P(FMV), s1u_sin_inline(carrier));
        carrier += v->kidx == 0.0f ? v->fm_step : ph_inc_bounded(dt);
        mix[f] = fm_mac_add(y, P(NOISEV), (float)(int32_t)draw * 0x1p-31f);
        if (++f == count) break;
        draw = noise_skip(draw, stride);
    }
    v->mph = mod_phase; v->cph = carrier;
    fm_stage_memory_fence();
    float amp = v->ea.y, env = v->ef.y;
    float a = v->lp[0], b = v->lp[1], c = v->lp[2], d = v->lp[3];
    float previous = d;
    for (unsigned f = 0; f < count; ++f) {
        amp = fm_mac_add(v->amp_drive, v->ea.a, amp);
        env = fm_mac_add(v->filter_drive, v->ef.a, env);
        const float dry = (mix[f] * v->vamp) * amp;
        previous = d;
        const float input = fm_mac_sub(dry, v->kfb, previous);
        a = fm_mac_add(input, v->folded_pole, a - input);
        b = fm_mac_add(a, v->folded_pole, b - a);
        c = fm_mac_add(b, v->folded_pole, c - b);
        d = fm_mac_add(c, v->folded_pole, previous - c);
        sum[f] += fm_mac_add(dry, P(FMIX), previous - dry);
    }
    v->amp = v->ea.y = amp; v->fenv = v->ef.y = env;
    v->lp[0] = a; v->lp[1] = b; v->lp[2] = c; v->lp[3] = d;
    /* The folded substeps only read lp[0..3]; publish lp[4] for the next edge. */
    v->lp[4] = (previous + d) * 0.5f;
    v->kc -= (int)count;

    return draw;
}

static __attribute__((noinline, minsize)) S1_SETUP_CODE(nokr_dry_span)
int nokr_dry_span(const s1c *s, unsigned limit)
{
    unsigned count = limit < S1C_KR ? limit : S1C_KR - 1;
    if (count > S1C_COMMIT_N) count = S1C_COMMIT_N;
    unsigned first_tick = S1_MAX_KR, folded = 0;
    for (unsigned j = 0; j < S1C_VOICES; ++j) {
        const s1c_voice *v = &s->v[j];
        if (!v->stage) continue;
        const unsigned kc = (unsigned)v->kc;
        if (v->root < 0 || kc == 0 || kc > S1_MAX_KR) return -1;
        const float pole = v->folded_pole;
        if (!(pole > 0.0f || pole <= 0.0f)) return -1;
        folded += v->fold_stage == v->stage && pole > 0.0f;
        if (kc < first_tick) first_tick = kc;
        if (kc - 1 < count) count = kc - 1;
    }
    /* Smaller groups still run the original scalar dispatcher. */
    return folded >= 3 && count >= 4 ? (int)count : -(int)first_tick;
}

static inline __attribute__((always_inline)) uint32_t nokr_dry_scalar(
    s1c *s, s1c_voice *v, float *sum, unsigned count, uint32_t prior,
    s1c_noise_jump stride, int steady)
{
    /* All lanes draw once per frame. The local predecessor starts one step
     * before this lane and advances by the exact active-lane stride. */
    for (unsigned f = 0; ; ) {
        s->rnd = prior;
        sum[f] += steady ? voice_run_prepared_steady_edge(s, v)
                         : voice_run_prepared_edge(s, v);
        if (++f == count) break;
        prior = noise_skip(prior, stride);
    }
#ifdef X0X_HOST
    if (steady) s1c_nokr_steady_frames += count;
    else s1c_nokr_edge_frames += count;
#endif
    return s->rnd;
}

static __attribute__((noinline)) S1_SETUP_CODE(nokr_dry_tile)
void nokr_dry_tile(s1c *s, float *sum, unsigned n)
{
    for (unsigned f = 0; f < n; ++f) sum[f] = 0.0f;
    const s1c_noise_jump stride = split_noise_jump(s, 0, S1C_VOICES);
    uint32_t predecessor = s->rnd, last = predecessor;
    for (unsigned j = 0; j < S1C_VOICES; ++j) {
        s1c_voice *v = &s->v[j];
        if (!v->stage) continue;
        const int steady = v->fold_stage == v->stage;
        if (steady && v->folded_pole > 0.0f)
            last = nokr_dry_voice(s, v, sum, n, predecessor, stride);
        else if (steady)
            last = nokr_dry_scalar(s, v, sum, n, predecessor, stride, 1);
        else
            last = nokr_dry_scalar(s, v, sum, n, predecessor, stride, 0);
        predecessor = noise_next(predecessor);
    }
    /* Wet stages only consume the mixed dry terms. They never read the
     * voice RNG, so publish the final draw of the last active slot once. */
    s->rnd = last;
#ifdef X0X_HOST
    s1c_nokr_dry_frames += n;
#endif
}
#endif

#if DNBOX_DIAG_S1_PREPARED_BLOCK
#if !DNBOX_DIAG_S1_STEADY_EDGE || !DNBOX_DIAG_S1_INLINE_DISPATCH || !DNBOX_S1_LAZY_PEER || !S1C_SPLIT_NOISE
#error "Prepared block requires the stable prepared renderer and the tiled split protocol"
#endif
#ifdef X0X_HOST
static unsigned s1c_prepared_block_frames;
#endif

/* Within one control interval, oscillator/RNG and envelope/ladder state
 * are independent. Splitting the recurrences reduces the live register set.
 * Sum each filtered result into its existing frame in original voice order. */
static __attribute__((noinline)) uint32_t voice_run_prepared_block(
    const s1c *s, s1c_voice *v, float *sum, unsigned count,
    uint32_t predecessor, s1c_noise_jump stride)
{
#ifdef X0X_HOST
    if (count > 1) s1c_prepared_block_frames += count;
#endif
#if DNBOX_DIAG_S1_PREPARED_BLOCK_SHARE
    float *mix = sum;
#else
    float mix[S1C_COMMIT_N];
#endif
    uint32_t p0 = v->ph[0], p1 = v->ph[1], p2 = v->ph[2];
    uint32_t mod_phase = v->mph, carrier = v->cph;
    uint32_t draw = noise_next(predecessor);
    const float pulse0 = s->prepared_voice.pulse_gain[0], pulse1 = s->prepared_voice.pulse_gain[1];
    for (unsigned f = 0; f < count; ++f) {
        const float t0 = (float)p0 * 0x1p-32f, t1 = (float)p1 * 0x1p-32f;
        float y = s->prepared_voice.osc_offset;
        y += t0 < 0.125f ? -pulse0 : pulse0;
        y += t1 < 0.125f ? -pulse1 : pulse1;
        y = fm_mac_add(y, s->prepared_voice.osc_gain[0], t0);
        y = fm_mac_add(y, s->prepared_voice.osc_gain[1], t1);
        y = fm_mac_add(y, s->prepared_voice.sub_gain, s1u_sin_inline(p2));
        p0 += v->osc_step[0];
        p1 += v->osc_step[1];
        p2 += v->sub_step;

        const float mod = s1u_sin_inline(mod_phase) * v->kff;
        float dt = fm_mac_add(v->kff, mod, v->kidx) / 44100.0f;
        dt = prepared_fold_wrap(dt);
        mod_phase += v->fm_step;
        y = fm_mac_add(y, P(FMV), s1u_sin_inline(carrier));
        carrier += v->kidx == 0.0f ? v->fm_step : ph_inc_bounded(dt);
        mix[f] = fm_mac_add(y, P(NOISEV), (float)(int32_t)draw * 0x1p-31f);
        draw = noise_skip(draw, stride);
    }
    v->ph[0] = p0; v->ph[1] = p1; v->ph[2] = p2;
    v->mph = mod_phase; v->cph = carrier;

    float amp = v->ea.y, env = v->ef.y;
    float a = v->lp[0], b = v->lp[1], c = v->lp[2], d = v->lp[3];
    float previous = d;
    for (unsigned f = 0; f < count; ++f) {
        amp = fm_mac_add(v->amp_drive, v->ea.a, amp);
        env = fm_mac_add(v->filter_drive, v->ef.a, env);
        const float dry = (mix[f] * v->vamp) * amp;
        previous = d;
        const float input = fm_mac_sub(dry, v->kfb, previous);
        a = fm_mac_add(input, v->folded_pole, a - input);
        b = fm_mac_add(a, v->folded_pole, b - a);
        c = fm_mac_add(b, v->folded_pole, c - b);
        d = fm_mac_add(c, v->folded_pole, previous - c);
#if DNBOX_DIAG_S1_PREPARED_BLOCK_SHARE
        /* Do not round the raw single-sample result by adding it to +0. */
        sum[f] = fm_mac_add(dry, P(FMIX), previous - dry);
#else
        sum[f] += fm_mac_add(dry, P(FMIX), previous - dry);
#endif
    }
    v->amp = v->ea.y = amp; v->fenv = v->ef.y = env;
    v->lp[0] = a; v->lp[1] = b; v->lp[2] = c; v->lp[3] = d;
    /* The folded substeps only read lp[0..3]; publish lp[4] for the next edge. */
    v->lp[4] = (previous + d) * 0.5f;
    v->kc -= (int)count;

    /* The next scalar sample needs the seed immediately before its draw,
     * while the oscillator loop retained the next draw itself. */
    const uint32_t inverse = (uint32_t)0xfee058c5u;
    _Static_assert(S1C_NOISE_MUL * UINT32_C(0xfee058c5) == 1u, "inverse LCG multiplier");
    return (draw - 1013904223u) * inverse;
}
#endif
static inline void split_lfo_tick(const s1c *s, s1u_lfo *lfo, float l1_step, float l2_step)
{
    float lc2 = s->lfo_c2;
    FM1_RENDER_ENTRY(s1u_lfo_tick)(&lfo[0], l1_step, (int)P(L1I), P(L1A), lc2);
    FM1_RENDER_ENTRY(s1u_lfo_tick)(&lfo[1], l2_step, (int)P(L2I), P(L2A), lc2);
}
#if DNBOX_S1_PREFILL_LOWER && DNBOX_S1_COMMIT_TILE
static inline __attribute__((always_inline)) void copy_lfo_pair(s1u_lfo dst[2], const s1u_lfo src[2])
{
    for (unsigned i = 0; i < 2; ++i) {
        dst[i].ph = src[i].ph;
        dst[i].sm = src[i].sm;
        dst[i].o01 = src[i].o01;
        dst[i].o10 = src[i].o10;
    }
}
#endif
#if DNBOX_DIAG_S1_PREPARED_BLOCK
static void serial_prepared_tile(s1c *s, unsigned count, float l1_step, float l2_step,
                                 float sum[S1C_COMMIT_N], s1u_lfo lfo[S1C_COMMIT_N][2],
                                 uint32_t post_rng[S1C_COMMIT_N])
{
    const s1c_noise_jump stride = split_noise_jump(s, 0, S1C_VOICES);
#if DNBOX_DIAG_S1_PREPARED_BLOCK_SHARE
    float voice_samples[S1C_COMMIT_N];
#endif
    uint32_t predecessor = s->rnd, frame_rng = s->rnd;
    for (unsigned i = 0; i < count; ++i) {
        if (i) split_lfo_tick(s, s->lfo, l1_step, l2_step);
        copy_lfo_pair(lfo[i], s->lfo);
        sum[i] = 0.0f;
        frame_rng = noise_skip(frame_rng, stride);
        post_rng[i] = frame_rng;
    }
    for (unsigned j = 0; j < S1C_VOICES; ++j) {
        s1c_voice *v = &s->v[j];
        if (!v->stage) continue;
        uint32_t seed = predecessor;
        for (unsigned i = 0; i < count;) {
            if (v->kc > 2 && v->fold_stage == v->stage && v->folded_pole > 0.0f &&
                count - i > 1) {
                const unsigned before_control = (unsigned)v->kc - 1u;
                const unsigned n = count - i < before_control ? count - i : before_control;
#if DNBOX_DIAG_S1_PREPARED_BLOCK_SHARE
                seed = FM1_RENDER_ENTRY(voice_run_prepared_block)(s, v, voice_samples, n, seed, stride);
                for (unsigned k = 0; k < n; ++k) sum[i + k] += voice_samples[k];
#else
                seed = FM1_RENDER_ENTRY(voice_run_prepared_block)(s, v, sum + i, n, seed, stride);
#endif
                i += n;
            } else {
                copy_lfo_pair(s->lfo, lfo[i]);
                s->rnd = seed;
                sum[i++] += voice_run(s, v);
                seed = noise_skip(seed, stride);
            }
        }
        predecessor = noise_next(predecessor);
    }
    copy_lfo_pair(s->lfo, lfo[0]);
}
#endif
#if !DNBOX_S1_COMMIT_TILE
static void split_recover(s1c *s, unsigned frames, const s1u_lfo *seed)
{
    /* Main already advanced its live LFOs (also used by the serial inserts).
     * Restore the original phase only while replaying missing voice history. */
    s1u_lfo live[2];
    const float l1_step = P(L1R) / s->sr, l2_step = P(L2R) / s->sr;
    if (seed) {
        memcpy(live, s->lfo, sizeof live);
        memcpy(s->lfo, seed, sizeof live);
    }
    for (unsigned k=0; k<frames; ++k) {
        if (seed) split_lfo_tick(s, s->lfo, l1_step, l2_step);
        for (unsigned j=DNBOX_S1_SPLIT_START; j<6; ++j)
            if (s->v[j].stage) (void)voice_run(s, &s->v[j]);
    }
    if (seed) memcpy(s->lfo, live, sizeof live);
}
#endif
static inline __attribute__((always_inline)) int stable_float_equal(float a, float b)
{
#if DNBOX_DIAG_S1_SETUP_SRAM
    /* Compare stored binary32 values, including the sign of zero. */
    return (s1c_fb){.f = a}.u == (s1c_fb){.f = b}.u;
#else
    return memcmp(&a, &b, sizeof a) == 0;
#endif
}

static S1_SETUP_CODE(voice_controls_stable) int voice_controls_stable(const s1c *s, float c1, float c2, unsigned min_active)
{
    static const uint8_t ids[] = {I1,I2,BAL,VOL1,VOL2,SUBV,SUBOCT,FMV,FMA,NOISEV,
       CUT,RES,FMIX,FENV,FA,FD,FS,FR,AA,AD,AS,AR,DET2,PITCH_SCALE,KTRK};
    if (S1C_VOICES != 6 || s->mono_prev || P(MONO) != 0.0f ||
        (!S1C_SPLIT_NOISE && P(NOISEV) != 0.0f))
        return 0;
    unsigned active=0;
    for (unsigned j=0;j<S1C_VOICES;j++) {
        /* Release voices stay live until the block-entry cleanup. */
        if((s->v[j].stage==1 || s->v[j].stage==2) && s->v[j].root>=0) ++active;
        else if(s->v[j].stage || s->v[j].root>=0) return 0;
    }
    if (active < min_active) return 0;
    for (unsigned j=0;j<sizeof ids;j++) {
        unsigned id=ids[j];
        if (smoothed(id)) {
            float a=P(id), b=c1*s->t[id]+c2*a;
            if (!stable_float_equal(a, b)) return 0;
        }
    }
    if (split_lfo_active(s)
#if DNBOX_S1_PREFILL_LOWER && DNBOX_S1_COMMIT_TILE
        || 1
#endif
       ) {
        static const uint8_t lfo_ids[] = {L1R, L1A, L2R, L2A};
        for (unsigned i=0; i<sizeof lfo_ids; ++i) {
            unsigned id=lfo_ids[i];
            if (smoothed(id)) {
                float a=P(id), b=c1*s->t[id]+c2*a;
                if (!stable_float_equal(a, b)) return 0;
            }
        }
    }
    return 1;
}
#if DNBOX_S1_COMMIT_TILE
#ifdef X0X_HOST
#define S1CT_LOAD(x) __atomic_load_n(&(x),__ATOMIC_ACQUIRE)
#define S1CT_STORE(x,v) __atomic_store_n(&(x),(v),__ATOMIC_RELEASE)
#else
#define S1CT_LOAD(x) (x)
#define S1CT_STORE(x,v) ((x)=(v))
#endif
#if DNBOX_S1_COMMIT_TEST
extern void s1ct_hook(unsigned, unsigned);
#define S1CT_HOOK(kind,at) s1ct_hook(kind,at)
#else
#define S1CT_HOOK(kind,at) ((void)0)
#endif
#endif
FM1_RENDER_CODE(split_upper) static void split_upper(uint32_t unused)
{
    (void)unused;
    s1c_split *w=split_area;
    s1c *s = &w->copy;
    int lfo_active = split_lfo_active(s);
    const float l1_step = P(L1R) / s->sr, l2_step = P(L2R) / s->sr;
#if S1C_SPLIT_NOISE
    const int noise = P(NOISEV) != 0.0f;
    s1c_noise_jump lower_jump;
    if (noise) lower_jump = split_noise_jump(s, 0, DNBOX_S1_SPLIT_START);
#endif
#if DNBOX_S1_COMMIT_TILE
    for (unsigned f=0; f<w->len;) {
        while (f-S1CT_LOAD(w->released)>=2u*S1C_COMMIT_N)
            plat_cpu2_sync();
        plat_cpu2_sync();
        s1c_commit_tile *slot=&w->tile[(f/S1C_COMMIT_N)&1u];
        unsigned m=w->len-f;
        if(m>S1C_COMMIT_N)m=S1C_COMMIT_N;
        for(unsigned k=0;k<m;++k) {
            if(lfo_active) split_lfo_tick(s,s->lfo,l1_step,l2_step);
#if S1C_SPLIT_NOISE
            if (noise) s->rnd = noise_skip(s->rnd, lower_jump);
#endif
            for(unsigned j=0;j<S1C_SPLIT_UPPER;++j) {
                s1c_voice *v=&w->copy.v[DNBOX_S1_SPLIT_START+j];
                if(v->stage) slot->term[k][j]=voice_run(&w->copy,v);
            }
            if(k==7u) S1CT_HOOK(0,f+k+1u);
        }
        memcpy(slot->post,w->copy.v+DNBOX_S1_SPLIT_START,sizeof slot->post);
        f+=m;
        S1CT_HOOK(1,f);
        plat_cpu2_sync();
        S1CT_STORE(w->ready,f);
        plat_cpu2_sync();
        S1CT_HOOK(2,f);
    }
#else
#if DNBOX_S1_VOICE_MAJOR
    if (!lfo_active) {
    for(unsigned f=0;f<w->len;) {
        unsigned end=f+(f==0?1:8);
        if(end>w->len) end=w->len;
        /* Independent voices, no shared RNG in this route. Keep eight
         * adjacent steps of each voice together for instruction/data locality. */
        for(unsigned j=0;j<S1C_SPLIT_UPPER;j++) {
            s1c_voice *v=&w->copy.v[DNBOX_S1_SPLIT_START+j];
            if(v->stage) for(unsigned k=f;k<end;k++) w->term[k][j]=voice_run(&w->copy,v);
        }
        f=end;
        plat_cpu2_sync();
        w->ready=f;
        plat_cpu2_sync();
    }
        return;
    }
#endif
    for(unsigned f=0;f<w->len;f++) {
        if (lfo_active) split_lfo_tick(s,s->lfo,l1_step,l2_step);
        for(unsigned j=0;j<S1C_SPLIT_UPPER;j++) {
            s1c_voice *v=&w->copy.v[DNBOX_S1_SPLIT_START+j];
            if(v->stage) w->term[f][j]=voice_run(&w->copy,v);
        }
        if ((f&7u)==7u || f+1==w->len) {
            plat_cpu2_sync();
            w->ready=f+1;
            plat_cpu2_sync();
        }
    }
#endif
}
#endif
#if DNBOX_S1_SILENT_ADVANCE && DNBOX_S1_SKIP_FIXED && S1C_FAST && S1C_CSM && S1C_NO_SEQ && \
    S1C_LIVE_DELAY && S1C_RVB_NOMOD && S1C_RVB_DEC == 2 && S1C_DLN == 5 && S1C_DLMONO && \
    WAP_L0 && !S1C_NO_RVCOMP && !defined(S1C_DLCOMP)
#define S1C_SILENT_ADVANCE 1
unsigned dnbox_s1_silent_frames;

static int zero_bytes(const void *ptr, unsigned len)
{
    const uint8_t *p = ptr;
    while (len && ((uintptr_t)p & 3u)) {
        if (*p++) return 0;
        --len;
    }
    while (len >= sizeof(uint32_t)) {
        uint32_t value;
        __builtin_memcpy(&value, __builtin_assume_aligned(p, 4), sizeof value);
        if (value) return 0;
        p += sizeof value;
        len -= sizeof value;
    }
    while (len) {
        if (*p++) return 0;
        --len;
    }
    return 1;
}

/* Signal memories can settle at nonzero IEEE subnormals indefinitely. Once
 * every audio buffer is empty, validate all memories before clearing only
 * those subnormals. Normal values (including FLT_MIN), NaNs and infinities
 * keep the full renderer. Clocks, coefficients and unused phaser slots stay
 * untouched; the cold path also preserves every accepted signed zero. */
static X0X_COLD __attribute__((noinline)) int silent_history(s1c *s, unsigned clear)
{
    /* Aligned byte offset / 4 in the high 11 bits; a count up to 15 and a
     * signed-zero flag in the low five. Share this small flash-only table
     * between validation and normalization. */
    enum { SIGNED_ZERO = 16 };
    _Static_assert(sizeof(s1c) < 8192, "silent history offset range");
    _Static_assert(__builtin_offsetof(s1c, hp_y) == __builtin_offsetof(s1c, dlp) + sizeof s->dlp,
                   "contiguous filter memories");
    _Static_assert(__builtin_offsetof(s1c, r1) + sizeof s->r1 == __builtin_offsetof(s1c, ra) + 6 * sizeof(float) &&
                   __builtin_offsetof(s1c, d1) + sizeof s->d1 == __builtin_offsetof(s1c, da) + 6 * sizeof(float),
                   "contiguous resampling memories");
#define RANGE(member, count) ((__builtin_offsetof(s1c, member) / sizeof(float) << 5) | (count))
    static const uint16_t ranges[] = {
        RANGE(crush.v, 1), RANGE(dlp, 14),
        RANGE(cmp[0][0], 3), RANGE(cmp[0][1], 3),
        RANGE(cmp[1][0], 3), RANGE(cmp[1][1], 3),
        RANGE(cmp[2][0], 3), RANGE(cmp[2][1], 3),
        RANGE(ra, 6), RANGE(da, 6), RANGE(rv.lp, 4),
        /* Only phaser recurrence memories admit negative zero. Positive
         * feedback zero makes zero-input autopan signs interchangeable. */
        RANGE(ph.rec[0][0][1], 2 | SIGNED_ZERO), RANGE(ph.rec[0][1][1], 2 | SIGNED_ZERO),
        RANGE(ph.rec[0][2][1], 2 | SIGNED_ZERO), RANGE(ph.rec[0][3][1], 2 | SIGNED_ZERO),
        RANGE(ph.rec[1][0][1], 2 | SIGNED_ZERO), RANGE(ph.rec[1][1][1], 2 | SIGNED_ZERO),
        RANGE(ph.rec[1][2][1], 2 | SIGNED_ZERO), RANGE(ph.rec[1][3][1], 2 | SIGNED_ZERO),
        RANGE(ph.out, 2)
    };
#undef RANGE
    uint32_t tiny = 0;
    for (unsigned i = 0; i < sizeof ranges / sizeof *ranges; ++i) {
        uint8_t *p = (uint8_t *)s + (ranges[i] >> 5) * sizeof(float);
        for (unsigned j = 0; j < (ranges[i] & 15u); ++j, p += sizeof(float)) {
            uint32_t bits;
            __builtin_memcpy(&bits, p, sizeof bits);
            if (!clear) {
                if ((bits & 0x7fffffffu) >= 0x00800000u ||
                    (bits == 0x80000000u && !(ranges[i] & SIGNED_ZERO))) return 0;
                tiny |= bits << 1;
            } else if (bits << 1) {
                bits = 0;
                __builtin_memcpy(p, &bits, sizeof bits);
            }
        }
    }
    return 1 + (tiny != 0);
}

static X0X_COLD __attribute__((noinline)) int silent_eligible(s1c *s, float c1, float c2, unsigned n)
{
    if (!n || n > 512 || s->nheld || s->nlast || s->sr != 44100.0f ||
        !(c1 >= 0.0f && c2 >= 0.0f && c1 + c2 == 1.0f) ||
        P(MONO) != (float)s->mono_prev || s->ddec < 1 || s->dly_dirty ||
        !s->rv.m || !s->wid.buf || s->rv.fb != s->t[RVFB]) return 0;
    for (unsigned i = 0; i < S1C_VOICES; ++i) if (s->v[i].stage) return 0;
    /* Bound both ends of each smoothing trajectory. Shared ranges keep the
     * full factory domain affordable in flash, including the 48 kHz clock. */
    static const uint16_t limits[] = {1, 2, 3, 16, 10000, 22050, 48000};
    static const uint8_t controls[][2] = {
        {L1A,0}, {L2A,0}, {DLON,0}, {DLFB,0}, {DLMIX,0}, {RVON,0}, {RVMIX,0},
        {WIDEN,0}, {PANA,0}, {PHMIX,0}, {PHFB,0}, {MVOL,1},
        {LTREM,2}, {LBC,2}, {LRVMIX,2}, {L1I,2}, {L2I,2},
        {CMG,3}, {CRG,3}, {CWG,3}, {RVHP,4},
        {L1R,5}, {L2R,5}, {PANF,5}, {CMR,5}, {CRR,5}, {CWR,5},
        {CMA,5}, {CRA,5}, {CWA,5}, {CMREL,5}, {CRREL,5}, {CWREL,5},
        {CUT,5}, {DICT,5}, {DLT,5}, {PHRATE,5}, {PHW,5}, {BCSR,6}
    };
    for (unsigned i = 0; i < sizeof controls / sizeof *controls; ++i) {
        unsigned id = controls[i][0];
        float limit = limits[controls[i][1]];
        if (!(P(id) >= 0.0f && P(id) <= limit && s->t[id] >= 0.0f && s->t[id] <= limit)) return 0;
    }
    if (!(P(DLT) > 0.0f && P(BCSR) > 0.0f &&
          P(CMR) >= 1.0f && P(CRR) >= 1.0f && P(CWR) >= 1.0f &&
          s->lfo_c2 >= 0.0f && s->lfo_c2 <= 1.0f &&
          s->lfo[0].sm >= -1.0f && s->lfo[0].sm <= 1.0f && s->lfo[1].sm >= -1.0f && s->lfo[1].sm <= 1.0f)) return 0;
    for (unsigned i = 0; i < 3; ++i)
        if ((s1c_fb){.f = s->hpk[i]}.u << 1 >= 0xff000000u) return 0;
    for (unsigned i = 0; i < 4; ++i)
        if (!(s->rv.g[i] >= 0.0f && s->rv.g[i] <= 1.0f && s->rv.d[i] >= 0.0f && s->rv.d[i] <= 1.0f)) return 0;
    /* These callers are copied into the render lease; the shared history
     * helper remains in flash and needs its original absolute entry. */
    if (!(s->rv.fit[0] > 0.0f && s->rv.fit[0] < 16.0f)) return 0;
    const int history = FM1_XIP_ENTRY(silent_history)(s, 0);
    if (!history) return 0;
    for (unsigned i = 0; i < 4; ++i) {
        if (i == 2 || (i == 1 && s->dmono)) continue;
        const s1c_dline *d = &s->dl[i];
        uint32_t bits = (s1c_fb){.f = d->prev}.u;
        if (!d->buf || (bits & 0x7fffffffu) >= 0x00800000u || bits == 0x80000000u ||
            !zero_bytes(d->buf, d->len * sizeof(uint16_t))) return 0;
    }
    /* A silent block keeps its old mantissas; the exponent masks them. */
    for (unsigned i = 0; i < s->rv.off[4]; i += 16)
        if (s->rv.e[i >> 4] != -128 && !zero_bytes(s->rv.m + i, 16)) return 0;
    if (!zero_bytes(s->rv.st, 64u * sizeof *s->rv.st) ||
        !zero_bytes(s->wid.buf, (WAP_L0 + WAP_L1 + WAP_L2) * sizeof *s->wid.buf))
        return 0;
    /* The already clean case needs no second scan. Do not normalize
     * anything until every buffer and control guard has passed. */
    if (history == 2) (void)FM1_XIP_ENTRY(silent_history)(s, 1);
    return 1;
}

static X0X_COLD __attribute__((noinline)) void silent_advance(s1c *s, float *left, float *right, unsigned n,
    float c1, float c2, float l1_step, float l2_step, const uint8_t *moving, unsigned moving_n)
{
    unsigned phaser_ticks = 0;
    /* With no smoothed controls and no LFO routing, every crusher clock
     * update in this block would write the same increment. */
    const unsigned fixed_crush = !moving_n && !(int)P(LBC);
    for (unsigned f = 0; f < n; ++f) {
        for (unsigned k = 0; k < moving_n; ++k) {
            unsigned i = moving[k];
            s->c[i] = fm_mac_add(c1 * s->t[s1c_smid[i]], c2, s->c[i]);
        }
        float gh = P(GLIDE);
        if (gh != s->glide_h) { s->glide_h = gh; s->glide_c2 = gh > 0.0f ? powf(0.5f, 1.0f / (s->sr * gh)) : 0.0f; }
        s->monos = fm_mac_add((1.0f - s->glide_c2) * s->monof, s->glide_c2, s->monos);
        FM1_RENDER_ENTRY(s1u_lfo_tick)(&s->lfo[0], l1_step, (int)P(L1I), P(L1A), s->lfo_c2);
        FM1_RENDER_ENTRY(s1u_lfo_tick)(&s->lfo[1], l2_step, (int)P(L2I), P(L2A), s->lfo_c2);
        if ((f & 7) == 0) {
            if (!f || !fixed_crush) {
                float bsr = log2f(P(BCSR)) + 4.0f * lfo01(s, P(LBC));
                S1_SETUP_ENTRY(s1u_crush_clock)(&s->crush, clampf(exp2f(bsr), 2048.0f, 48000.0f), s->sr);
            }
            if (f + 8 >= n) {
                if (P(FTYPE) == 0.0f) {
                    float pv = clampf(log2f(P(CUT)), 10.0f, 14.4284f);
                    float pc = 1.0f + (pv - 10.0f) * (1.0f / 4.4284f) * (P(DICT) - 1.0f);
                    float x = clampf(P(CUT) * pc, 64.0f, 22050.0f) * (2.0f / s->sr);
                    s->dl_fc = ladder_a(x > 1.0f ? 1.0f : x);
                }
                float cc = tanf(3.14159265f * P(RVHP) / s->sr), a1 = 1.0f / (1.0f + 1.41421356f * cc + cc * cc);
                s->hpk[0] = a1; s->hpk[1] = 2.0f * (cc * cc - 1.0f) * a1; s->hpk[2] = (1.0f - 1.41421356f * cc + cc * cc) * a1;
            }
        }
        /* silent_history already established v = +0, and a zero-input
         * tick cannot change it. Advance the same two counters in place. */
        if (s->crush.idx <= s->crush.n) {
            s->crush.idx += s->crush.inc - s->crush.n;
            s->crush.n = 1.0f;
        } else s->crush.n += 1.0f;
        s->pan_ph += P(PANF) / s->sr;
        if (s->pan_ph >= 1.0f) s->pan_ph -= 1.0f;
        if (P(PHMIX) != 0.0f) {
            /* Three real zero ticks settle every possible signed-zero
             * history. Subsequent ticks change only the free-running phase. */
            if (phaser_ticks++ < 3) {
                float l = 0.0f, r = 0.0f;
                s1u_phaser_run(&s->ph, &l, &r, P(PHMIX), P(PHRATE), P(PHW), P(PHFB), s->sr);
            } else {
                s->ph.ph += 0.10472f * P(PHRATE) / s->sr;
                if (s->ph.ph > TWO_PI) s->ph.ph -= TWO_PI;
            }
        }
    }
    unsigned dt = n;
    if (s->ddec > 1) {
        unsigned dk = s->dk + n;
        dt = dk / (unsigned)s->ddec;
        s->dk = dk - dt * s->ddec;
    }
    for (unsigned i = 0; i < 4; ++i)
        if (i != 2 && (i != 1 || !s->dmono)) {
            s->dl[i].prev = 0.0f;
            s->dl[i].w = (s->dl[i].w + dt) % (unsigned)s->dl[i].len;
        }
    unsigned rk = s->rk + n, rt = rk >> 1;
    s->rk = rk & 1u;
    for (unsigned i = 0; i < 4; ++i) {
        unsigned w = s->rv.w[i], len = s->rv.off[i + 1] - s->rv.off[i], remaining = rt;
        while (remaining) {
            unsigned span = remaining < len - w ? remaining : len - w;
            unsigned end = w + span;
            memset(s->rv.e + ((s->rv.off[i] + w) >> 4), 0x80, (end >> 4) - (w >> 4));
            w = end == len ? 0 : end;
            remaining -= span;
        }
        s->rv.w[i] = w;
        s->rv.bn[i] = w & 15u;
    }
    for (unsigned i = 0; i < 3; ++i) {
        s->wid.w[i] = (s->wid.w[i] + n) % (unsigned)s->wid.len[i];
        s->cmp[i][0][3] = s->cmp[i][1][3] = 1.0f;
    }
    memset(left, 0, n * sizeof *left);
    memset(right, 0, n * sizeof *right);
    dnbox_s1_silent_frames += n;
}
#endif

#if DNBOX_DIAG_STEADY_VOICE
#if !(DNBOX_S1_WORK_SPLIT && S1C_FAST && S1C_KR > 1 && S1C_CSM && S1C_NO_SEQ && S1C_SPLIT_NOISE)
#error "Prepared voice requires committed split and frozen noise-capable voice controls"
#endif
volatile uint32_t s1c_prepared_frames;
#ifdef X0X_HOST
int s1c_disable_prepared;
#endif

#if DNBOX_DIAG_LOWCUT_KERNEL
static S1_SETUP_LOCAL_INLINE int prepared_attack_stable(const s1u_env *env, unsigned frames)
{
    /* Upper bound on the increase even if the two-rounding MAC always rounds up.
     * Threshold-near spans use the edge renderer at each original sample. */
#if DNBOX_DIAG_S1_ATTACK_LOCAL_BOUND
    const float a=env->a, y=env->y;
    if (env->mode == E_ATK && a>=0.5f && a<=1.0f &&
        y>=0.5f && y<=0.9899f && frames<=256u) {
        /* For a fixed target of 1, T(y)=round(round(a*y)+(1-a)) is
         * monotone. If the first step moves down it cannot reverse.
         * Otherwise all later increments are at most (1-a)*(1-y)
         * plus two binary32 roundings. Both complements are exact
         * in this range. Reserve 2^-22 per step and keep the existing
         * 0.9899 cutoff to cover rounding of this upper bound itself. */
        const float step=(1.0f-a)*(1.0f-y)+0x1p-22f;
        return y+step*(float)frames<=0.9899f;
    }
#endif
    return env->mode == E_DEC ||
           (env->mode == E_ATK && env->a >= 0.0f && env->a <= 1.0f &&
            env->y + (1.0f - env->a + 0x1p-23f) * (float)frames <= 0.9899f);
}
#endif
#if DNBOX_DIAG_S1_KR16
static S1_SETUP_LOCAL_INLINE int kr16_admitted(const s1c *s, float c1, float c2, unsigned frames)
{
#ifdef X0X_HOST
    if (s1c_kr16_disable) return 0;
#endif
    if (frames < 16 || frames > 256 || !(P(CUT) <= 1550.0f && P(FMA) <= 9.0f &&
          P(FENV) >= 0.0f && P(FENV) <= 1.0f && P(RES) >= 0.0f && P(RES) <= 0.29f &&
          P(L1A) >= 0.0f && P(L1A) <= 1.0f &&
          P(L1I) == 1.0f && P(L2I) == 0.0f && P(L1R) >= 0.0f && P(L1R) <= 4.0f &&
          P(L2R) >= 0.0f && P(L2R) <= 2.0f && P(L2A) >= 0.0f && P(L2A) <= 0.25f))
        return 0;

    static const uint8_t ids[] = {L1I, L1A, L1R, L2I, L2A, L2R};
    for (unsigned j = 0; j < sizeof ids; ++j) {
        const unsigned id = ids[j];
        if (smoothed(id) && !stable_float_equal(P(id), fm_mac_add(c1 * s->t[id], c2, P(id))))
            return 0;
    }
    const float ph = s->lfo[0].ph, sm = s->lfo[0].sm, smooth = s->lfo_c2;
    if (!(ph >= 0.0f && ph < 1.0f && smooth >= 0.0f && smooth <= 1.0f))
        return 0;
    const float limit = ph <= 0.5f ? 0.5f : 1.0f;
    /* Each rounded positive addition advances at most rate/sr + 2^-23.
     * Leave the entire call on the same side of both square-wave edges. */
    const float reach = (P(L1R) / s->sr + 0x1p-23f) * (float)frames;
    if (!(ph + reach < limit))
        return 0;
    const float target = ph <= 0.5f ? -1.0f : 1.0f;
    if (!(sm >= -1.0001f && sm <= 1.0001f &&
          s->lfo[1].sm >= -1.0001f && s->lfo[1].sm <= 1.0001f))
        return 0;
#if DNBOX_DIAG_S1_KR16_SLOPE
    /* No edge occurs in the span. Therefore the square smoother moves
     * toward one fixed target. Reserve 2^-13 for up to 256 rounded
     * additions, followed by the eight-frame drift and output rounding. */
    const float dsm = 8.0f * (1.0f - smooth) * (fabsf(sm - target) + 0x1p-13f) + 0x1p-18f;
    const float pitch_slope = 0.5f * dsm * P(L1A) + 0x1p-21f;
    const float sine_slope = (8.001f * (1.0f - smooth) + 0x1p-18f) * P(L2A);
    const float group_slope = 0.5f * (pitch_slope + sine_slope) + 0x1p-19f;
    /* The admitted filter envelope has a>=.999, so its eight-frame
     * change is <=.00802. Multiply the normalized increments by CUT. */
    if (!(pitch_slope <= 0.001f &&
          P(CUT) * (group_slope + 0.00802f * P(FENV)) <= 24.0f))
        return 0;
    const float highest_lfo1 = sm > target ? sm : target;
#else
    if (!stable_float_equal(sm, fm_mac_add((1.0f - smooth) * target, smooth, sm)))
        return 0;
    const float highest_lfo1 = sm;
#endif
    /* Positive envelope depth and a normalized envelope do not raise cut.
     * At <=1500 Hz the original A stays above .9 and RES<=.29 keeps
     * feedback below 1.25, even on the skipped eight-frame midpoint. */
    const float pitch_lfo10 = fm_mac_sub(1.0f, 0.5f * (1.0f - highest_lfo1), P(L1A));
    return P(CUT) * (0.5f * (pitch_lfo10 + 1.0002f)) <= 1500.0f;
}
#endif
static __attribute__((noinline)) S1_SETUP_CODE(prepare_voice) int prepare_voice(s1c *s, float c1, float c2, unsigned frames)
{
    (void)frames;
    s->prepared_voice.active = 0;
#if DNBOX_DIAG_S1_KR16
    s->prepared_voice.kr16 = 0;
#endif
#if DNBOX_DIAG_S1_LATE_FOLD
    s->prepared_voice.late_fold_frames = 0;
#endif
#ifdef X0X_HOST
    if (s1c_disable_prepared) return 0;
#endif
    /* Keep the voice controls fixed for either serial or worker preparation. */
    if (P(FTYPE) != 0.0f || P(BLE) != 0.0f || P(SUBSQ) != 0.0f || P(FMV) == 0.0f || P(NOISEV) == 0.0f ||
        P(LPITCH) != 1.0f || P(LFM) != 3.0f || P(LCUT) != 3.0f || P(LDET) != 0.0f || P(LMIX) != 0.0f ||
        P(LRES) != 0.0f || P(LFENV) != 0.0f || P(LNOISE) != 0.0f || P(LDEC) != 0.0f || P(KTRK) != 0.0f)
        return 0;
    float pos[2] = {P(I1), P(I2)}, semitone[2] = {P(SEMI1), P(SEMI2)};
    float blend[2] = {pos[0] * 3.0f - 2.0f, pos[1] * 3.0f - 2.0f};
    for (unsigned i = 0; i < 2; ++i) {
        if (!(pos[i] <= 1.0f && blend[i] > 0.0f && semitone[i] >= -48.0f && semitone[i] <= 48.0f)) return 0;
    }
    if (!voice_controls_stable(s, c1, c2, 1u)) return 0;
    s->prepared_voice.blend[0] = blend[0];
    s->prepared_voice.blend[1] = blend[1];
    s->prepared_voice.active = 1;
#if DNBOX_DIAG_LOWCUT_KERNEL
    if (P(FMIX) < 0.99f || s->sr != 44100.0f) return 1;
    const float bal = clampf(P(BAL), 0.0f, 1.0f);
    const float osc_weight[2] = {(1.0f - bal) * P(VOL1), bal * P(VOL2)};
    s->prepared_voice.osc_offset = 0.0f;
    for (unsigned i = 0; i < 2; ++i) {
        const float slope = osc_weight[i] * blend[i];
        s->prepared_voice.osc_offset -= slope;
        s->prepared_voice.osc_gain[i] = 2.0f * slope;
        s->prepared_voice.pulse_gain[i] = osc_weight[i] * (1.0f - blend[i]);
    }
    s->prepared_voice.sub_gain = 3.0f * P(SUBV);
    for (unsigned i = 0; i < S1C_VOICES; ++i) {
        s1c_voice *v = &s->v[i];
        v->fold_stage = 0;
        const int hold = v->stage == 1 && v->gate == 1.0f && v->ea.prev == 1.0f && v->ef.prev == 1.0f &&
                         prepared_attack_stable(&v->ea, frames) && prepared_attack_stable(&v->ef, frames);
        const int release = v->stage == 2 && v->gate == 0.0f && v->ea.prev == 0.0f && v->ef.prev == 0.0f &&
                            v->ea.mode == E_REL && v->ef.mode == E_REL;
        if ((!hold && !release) || v->kbal != bal) continue;
        const float amp_target = v->ea.mode == E_ATK ? 1.0f : v->gate * P(AS);
        const float filter_target = v->ef.mode == E_ATK ? 1.0f : v->gate * P(FS);
        v->amp_drive = (1.0f - v->ea.a) * amp_target;
        v->filter_drive = (1.0f - v->ef.a) * filter_target;
        v->fold_stage = v->stage;
    }
    s->prepared_voice.active = 2;
#if DNBOX_DIAG_S1_KR16
    s->prepared_voice.kr16 = (uint8_t)kr16_admitted(s, c1, c2, frames);
#endif
#if DNBOX_DIAG_S1_LATE_FOLD
    /* The full block length also bounds the frames left after any tick,
     * identically in the serial renderer, peer, and recovery path. */
    if (frames <= 256u) s->prepared_voice.late_fold_frames = (uint16_t)frames;
#endif
#endif
    return 1;
}
#endif
#if DNBOX_DIAG_CENTERED_FX && S1C_FAST && S1C_NO_SEQ && !S1C_BUSFX
volatile uint32_t s1c_centered_frames, s1c_centered_twin_frames;
#endif
#if DNBOX_DIAG_COMP_STEREO_SPLIT
#if !(DNBOX_DIAG_COMP_STEREO && S1C_FAST)
#error "Split stereo compression requires the fast stereo compressor"
#endif
#if DNBOX_DIAG_S1_PACKED_COMP
typedef uint64_t (*s1_comp_pair_fn)(float[2][4], float, float, const s1u_cc *);
extern uint64_t s1u_comp_pair_refresh(float[2][4], float, float, const s1u_cc *);
extern uint64_t s1u_comp_pair_advance(float[2][4], float, float, const s1u_cc *);
#define S1C_COMP_ST(st,l,r,k) do { \
    union { uint64_t words; float ch[2]; } p; \
    p.words = comp_stereo((st), *(l), *(r), (k)); \
    *(l) = p.ch[0]; *(r) = p.ch[1]; \
} while (0)
#else
#define S1C_COMP_ST(st,l,r,k) comp_stereo((st), (l), (r), (k))
#endif
#else
#define S1C_COMP_ST(st,l,r,k) FM1_RENDER_ENTRY(s1u_comp_st)((st), (l), (r), (k), cu)
#endif

#if DNBOX_DIAG_S1_FIXED_WET_COEFFS && DNBOX_DIAG_S1_WET_DEPENDENCY_GATE
static inline __attribute__((always_inline)) int wet_dep_fixed(const s1c *s, unsigned id,
                                                              float c1, float c2)
{
    const int slot = s1c_smap[id];
    if (slot < 0) return 1;
    const float cur = s->c[slot], next = fm_mac_add(c1 * s->t[id], c2, cur);
    return memcmp(&next, &cur, sizeof cur) == 0;
}

/* Delay and bitcrush retain their existing admission. Neither pitch nor
 * oscillator/envelope movement alone invalidates these post-FX hoists. */
static __attribute__((noinline,minsize)) unsigned wet_dependency_flags(const s1c *s,
                                                                        float c1, float c2)
{
#define WET_FIXED(id) wet_dep_fixed(s, id, c1, c2)
    const unsigned phaser = WET_FIXED(PHMIX) && WET_FIXED(PHRATE) && WET_FIXED(PHW);
    const unsigned room = WET_FIXED(RVMIX) && WET_FIXED(RVON) && WET_FIXED(RVHP) &&
                          WET_FIXED(LRVMIX) && WET_FIXED(MVOL) && WET_FIXED(CMG) &&
                          WET_FIXED(WIDEN)
#if !S1C_RVB
                          && WET_FIXED(RVFB)
#endif
#if !S1C_NO_RVCOMP
                          && WET_FIXED(CRG) && WET_FIXED(CWG)
#endif
                          ;
#undef WET_FIXED
    return phaser | (room << 1);
}
#endif

#if DNBOX_DIAG_S1_ROOM_SPAN
#if !(S1C_FAST && S1C_NO_SEQ && !S1C_BUSFX && S1C_CSM && !S1C_HFR && \
      DNBOX_S1_SKIP_FIXED && DNBOX_DIAG_S1_FIXED_WET_COEFFS && DNBOX_S1_ROOM_MONO_INPUT)
#error "Room span requires compact fixed-point control, with independent delay and Room state"
#endif
typedef struct {
    s1c_cc cm, cr, cw;
    int wet_coeffs_fixed, room_twin;
#if DNBOX_DIAG_S1_ROOM_MOD_TILES
    const float *wet_values;
#endif
#if DNBOX_DIAG_S1_ROOM_COMMITTED
    int room_committed_only;
#endif
} s1_room_span;

#if DNBOX_DIAG_S1_ROOM_INLINE_HP
static inline __attribute__((always_inline))
float room_span_highpass(float *z, float x, float a1, float a4, float a5)
{
    const float t = fm_mac_sub(fm_mac_sub(x, a4, z[0]), a5, z[1]);
    const float o = (fm_mac_sub(t, 2.0f, z[0]) + z[1]) * a1;
    z[1] = z[0]; z[0] = t;
    return o;
}
#endif

#if DNBOX_DIAG_S1_ROOM_MOD_TILES && defined(X0X_HOST)
static unsigned dnbox_room_mod_tiles, dnbox_room_mod_frames;
#endif
static __attribute__((noinline))
void finish_room_span(s1c *s, s1_room_span *span, const float *inl, const float *inr,
                      float *outl, float *outr, unsigned first, unsigned count)
{
#define cm span->cm
#define cr span->cr
#define cw span->cw
#define room_committed_only span->room_committed_only
    int room_twin = span->room_twin;
    const int wet_coeffs_fixed = span->wet_coeffs_fixed;
    /* Fixed Room controls can use an ordered tile. A nonzero LRVMIX must
     * use the wet gain taken by the producer at that exact sample. */
#if DNBOX_DIAG_S1_ROOM_MOD_TILES
    const float fixed_wet = span->wet_values ? 0.0f : P(RVMIX) * P(RVON) * lfo10(s, P(LRVMIX));
    const float *const wet_values = span->wet_values ? span->wet_values : &fixed_wet;
    const unsigned wet_mask = span->wet_values ? ~0u : 0u;
#else
    const float room_wet = P(RVMIX) * P(RVON) * lfo10(s, P(LRVMIX));
    const float room_dry = 1.0f - room_wet;
#endif
    const float vol = P(MVOL), main_gain = P(CMG), widen = P(WIDEN);
#if !S1C_NO_RVCOMP
    const float room_in_gain = P(CRG), room_out_gain = P(CWG);
#endif
    if ((first & 7) == 0 && (!wet_coeffs_fixed || first == 0)) {
        float cc = tanf(3.14159265f * P(RVHP) / s->sr), a1 = 1.0f / (1.0f + 1.41421356f * cc + cc * cc);
        s->hpk[0] = a1;
        s->hpk[1] = 2.0f * (cc * cc - 1.0f) * a1;
        s->hpk[2] = (1.0f - 1.41421356f * cc + cc * cc) * a1;
    }
    const float h0 = s->hpk[0] * 2.0f, h1 = s->hpk[1], h2 = s->hpk[2];
#if S1C_RVB && S1C_RVB_DEC > 1
    float ra[2] = {s->ra[0],s->ra[1]};
    float r0[2] = {s->r0[0],s->r0[1]}, r1[2] = {s->r1[0],s->r1[1]};
    int rk = s->rk;
#endif
#if DNBOX_DIAG_S1_ROOM_INLINE_HP
#define highpass room_span_highpass
#else
    __typeof__(&s1u_hp2) const highpass = S1_SETUP_ENTRY(s1u_hp2);
#endif
#if WAP_L0
    __typeof__(&s1u_widen_run) const widen_tick = S1_SETUP_ENTRY(s1u_widen_run);
#endif
#if DNBOX_DIAG_S1_PACKED_COMP
    const s1_comp_pair_fn refresh = FM1_RENDER_ENTRY(s1u_comp_pair_refresh);
    const s1_comp_pair_fn advance = FM1_RENDER_ENTRY(s1u_comp_pair_advance);
#endif
    for (unsigned j = 0; j < count; ++j) {
        const unsigned f = first + j;
        float mL = inl[j], mR = inr[j], L, R;
        int cu = (f & 3) == 0;
#if DNBOX_DIAG_COMP_STEREO_SPLIT
#if DNBOX_DIAG_S1_PACKED_COMP
        const s1_comp_pair_fn comp_stereo =
            cu ? refresh : advance;
#else
        void (*const comp_stereo)(float [2][4], float *, float *, const s1u_cc *) =
            cu ? FM1_RENDER_ENTRY(s1u_comp_st_refresh) : FM1_RENDER_ENTRY(s1u_comp_st_advance);
#endif
#endif
        float hl, hr;
#if DNBOX_S1_ROOM_MONO_INPUT && !S1C_BUSFX
        union { float f; uint32_t u; } mkL={.f=mL},mkR={.f=mR};
        if (room_twin && mkL.u != mkR.u) {
            memcpy(s->hp_y[1],s->hp_y[0],sizeof s->hp_y[0]);
#if !S1C_NO_RVCOMP
            memcpy(s->cmp[1][1],s->cmp[1][0],sizeof s->cmp[1][0]);
#endif
            room_twin=0;
        }
#endif
        hl = highpass(s->hp_y[0], mL, h0, h1, h2);
#if DNBOX_S1_ROOM_MONO_INPUT && !S1C_BUSFX
        hr = room_twin ? hl : highpass(s->hp_y[1], mR, h0, h1, h2);
#else
        hr = highpass(s->hp_y[1], mR, h0, h1, h2);
#endif
#if !S1C_NO_RVCOMP
#if DNBOX_DIAG_COMP_STEREO && S1C_FAST && (!DNBOX_S1_ROOM_MONO_INPUT || DNBOX_DIAG_S1_ROOM_STEREO)
#if DNBOX_S1_ROOM_MONO_INPUT
        if (room_twin) {
            hl = comp(s->cmp[1][0], hl, &cr) * room_in_gain;
            hr = hl;
        } else
#endif
        {
            S1C_COMP_ST(s->cmp[1], &hl, &hr, &cr);
            hl *= room_in_gain; hr *= room_in_gain;
        }
#else
        hl = comp(s->cmp[1][0], hl, &cr) * room_in_gain;
#if DNBOX_S1_ROOM_MONO_INPUT && S1C_FAST
        hr = room_twin ? hl : comp(s->cmp[1][1], hr, &cr) * room_in_gain;
#else
        hr = comp(s->cmp[1][1], hr, &cr) * room_in_gain;
#endif
#endif
#endif
        float wl, wr;
#if S1C_RVB
#if S1C_RVB_DEC > 1
        ra[0] += hl; ra[1] += hr;
        if (++rk >= S1C_RVB_DEC) {
            rk = 0; r0[0] = r1[0]; r0[1] = r1[1];
            rvb_compact(s, ra[0] * (1.0f / S1C_RVB_DEC), ra[1] * (1.0f / S1C_RVB_DEC), &r1[0], &r1[1]);
            ra[0] = ra[1] = 0.0f;
        }
        { float u = (float)rk * (1.0f / S1C_RVB_DEC);
          wl = fm_mac_add(r0[0], r1[0] - r0[0], u);
          wr = fm_mac_add(r0[1], r1[1] - r0[1], u); }
#else
        rvb_compact(s, hl, hr, &wl, &wr);
#endif
#else
        reverb(s, hl, hr, &wl, &wr);
#endif
#if S1C_HFR && S1C_RVB_DEC > 1 && S1C_HFR_RV
        if (s->rvb_fbt != s->t[RVFB] || s->hr_norm == 0.0f) {
            float fb = s->t[RVFB]; s->rvb_fbt = fb;
            s->rt_a = fb > 0.0f ? powf(fb, 2.0f / (FITV(s)[1] * 0.068390f * s->sr)) : 0.0f;
            bq_hp(&s->hr, S1C_HFR_FC * s->sr / (float)S1C_RVB_DEC, s->sr); s->hr_norm = bq_norm(s, &s->hr);
        }
        { float a = s->rt_a, b = 1.0f - a;
          float xl = bq_run(&s->hr, s->zra[0], hl), xr = bq_run(&s->hr, s->zra[1], hr);
          float ehf = 0.5f * (xl * xl + xr * xr), ein = 0.5f * (hl * hl + hr * hr) - ehf, eo = 0.5f * (wl * wl + wr * wr);
          s->rt_in = a * s->rt_in + b * (ein > 0.0f ? ein : 0.0f); s->rt_out = a * s->rt_out + b * eo; s->rt_hfin = a * s->rt_hfin + b * ehf;
          float g = s->rt_in > 1e-20f ? sqrtf(s->rt_out / s->rt_in * s->rt_hfin) * s->hr_norm * S1C_HFR_RG : 0.0f;
          wl += g * bq_run(&s->hr, s->zrs[0], hfr_noise(s)); wr += g * bq_run(&s->hr, s->zrs[1], hfr_noise(s)); }
#endif
#if !S1C_NO_RVCOMP
#if DNBOX_DIAG_COMP_STEREO && S1C_FAST
        S1C_COMP_ST(s->cmp[2], &wl, &wr, &cw);
        wl *= room_out_gain; wr *= room_out_gain;
#else
        wl = comp(s->cmp[2][0], wl, &cw) * room_out_gain; wr = comp(s->cmp[2][1], wr, &cw) * room_out_gain;
#endif
#endif
#if DNBOX_DIAG_S1_ROOM_MOD_TILES
        const float room_wet = wet_values[j & wet_mask];
        const float room_dry = 1.0f - room_wet;
#endif
        L = fm_mac_add(room_dry * mL, room_wet, wl) * 2.0f * vol;
        R = fm_mac_add(room_dry * mR, room_wet, wr) * 2.0f * vol;
#if DNBOX_DIAG_COMP_STEREO && S1C_FAST
        S1C_COMP_ST(s->cmp[0], &L, &R, &cm);
        L *= main_gain; R *= main_gain;
#else
        L = comp(s->cmp[0][0], L, &cm) * main_gain; R = comp(s->cmp[0][1], R, &cm) * main_gain;
#endif
        /* widen: the right channel through three allpasses, crossfaded */
#if WAP_L0
        R = widen_tick(&s->wid, R, widen);
#else
        {
#if defined S1C_WIDEN_FLOAT
            float wd = s->wbuf[s->wpos]; s->wbuf[s->wpos] = R;
#else
            float wd = h16_get(s->wbuf[s->wpos]); s->wbuf[s->wpos] = h16_put(R);
#endif
            if (++s->wpos >= s->wlen) s->wpos = 0;
            R += widen * (wd - R);
        }
#endif
        outl[j] = L; outr[j] = R;
    }
#if S1C_RVB && S1C_RVB_DEC > 1
    s->rk = rk;
    s->ra[0] = ra[0];s->ra[1] = ra[1];
    s->r0[0] = r0[0];s->r0[1] = r0[1];
    s->r1[0] = r1[0];s->r1[1] = r1[1];
#endif
    span->room_twin = room_twin;
#undef cm
#undef cr
#undef cw
#if DNBOX_DIAG_S1_ROOM_INLINE_HP
#undef highpass
#endif
#undef room_committed_only
}
#endif

FM1_RENDER_CODE(s1c_render) void s1c_render(s1c *s, float *outl, float *outr, unsigned n)
{
    unsigned f, i;
#if DNBOX_DIAG_S1_KR16
    /* A live edit or next-block change sees the original eight-frame grid. */
    for (i = 0; i < S1C_VOICES; ++i)
        if (s->v[i].kc > S1C_KR) s->v[i].kc -= S1C_KR;
#endif
    int mono = s->t[MONO] > 0.0f;
    if (mono) {
        s1c_voice *voice = &s->v[0];
        /* The mono voice is reused. Both envelopes must observe the falling
         * gate before a quiet voice is cleared, so the next key can attack. */
        if (voice->stage == 2 && voice->amp < 0.01f && !voice->ea.prev && !voice->ef.prev)
            voice_clear(voice);
    }
    else for (i = 0; i < S1C_VOICES; i++) if (s->v[i].stage == 2 && s->v[i].amp < 0.01f) voice_clear(&s->v[i]);
    float c2 = s->port_c2, c1 = 1.0f - c2;
#if DNBOX_DIAG_STEADY_VOICE
    if (S1_SETUP_ENTRY(prepare_voice)(s, c1, c2, n)) s1c_prepared_frames += n;
#endif
#if DNBOX_DIAG_S1_PLANNED_SERIAL || DNBOX_DIAG_S1_DYNAMIC_SERIAL
    const uint32_t serial_plan = prepared_serial_plan(s);
#endif
    param_dirty(s);
#if S1C_LIVE_DELAY
    if (s->dly_dirty && n) dly_retime(s, n);
#endif
    const float l1_step = P(L1R) / s->sr, l2_step = P(L2R) / s->sr;
#if DNBOX_S1_SKIP_FIXED && S1C_FAST && S1C_CSM && S1C_NO_SEQ
    /* Parameters and coefficients do not change within this render call.
     * Omit only exact binary32 fixed points, including the sign of zero.
     * Preserve the original expression and the order for every moving slot. */
    uint8_t moving[sizeof s1c_smid];
    unsigned moving_n = 0;
    for (i = 0; i < sizeof s1c_smid; ++i) {
        float next = fm_mac_add(c1 * s->t[s1c_smid[i]], c2, s->c[i]);
        if (memcmp(&next, &s->c[i], sizeof next) != 0)
            moving[moving_n++] = (uint8_t)i;
    }
#endif
#if S1C_SILENT_ADVANCE
    /* Keep the complete idle path available in either lease state. Its
     * helpers are intentionally outside the permanent render island. */
    if (FM1_DELAY_ENTRY(silent_eligible)(s, c1, c2, n)) {
        FM1_DELAY_ENTRY(silent_advance)(s, outl, outr, n, c1, c2, l1_step, l2_step, moving, moving_n);
        return;
    }
#endif
#if DNBOX_DIAG_STEADY_VOICE
#if S1_GENERIC_MORPH_CACHE
    /* Both split renderers require I1/I2 to be exact smoothing fixed points.
     * Populate the per-engine cache before a split makes its state copy. */
    if (!s->prepared_voice.active) {
        /* These mode selectors are not smoothed. The serial owner installs
         * new edits between spans, before copying any worker state. */
        s->prepared_voice.filter_type = (int)P(FTYPE);
        s->prepared_voice.mode_flags = (P(MONO) > 0.0f) |
            ((P(BLE) > 0.0f) << 1) | ((P(SUBSQ) != 0.0f) << 2);
        static const uint8_t routes[] = {LPITCH, LDET, LFM, LMIX, LRES, LCUT, LFENV, LDEC, LNOISE};
        for (unsigned j = 0; j < sizeof routes; ++j) {
            /* Unsmoothed selectors. Preserve the nonzero invalid LDET
             * branch as well: code 4 takes the original out-of-range value. */
            const int k = (int)s->t[routes[j]];
            const unsigned v = (unsigned)k <= 3 ? (unsigned)k : 4;
            s->prepared_voice.mode_flags |= v << (3 + 3*j);
        }
        const float sc = P(PITCH_SCALE), de = P(DET2), tr = P(KTRK);
        if (P(MONO) == 0.0f && P(LPITCH) == 0.0f && P(LDET) == 0.0f && tr == 0.0f &&
            stable_float_equal(tr, fm_mac_add(c1 * s->t[KTRK], c2, tr)) &&
            stable_float_equal(sc, fm_mac_add(c1 * s->t[PITCH_SCALE], c2, sc)) &&
            stable_float_equal(de, fm_mac_add(c1 * s->t[DET2], c2, de)))
            s->prepared_voice.mode_flags |= 0x80000000u;
        const float as = P(AS), fs = P(FS);
        const int fixed_env = stable_float_equal(as, fm_mac_add(c1 * s->t[AS], c2, as)) &&
                              stable_float_equal(fs, fm_mac_add(c1 * s->t[FS], c2, fs));
        for (unsigned j = 0; j < S1C_VOICES; ++j) {
            s1c_voice *v = &s->v[j];
            v->fold_stage = 0;
            /* No in-render sequencer; a held voice in decay has no mode
             * edge before the next span. Match its two original recurrences. */
            if (fixed_env && v->stage == 1 && v->gate == 1.0f &&
                v->ea.prev == 1.0f && v->ef.prev == 1.0f &&
                v->ea.mode == E_DEC && v->ef.mode == E_DEC) {
                v->amp_drive = (1.0f - v->ea.a) * as;
                v->filter_drive = (1.0f - v->ef.a) * fs;
                v->fold_stage = 3;
            }
        }
        morph_decode(P(I1), &s->prepared_voice.osc_kind[0], &s->prepared_voice.osc_frac[0]);
        morph_decode(P(I2), &s->prepared_voice.osc_kind[1], &s->prepared_voice.osc_frac[1]);
    }
#endif
    if ((int)P(FTYPE) == 1) s->prepared_voice.blend[0] = -1.0f;
    /* SEMI1/2 are block-stable, including in the generic voice path. */
    const int sem1 = (int)P(SEMI1), sem2 = (int)P(SEMI2);
    s->prepared_voice.semitone[0] = sem1 ? exp2f(sem1 / 12.0f) : 1.0f;
    s->prepared_voice.semitone[1] = sem2 ? exp2f(sem2 / 12.0f) : 1.0f;
#endif
#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
#if !DNBOX_S1_SKIP_FIXED || !S1C_FAST || !S1C_CSM || !S1C_NO_SEQ || S1C_BUSFX
#error "Fixed wet coefficients require the compact fixed-point control scan"
#endif
    const int wet_coeffs_fixed = moving_n == 0;
#if DNBOX_DIAG_S1_WET_DEPENDENCY_GATE
    const unsigned wet_flags = wet_coeffs_fixed ? 3u : FM1_XIP_ENTRY(wet_dependency_flags)(s, c1, c2);
    const int ph_coeffs_fixed = wet_flags & 1u;
    const int room_coeffs_fixed = wet_flags & 2u;
#else
    const int ph_coeffs_fixed = wet_coeffs_fixed;
    const int room_coeffs_fixed = wet_coeffs_fixed;
#endif
    const float crush_log = wet_coeffs_fixed && n ? log2f(P(BCSR)) : 0.0f;
    const float ph_step = ph_coeffs_fixed && P(PHMIX) != 0.0f ? 0.10472f * P(PHRATE) / s->sr : 0.0f;
    const float ph_gain = ph_coeffs_fixed && P(PHMIX) != 0.0f ? expf(-3.14159f * P(PHW) / s->sr) : 0.0f;
#endif
    s1c_cc cm, cr, cw;   /* compressor parameters are not smoothed: coefficients once per block */
    comp_coef(&cm, P(CMR), P(CMT), P(CMA), P(CMREL), s->sr);
#if !S1C_BUSFX
#if !S1C_NO_RVCOMP
    comp_coef(&cr, P(CRR), P(CRT), P(CRA), P(CRREL), s->sr);
    comp_coef(&cw, P(CWR), P(CWT), P(CWA), P(CWREL), s->sr);
#endif
#endif
    (void)cr; (void)cw;
#if DNBOX_DIAG_S1_ROOM_COMMITTED && S1C_RVB && !S1C_BUSFX
    const int room_committed_only = s1u_rvb_committed_only(&s->rv);
#endif
#if !S1C_BUSFX && S1C_FAST
    static const float silent_dlp[2][5] = {{0}};
    int delay_ladders_silent = memcmp(s->dlp, silent_dlp, sizeof s->dlp) == 0;
#endif
#if DNBOX_DIAG_CENTERED_FX && S1C_FAST && S1C_NO_SEQ && !S1C_BUSFX
    /* Centered pan and bypassed phaser stay fixed until the next call.
     * Their dry channels then share the same sample and phase advance. */
    const int centered = P(PANA) == 0.0f && s->t[PANA] == 0.0f &&
        P(PHMIX) == 0.0f && s->t[PHMIX] == 0.0f &&
        s->pan_ph >= 0.0f && s->pan_ph < 1.0f && c2 >= 0.0f && c2 <= 1.0f;
    const int delay_input_twin = centered && P(FTYPE) == 0.0f &&
        !memcmp(s->dlp[0], s->dlp[1], sizeof s->dlp[0]);
#endif
#if DNBOX_S1_ROOM_MONO_INPUT && !S1C_BUSFX && S1C_FAST
    int room_twin = !memcmp(s->hp_y[0], s->hp_y[1], sizeof s->hp_y[0])
#if !S1C_NO_RVCOMP
        && !memcmp(s->cmp[1][0], s->cmp[1][1], sizeof s->cmp[1][0])
#endif
        ;
#endif
#if DNBOX_DIAG_S1_ROOM_SPAN
    /* Final buffers temporarily hold the dry and Delay mix. Reject overlapping
     * planes so the temporary writes cannot change the interleaved API result. */
    const uintptr_t lp = (uintptr_t)outl, rp = (uintptr_t)outr;
    const uintptr_t spacing = lp < rp ? rp - lp : lp - rp;
    const int room_tile_ok = n >= 16 && n <= 256 && spacing >= n * sizeof *outl &&
                             room_coeffs_fixed;
    const int defer_room = room_tile_ok && P(LRVMIX) == 0.0f;
#if DNBOX_DIAG_S1_ROOM_MOD_TILES
    float room_wet_tile[8];
    const int mod_room = room_tile_ok && !defer_room;
#endif
    s1_room_span span = {
        .cm = cm, .wet_coeffs_fixed = room_coeffs_fixed, .room_twin = room_twin,
#if DNBOX_DIAG_S1_ROOM_MOD_TILES
        .wet_values = mod_room ? room_wet_tile : 0,
#endif
#if !S1C_NO_RVCOMP
        .cr = cr, .cw = cw,
#endif
#if DNBOX_DIAG_S1_ROOM_COMMITTED
        .room_committed_only = room_committed_only,
#endif
    };
#endif
#if DNBOX_S1_WORK_SPLIT && S1C_FAST && S1C_KR > 1 && S1C_CSM && S1C_NO_SEQ
    s1c_split *work=split_area;
    unsigned split_at=0, split_ready=0;
#if DNBOX_S1_LAZY_PEER
    unsigned split_next = 0;
#endif
    int split_live=0;
#if DNBOX_S1_PREFILL_LOWER && DNBOX_S1_COMMIT_TILE
    unsigned lower_at=0, lower_end=0;
#if DNBOX_DIAG_S1_PREPARED_BLOCK
    int serial_tile = 0;
#endif
#if DNBOX_DIAG_S1_NOKR_DRY_TILE
    unsigned dry_end = 0, dry_retry = 0;
    const int dry_tile_enabled = s->prepared_voice.active == 2
#ifdef X0X_HOST
                                 && !s1c_disable_nokr_dry_tile
#endif
                                 ;
#endif
    float lower_term[S1C_COMMIT_N];
    s1u_lfo lower_lfo[S1C_COMMIT_N][2];
#endif
    if (work && (n < 16 || !S1_SETUP_ENTRY(voice_controls_stable)(s, c1, c2, 3u))) work = 0;
#if S1C_SPLIT_NOISE
    const int split_noise = work && P(NOISEV) != 0.0f;
    s1c_noise_jump upper_jump;
    uint32_t lower_rnd[S1C_COMMIT_N];
    if (split_noise) upper_jump = split_noise_jump(s, DNBOX_S1_SPLIT_START, S1C_VOICES);
#endif
#if !DNBOX_S1_COMMIT_TILE
    const int split_mod = work && split_lfo_active(s);
    s1u_lfo split_seed[2];
#endif
#endif
    for (f = 0; f < n; f++) {
#if DNBOX_S1_WORK_SPLIT && S1C_FAST && S1C_KR > 1 && S1C_CSM && S1C_NO_SEQ
#if DNBOX_S1_LAZY_PEER
        if (work && !split_live && f == split_next) {
            if (split_claim && (n-f<16 || !split_claim())) {
                split_next = n-f<16 ? n : f+8;
            } else {
                split_claim = 0;
#else
        if (work && !split_live && (f%S1C_SPLIT_SPAN)==0) {
#endif
            split_at=f;
#if !DNBOX_S1_COMMIT_TILE
            if (split_mod) memcpy(split_seed, s->lfo, sizeof split_seed);
#endif
            memcpy(&work->copy,s,sizeof *s);
            work->len=n-f<S1C_SPLIT_SPAN?n-f:S1C_SPLIT_SPAN;
            work->ready=split_ready=0;
#if DNBOX_S1_COMMIT_TILE
            work->released=0;
#endif
            plat_cpu2_sync();
            split_live=plat_cpu2_run(FM1_RENDER_ENTRY(split_upper),0);
            if (!split_live) work=0;
#if DNBOX_S1_LAZY_PEER
            split_next = f + (n-f<S1C_SPLIT_SPAN?n-f:S1C_SPLIT_SPAN);
            }
#endif
        }
#endif

#if S1C_FAST
        int cu = (f & 3) == 0;
#if DNBOX_DIAG_COMP_STEREO_SPLIT
#if DNBOX_DIAG_S1_PACKED_COMP
        const s1_comp_pair_fn comp_stereo =
            cu ? FM1_RENDER_ENTRY(s1u_comp_pair_refresh) : FM1_RENDER_ENTRY(s1u_comp_pair_advance);
#else
        void (*const comp_stereo)(float [2][4], float *, float *, const s1u_cc *) =
            cu ? FM1_RENDER_ENTRY(s1u_comp_st_refresh) : FM1_RENDER_ENTRY(s1u_comp_st_advance);
#endif
#endif
#if DNBOX_S1_SKIP_FIXED && S1C_CSM && S1C_NO_SEQ
        for (unsigned k = 0; k < moving_n; ++k) {
            i = moving[k];
            s->c[i] = fm_mac_add(c1 * s->t[s1c_smid[i]], c2, s->c[i]);
#if S1_GENERIC_MORPH_CACHE
            /* Compact smoother slots 0 and 1 map to I1 and I2. */
            if (i <= 1u && !s->prepared_voice.active)
                morph_decode(s->c[i], &s->prepared_voice.osc_kind[i], &s->prepared_voice.osc_frac[i]);
#endif
        }
#elif S1C_CSM
        for (i = 0; i < (int)sizeof s1c_smid; i++) s->c[i] = fm_mac_add(c1 * s->t[s1c_smid[i]], c2, s->c[i]);
#else
        for (i = 0; i < s1c_nsm; i++) { unsigned q = s1c_sm[i]; s->c[q] = c1 * s->t[q] + c2 * s->c[q]; }
#endif
#else
        for (i = 0; i < 150; i++) if (smoothed(i)) s->c[i] = c1 * s->t[i] + c2 * s->c[i];
#endif
        float gh = P(GLIDE);
        if (gh != s->glide_h) { s->glide_h = gh; s->glide_c2 = gh > 0.0f ? powf(0.5f, 1.0f / (s->sr * gh)) : 0.0f; }
        s->monos = (1.0f - s->glide_c2) * s->monof + s->glide_c2 * s->monos;
        if (P(MONO) != (float)s->mono_prev) {
            s->mono_prev = (uint8_t)P(MONO);
            for (i = 0; i < S1C_VOICES; i++) voice_clear(&s->v[i]);
            s->nlast = 0; s->prev_held = 0;
#if !S1C_BUSFX
#if S1C_EXT
            s->ddec = 0;     /* re-partition (clears the lines) */
#else
            for (i = 0; i < 4; i++) { memset(s->dl[i].buf, 0, sizeof s->dbuf[0]); s->dl[i].prev = 0.0f; }
#endif
#endif
        }
        /* LFOs */
        float lc2 = s->lfo_c2;
#if DNBOX_S1_PREFILL_LOWER && DNBOX_S1_COMMIT_TILE
        if (f<lower_end) copy_lfo_pair(s->lfo, lower_lfo[f-lower_at]);
        else
#endif
        {
            FM1_RENDER_ENTRY(s1u_lfo_tick)(&s->lfo[0], l1_step, (int)P(L1I), P(L1A), lc2);
            FM1_RENDER_ENTRY(s1u_lfo_tick)(&s->lfo[1], l2_step, (int)P(L2I), P(L2A), lc2);
        }
#if !S1C_NO_SEQ
        sequencer(s);
#endif
        float y = 0.0f;
#if DNBOX_S1_WORK_SPLIT && S1C_FAST && S1C_KR > 1 && S1C_CSM && S1C_NO_SEQ
        int consumed=0;
#if DNBOX_DIAG_S1_NOKR_DRY_TILE
        if (dry_tile_enabled && !split_live && f >= lower_end && f >= dry_end && f >= dry_retry) {
            /* The ordinary lazy lease is checked before each sample. A dry
             * tile must retire before that original attempt can start. */
            const unsigned end = work && split_next < n ? split_next : n;
            const unsigned room = end - f;
            if (room >= 4) {
                const int span = S1_SETUP_ENTRY(nokr_dry_span)(s, room);
                if (span >= 4) {
                    lower_at = f;
                    dry_end = f + (unsigned)span;
                    S1_SETUP_ENTRY(nokr_dry_tile)(s, lower_term, (unsigned)span);
                } else
                    dry_retry = f + (unsigned)(-span);
            } else
                dry_retry = end;
        }
        if (f < dry_end) {
            y = lower_term[f - lower_at];
            consumed = 1;
        }
#endif
#if DNBOX_S1_PREFILL_LOWER && DNBOX_S1_COMMIT_TILE
        /* Before waiting for the peer, advance only lower voices. Eligibility
         * freezes their coefficient inputs and excludes mono and sequencer
         * events within this render span.
         * Preserve the official current LFO for the serial insert effects. */
#if DNBOX_DIAG_S1_PREPARED_BLOCK
        if (!split_live && f >= lower_end && s->prepared_voice.active == 2) {
            unsigned end = n;
            if (work && split_next < end) end = split_next;
            unsigned count = end - f;
            if (count > S1C_COMMIT_N) count = S1C_COMMIT_N;
            if (count > 1) {
                lower_at = f;
                lower_end = f + count;
                serial_tile = 1;
                serial_prepared_tile(s, count, l1_step, l2_step, lower_term, lower_lfo, lower_rnd);
            }
        }
#endif
        if (split_live && f>=lower_end) {
#if DNBOX_DIAG_S1_PREPARED_BLOCK
            serial_tile = 0;
#endif
            unsigned left=work->len-(f-split_at);
            unsigned count=left<S1C_COMMIT_N?left:S1C_COMMIT_N;
            lower_at=f; lower_end=f+count;
            copy_lfo_pair(lower_lfo[0], s->lfo);
            for(unsigned k=0;k<count;++k) {
                if(k) {
                    split_lfo_tick(s,s->lfo,l1_step,l2_step);
                    copy_lfo_pair(lower_lfo[k], s->lfo);
                }
                float term=0.0f;
                for(unsigned j=0;j<DNBOX_S1_SPLIT_START;++j)
                    if(s->v[j].stage) term+=voice_run(s,&s->v[j]);
                lower_term[k]=term;
#if S1C_SPLIT_NOISE
                if (split_noise) {
                    lower_rnd[k] = s->rnd;
                    s->rnd = noise_skip(s->rnd, upper_jump);
                }
#endif
            }
            copy_lfo_pair(s->lfo, lower_lfo[0]);
        }
        if (f < lower_end) {
            y = lower_term[f-lower_at];
#if DNBOX_DIAG_S1_PREPARED_BLOCK
            if (serial_tile) {
                s->rnd = lower_rnd[f-lower_at];
                consumed = 1;
            } else
#endif
#if S1C_SPLIT_NOISE
            /* Serial fallback starts just after the lower draws for this frame. */
            if (split_noise) s->rnd = lower_rnd[f-lower_at];
#endif
        }
#endif
        if (split_live) {
            const unsigned q=f-split_at;
            unsigned spin=0;
            const uint32_t started=q<split_ready?0:plat_ticks24();
            while (q>=split_ready) {
                if ((++spin&15u)==0 && plat_ticks24()-started>24000u) break;
                int busy=plat_cpu2_busy();
#if DNBOX_S1_COMMIT_TILE
                split_ready=S1CT_LOAD(work->ready);
                plat_cpu2_sync();
#else
                split_ready=work->ready;
#endif
                if (q<split_ready) break;
                if (busy<=0) break;
            }
            if(q>=split_ready) {
                /* Re-run just the private upper voices from the untouched
                 * original state; earlier consumed terms were equivalent. */
                (void)plat_cpu2_wait();
#if DNBOX_S1_COMMIT_TILE
                if(q) {
                    const s1c_commit_tile *prev=&work->tile[((q-1u)/S1C_COMMIT_N)&1u];
                    memcpy(s->v+DNBOX_S1_SPLIT_START,prev->post,sizeof prev->post);
                }
#else
                split_recover(s, q, split_mod ? split_seed : 0);
#endif
                split_live=0;
                work=0;
            }
            if(split_live) {
                consumed=1;
#if !(DNBOX_S1_PREFILL_LOWER && DNBOX_S1_COMMIT_TILE)
                for(unsigned j=0;j<DNBOX_S1_SPLIT_START;j++)
                    if(s->v[j].stage) y+=voice_run(s,&s->v[j]);
#endif
#if DNBOX_S1_COMMIT_TILE
                const s1c_commit_tile *slot=&work->tile[(q/S1C_COMMIT_N)&1u];
                if(q && !(q%S1C_COMMIT_N)) {
                    plat_cpu2_sync(); S1CT_STORE(work->released,q); plat_cpu2_sync();
                }
                for(unsigned j=0;j<S1C_SPLIT_UPPER;j++)
                    if(s->v[DNBOX_S1_SPLIT_START+j].stage) y+=slot->term[q%S1C_COMMIT_N][j];
#if S1C_SPLIT_NOISE
                if (split_noise) s->rnd = noise_skip(s->rnd, upper_jump);
#endif
                if(q+1==work->len) {
                    int finished=plat_cpu2_wait();
                    memcpy(s->v+DNBOX_S1_SPLIT_START,slot->post,sizeof slot->post);
#else
                for(unsigned j=0;j<S1C_SPLIT_UPPER;j++)
                    if(s->v[DNBOX_S1_SPLIT_START+j].stage) y+=work->term[q][j];
                if(q+1==work->len) {
                    int finished=plat_cpu2_wait();
                    if (!finished) memcpy(s->v+DNBOX_S1_SPLIT_START,work->copy.v+DNBOX_S1_SPLIT_START,S1C_SPLIT_UPPER*sizeof *s->v);
                    else split_recover(s, q+1, split_mod ? split_seed : 0);
#endif
                    split_live=0;
                    if (finished) work=0;
                }
            }
        }
        if(!consumed) {
#endif
#if DNBOX_DIAG_S1_PLANNED_SERIAL || DNBOX_DIAG_S1_DYNAMIC_SERIAL
        if (serial_plan) {
            unsigned first = f < lower_end ? DNBOX_S1_SPLIT_START : 0;
            y = S1_SETUP_ENTRY(render_serial_plan)(s, s->v + first, serial_plan >> (2 * first), y);
        } else
#endif
        if (P(MONO) > 0.0f) { if (s->v[0].root != -1 && s->v[0].stage) y = voice_run(s, &s->v[0]); }
#if DNBOX_DIAG_S1_SAMPLE_GROUP
        else if (!s->prepared_voice.active
#if DNBOX_S1_PREFILL_LOWER && DNBOX_S1_COMMIT_TILE
                 && f >= lower_end
#endif
        )
            y = S1_GENERIC_ENTRY(voice_run_generic)(s, s->v, 1, y);
#endif
        else for (i =
#if DNBOX_S1_PREFILL_LOWER && DNBOX_S1_COMMIT_TILE
                  f<lower_end?DNBOX_S1_SPLIT_START:
#endif
                  0; i < S1C_VOICES; i++)
            if (s->v[i].root != -1 && s->v[i].stage) y += voice_run(s, &s->v[i]);
#if DNBOX_S1_WORK_SPLIT && S1C_FAST && S1C_KR > 1 && S1C_CSM && S1C_NO_SEQ
        }
#endif

        /* bitcrush (sample-and-hold), tremolo */
#if S1C_FAST
        if ((f & 7) == 0)
#endif
        {
#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
            float bsr = (wet_coeffs_fixed ? crush_log : log2f(P(BCSR))) + 4.0f * lfo01(s, P(LBC));
#else
            float bsr = log2f(P(BCSR)) + 4.0f * lfo01(s, P(LBC));
#endif
            S1_SETUP_ENTRY(s1u_crush_clock)(&s->crush, clampf(exp2f(bsr), 2048.0f, 48000.0f), s->sr);
        }
        y = S1_SETUP_ENTRY(s1u_crush_run)(&s->crush, y);
        y *= lfo10(s, P(LTREM));
        /* autopan, equal power */
        float L, R;
#if DNBOX_DIAG_CENTERED_FX && S1C_FAST && S1C_NO_SEQ && !S1C_BUSFX
        if (centered) {
            s->pan_ph += P(PANF) / s->sr;
            if (s->pan_ph >= 1.0f) s->pan_ph -= 1.0f;
            /* Exact table entries for angles pi/4 and 3pi/4. */
            L = R = y * 0.707106769f;
        } else
#endif
        {
            s1u_autopan(&s->pan_ph, y, P(PANF), P(PANA), s->sr, &L, &R);
#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
            if (ph_coeffs_fixed)
                s1u_phaser_fixed(&s->ph, &L, &R, P(PHMIX), ph_step, ph_gain, P(PHFB), s->sr);
            else
#endif
            s1u_phaser_run(&s->ph, &L, &R, P(PHMIX), P(PHRATE), P(PHW), P(PHFB), s->sr);
        }
#if !S1C_BUSFX
#if S1C_LIVE_DELAY
        float mL = L, mR = R;
        if (s->ddec == 0) dly_partition(s);
        if (s->ddec > 0) {
#endif
#if DNBOX_DIAG_S1_DELAY_LADDER_SRAM
#define S1_DELAY_LADDER FM1_RENDER_ENTRY(s1u_ladder)
#define S1_DELAY_LADDER_A FM1_RENDER_ENTRY(s1u_ladder_a)
#else
#define S1_DELAY_LADDER ladder
#define S1_DELAY_LADDER_A ladder_a
#endif
        /* ping-pong delay with tracking low-pass on its input */
        float dL = L, dR = R;
        if (P(FTYPE) == 0.0f) {
#if S1C_FAST
            if ((f & 7) == 0
#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
                /* A constant MONO control can only change the partition
                 * at frame zero, so any admitted first update is there. */
                && (!wet_coeffs_fixed || f == 0)
#endif
            ) {
                float pv = clampf(log2f(P(CUT)), 10.0f, 14.4284f);
                float pc = 1.0f + (pv - 10.0f) * (1.0f / 4.4284f) * (P(DICT) - 1.0f);
                float x = clampf(P(CUT) * pc, 64.0f, 22050.0f) * (2.0f / s->sr);
                s->dl_fc = S1_DELAY_LADDER_A(x > 1.0f ? 1.0f : x);     /* the ladder coefficient, not Hz */
                s1c_fb coefficient = {.f = s->dl_fc};
                if (coefficient.u > 0x3f800000u) delay_ladders_silent = 0;
            }
            /* With positive-zero input and history, both ladder passes return
             * positive zero and leave every history word positive zero. */
            s1c_fb left = {.f = L}, right = {.f = R};
            if (!delay_ladders_silent || (left.u | right.u)) {
                delay_ladders_silent = 0;
                dL = S1_DELAY_LADDER(s->dlp[0], L, s->dl_fc, 0.0f);
#if DNBOX_DIAG_CENTERED_FX && S1C_FAST && S1C_NO_SEQ && !S1C_BUSFX
                dR = delay_input_twin ? dL : S1_DELAY_LADDER(s->dlp[1], R, s->dl_fc, 0.0f);
#else
                dR = S1_DELAY_LADDER(s->dlp[1], R, s->dl_fc, 0.0f);
#endif
            }
#else
            float pv = clampf(log2f(P(CUT)), 10.0f, 14.4284f);
            float pc = 1.0f + (pv - 10.0f) * (1.0f / 4.4284f) * (P(DICT) - 1.0f);
            float fc = clampf(P(CUT) * pc, 64.0f, 22050.0f);
            dL = moog(s->dlp[0], L, fc, 0.0f, s->sr); dR = moog(s->dlp[1], R, fc, 0.0f, s->sr);
#endif
        }
#undef S1_DELAY_LADDER
#undef S1_DELAY_LADDER_A
#ifdef S1C_OPT_A
#if S1C_EXT
#if !S1C_LIVE_DELAY
        if (s->ddec == 0) dly_partition(s);
#endif
        if (0) {
#else
        if (s->ddec == 0) {   /* fit 6T line samples (8-bit) into what the reverb leaves of 158,400 B */
#endif
#ifndef S1C_DLCAP
#define S1C_DLCAP (158400.0f - 2.0f * 28500.0f)
#endif
            float cap = S1C_DLCAP;
            #ifdef S1C_ADPCM
            #if S1C_DLMONO     /* no autopan and no phaser: L and R delay inputs are identical, line B == line A */
            s->dmono = s->t[PANA] == 0.0f && s->t[PHMIX] == 0.0f;
            float need = (s->dmono ? 3.0f : (float)S1C_DLN) * s->t[DLT] * s->sr * s->t[DLON] * s1c_dlbytes[s1c_dlfmt];
#else
            float need = S1C_DLN * s->t[DLT] * s->sr * s->t[DLON] * s1c_dlbytes[s1c_dlfmt];
#endif
#else
            float need = 6.0f * s->t[DLT] * s->sr * s->t[DLON] * S1C_DLB;
#endif
            int want = (int)(need / cap) + 1; if (want > 256) want = 256;
            s->ddec = want;
        }
#endif
        int dd = s->ddec;
#ifndef S1C_DL_FBK
#define S1C_DL_FBK 0.0f
#endif
#ifndef S1C_DL_FBMAX
#define S1C_DL_FBMAX 0.97f
#endif
        /* compact lines lose level per repeat (decimation, interpolation): feedback and wet trim, by ear */
#if DNBOX_DIAG_S1_DELAY_ON_TICK && !S1C_HFR
        /* Only line ticks consume their delay time and feedback. The
         * interpolating frames still accumulate both inputs and advance dk. */
        float oL, oRR;
#define S1_DELAY_TICK_PARAMS() \
        float T = P(DLT) * s->sr / (float)dd; \
        float fbk = P(DLFB) * (1.0f + S1C_DL_FBK * (float)(dd > 1)); \
        if (fbk > S1C_DL_FBMAX) fbk = S1C_DL_FBMAX
#else
        float T = P(DLT) * s->sr / (float)dd, fbk = P(DLFB) * (1.0f + S1C_DL_FBK * (float)(dd > 1)), oL, oRR;
        if (fbk > S1C_DL_FBMAX) fbk = S1C_DL_FBMAX;
#define S1_DELAY_TICK_PARAMS() ((void)0)
#endif
        if (dd > 1) {
        /* lines run at sr / S1C_DLY_DEC: box-filtered input, linearly interpolated output */
#if S1C_DLAA
        if (s->aa_dd != dd) { s->aa_dd = dd; bq_lp(&s->aa, S1C_DLAA * 0.01f * s->sr / (float)dd, s->sr); }
        dL = bq_run(&s->aa, s->zaa[0], dL); dR = bq_run(&s->aa, s->zaa[1], dR);
#endif
        s->da[0] += dL; s->da[1] += dR;
#if S1C_HFR
        if (s->dd_set != dd) { s->dd_set = dd; bq_hp(&s->hd, S1C_HFR_FC * s->sr / (float)dd, s->sr); s->hd_norm = bq_norm(s, &s->hd);
#if S1C_EXT
                               s->e_eb = S1C_EXT_EB;
#else
                               s->e_eb = S1C_HFR_EB;
#endif
#if defined S1C_ADPCM && !S1C_EXT
                               s->e_eb *= s1c_dlfmt == 1 ? 4 : s1c_dlfmt == 2 ? 2 : 1;   /* ~same ring bytes for every format */
#endif
#if S1C_EXT
                               ; }
#else
                               s->e_len = S1C_DLY_LEN / s->e_eb + 4; }
#endif
        float hA = bq_run(&s->hd, s->za[0], dL), hB = bq_run(&s->hd, s->za[1], dR);
        s->e_acc[0] += hA * hA; s->e_acc[1] += hB * hB;
#endif
        if (++s->dk >= dd) {
            S1_DELAY_TICK_PARAMS();
            float iL = s->da[0] / (float)dd, iR = s->da[1] / (float)dd;
            s->dk = 0; s->da[0] = s->da[1] = 0.0f; s->d0[0] = s->d1[0]; s->d0[1] = s->d1[1];
#ifdef S1C_DLCOMP
            float lc = 1.5f - 0.5f / (float)dd;
            s->d1[0] = dl_tick_c(&s->dl[0], iL, 2.0f * T, fbk, lc);
            float r = dl_tick_c(&s->dl[1], iR, 2.0f * T, fbk, 0.0f), f2 = dl_tick_c(&s->dl[2], iR, T, fbk, lc);
            s->d1[1] = dl_tick_c(&s->dl[3], r, T, fbk, lc) + f2;
#else
            s->d1[0] = DL_TICK(&s->dl[0], iL, 2.0f * T, fbk);
#if S1C_DLN == 5      /* C_T(R) + C_T(C_2T(R)) == C_T(R + C_2T(R)): one T line instead of two */
#if S1C_DLMONO
            float r = s->dmono ? s->d1[0] : DL_TICK(&s->dl[1], iR, 2.0f * T, fbk);
#else
            float r = dl_tick(&s->dl[1], iR, 2.0f * T, fbk);
#endif
            s->d1[1] = DL_TICK(&s->dl[3], iR + r, T, fbk);
#else
            float r = dl_tick(&s->dl[1], iR, 2.0f * T, fbk), f2 = dl_tick(&s->dl[2], iR, T, fbk);
            s->d1[1] = dl_tick(&s->dl[3], r, T, fbk) + f2;
#endif
#endif
        }
        { float u = (float)s->dk / (float)dd;
          oL = fm_mac_add(s->d0[0], s->d1[0] - s->d0[0], u);
          oRR = fm_mac_add(s->d0[1], s->d1[1] - s->d0[1], u); }
#if S1C_DLAA
        oL = bq_run(&s->aa, s->zaa[2], oL); oRR = bq_run(&s->aa, s->zaa[3], oRR);
#endif
#if S1C_HFR
        if (s->dk == 0) {    /* one line tick just ran: HF energy through the same comb structure, in energy */
            float inv = 1.0f / (float)dd, f2 = fbk * fbk, ein[3];
            ein[0] = s->e_acc[0] * inv; ein[1] = s->e_acc[1] * inv; ein[2] = ein[1] + s->e_out[1];
            s->e_acc[0] = s->e_acc[1] = 0.0f;
            for (int q = 0; q < 3; q++) s->e_bacc[q] += ein[q] + f2 * s->e_out[q];
            if (++s->e_bn == s->e_eb) {
                for (int q = 0; q < 3; q++) { ENV_PUT(q, s->e_w, s->e_bacc[q] / (float)s->e_eb); s->e_bacc[q] = 0.0f; }
                s->e_bn = 0; if (++s->e_w == s->e_len) s->e_w = 0;
            }
            float now = (float)s->e_w + (float)s->e_bn / (float)s->e_eb - 0.5f, last = (float)s->e_w - 1.0f;
            for (int q = 0; q < 3; q++) {
                float p = now - (q < 2 ? 2.0f * T : T) / (float)s->e_eb;
                if (p > last) p = last;          /* never the block still being filled */
                while (p < 0.0f) p += (float)s->e_len;
                int i0 = (int)p; float fr = p - (float)i0; int i1 = i0 + 1 == s->e_len ? 0 : i0 + 1;
                { float v0 = ENV_GET(q, i0), v1 = ENV_GET(q, i1); s->e_out[q] = v0 + fr * (v1 - v0); }
            }
        }
#if S1C_HFR == 2
        /* excitation: the input's own HF now (right spectrum), decorrelated by short allpasses,
         * scaled to the delayed HF energy over the input's current HF energy */
        {   float hx[2] = {hA, hB};
            for (int q = 0; q < 2; q++) {
                float e = hx[q] * hx[q], *en = &s->en[q];
                *en += (e > *en ? S1C_HFR_ATT : S1C_HFR_REL) * (e - *en);
                float v = hx[q];
                for (int a = 0; a < 2; a++) {
                    static const int16_t al[2][2] = {{23, 41}, {29, 37}};
#if S1C_EXT
                    static const uint8_t ao[2][2] = {{0, 23}, {64, 93}};
                    uint16_t *buf = s->hap + ao[q][a]; int w = s->hapw[q][a];
                    float d = h16_get(buf[w]), u = v + 0.6f * d; buf[w] = h16_put(u); v = d - 0.6f * u;
#else
                    float *buf = s->hap[q][a]; int w = s->hapw[q][a];
                    float d = buf[w], u = v + 0.6f * d; buf[w] = u; v = d - 0.6f * u;
#endif
                    s->hapw[q][a] = w + 1 == al[q][a] ? 0 : w + 1;
                }
                float g;
                if ((f & 7) == 0) {
                    g = *en > 1e-14f ? sqrtf(s->e_out[q ? 2 : 0] / *en) : 0.0f;
                    if (g > S1C_HFR_GMAX) g = S1C_HFR_GMAX;
                    s->hg[q] = g;
                } else g = s->hg[q];
                if (q) oRR += g * v; else oL += g * v;
            }
        }
#else
        oL += sqrtf(s->e_out[0]) * s->hd_norm * bq_run(&s->hd, s->zs[0], hfr_noise(s));
        oRR += sqrtf(s->e_out[2]) * s->hd_norm * bq_run(&s->hd, s->zs[1], hfr_noise(s));
#endif
#endif
        } else {
        S1_DELAY_TICK_PARAMS();
        oL = DL_TICK(&s->dl[0], dL, 2.0f * T, fbk);
        #if S1C_DLMONO
        float oR = s->dmono ? oL : DL_TICK(&s->dl[1], dR, 2.0f * T, fbk);
#else
        float oR = dl_tick(&s->dl[1], dR, 2.0f * T, fbk);
#endif
#if S1C_DLN == 5
        oRR = DL_TICK(&s->dl[3], dR + oR, T, fbk);
#else
        float oF = dl_tick(&s->dl[2], dR, T, fbk);
        oRR = dl_tick(&s->dl[3], oR, T, fbk) + oF;
#endif
        }
#undef S1_DELAY_TICK_PARAMS
        float dm = P(DLMIX) * P(DLON);
        if (dd > 1) { oL *= S1C_DL_WET; oRR *= S1C_DL_WET; }
#if !S1C_LIVE_DELAY
        float mL, mR;
#endif
        mL = fm_mac_add((1.0f - dm) * L, dm, oL);
        mR = fm_mac_add((1.0f - dm) * R, dm, oRR);
#if S1C_LIVE_DELAY
        }
#endif
#if DNBOX_DIAG_S1_ROOM_SPAN
        if (defer_room) {
            outl[f] = mL;
            outr[f] = mR;
            continue;
        }
#endif
#if DNBOX_DIAG_S1_ROOM_SPAN
#if DNBOX_DIAG_S1_ROOM_MOD_TILES
        if (mod_room) {
            /* The producer's LFO has already ticked. Capture the original
             * rounded wet gain and consume it in the same frame order, never
             * across a parameter, buffer or render-call boundary. */
            outl[f] = mL;
            outr[f] = mR;
            room_wet_tile[f & 7u] = P(RVMIX) * P(RVON) * lfo10(s, P(LRVMIX));
            if ((f & 7u) == 7u || f + 1u == n) {
                unsigned first = f & ~7u, count = f - first + 1u;
                finish_room_span(s, &span, outl + first, outr + first,
                                 outl + first, outr + first, first, count);
#if defined(X0X_HOST)
                ++dnbox_room_mod_tiles;
                dnbox_room_mod_frames += count;
#endif
            }
            continue;
        }
#endif
        finish_room_span(s, &span, &mL, &mR, outl + f, outr + f, f, 1);
#else
        /* reverb: high-pass, pre-gain, input compressor, network, wet compressor */
#if S1C_FAST
        if ((f & 7) == 0
#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
            && (!wet_coeffs_fixed || f == 0)
#endif
        ) {
            float cc = tanf(3.14159265f * P(RVHP) / s->sr), a1 = 1.0f / (1.0f + 1.41421356f * cc + cc * cc);
            s->hpk[0] = a1; s->hpk[1] = 2.0f * (cc * cc - 1.0f) * a1; s->hpk[2] = (1.0f - 1.41421356f * cc + cc * cc) * a1;
        }
        float hl, hr;
#if DNBOX_S1_ROOM_MONO_INPUT && !S1C_BUSFX
        union { float f; uint32_t u; } mkL={.f=mL},mkR={.f=mR};
        if (room_twin && mkL.u != mkR.u) {
            memcpy(s->hp_y[1],s->hp_y[0],sizeof s->hp_y[0]);
#if !S1C_NO_RVCOMP
            memcpy(s->cmp[1][1],s->cmp[1][0],sizeof s->cmp[1][0]);
#endif
            room_twin=0;
        }
#endif
        hl = hp2(s->hp_y[0], mL, s->hpk[0] * 2.0f, s->hpk[1], s->hpk[2]);
#if DNBOX_S1_ROOM_MONO_INPUT && !S1C_BUSFX
        hr = room_twin ? hl : hp2(s->hp_y[1], mR, s->hpk[0] * 2.0f, s->hpk[1], s->hpk[2]);
#else
        hr = hp2(s->hp_y[1], mR, s->hpk[0] * 2.0f, s->hpk[1], s->hpk[2]);
#endif
#else
        float hl = buthp(s->hp_y[0], mL, P(RVHP), s->sr) * 2.0f, hr = buthp(s->hp_y[1], mR, P(RVHP), s->sr) * 2.0f;
#endif
#if !S1C_NO_RVCOMP
#if DNBOX_DIAG_COMP_STEREO && S1C_FAST && (!DNBOX_S1_ROOM_MONO_INPUT || DNBOX_DIAG_S1_ROOM_STEREO)
#if DNBOX_S1_ROOM_MONO_INPUT
        if (room_twin) {
            hl = comp(s->cmp[1][0], hl, &cr) * P(CRG);
            hr = hl;
        } else
#endif
        {
            S1C_COMP_ST(s->cmp[1], &hl, &hr, &cr);
            hl *= P(CRG); hr *= P(CRG);
        }
#else
        hl = comp(s->cmp[1][0], hl, &cr) * P(CRG);
#if DNBOX_S1_ROOM_MONO_INPUT && S1C_FAST
        hr = room_twin ? hl : comp(s->cmp[1][1], hr, &cr) * P(CRG);
#else
        hr = comp(s->cmp[1][1], hr, &cr) * P(CRG);
#endif
#endif
#endif
        float wl, wr;
#if S1C_RVB
#if S1C_RVB_DEC > 1
        s->ra[0] += hl; s->ra[1] += hr;
        if (++s->rk >= S1C_RVB_DEC) {
            s->rk = 0; s->r0[0] = s->r1[0]; s->r0[1] = s->r1[1];
            rvb_compact(s, s->ra[0] * (1.0f / S1C_RVB_DEC), s->ra[1] * (1.0f / S1C_RVB_DEC), &s->r1[0], &s->r1[1]);
            s->ra[0] = s->ra[1] = 0.0f;
        }
        { float u = (float)s->rk * (1.0f / S1C_RVB_DEC);
          wl = fm_mac_add(s->r0[0], s->r1[0] - s->r0[0], u);
          wr = fm_mac_add(s->r0[1], s->r1[1] - s->r0[1], u); }
#else
        rvb_compact(s, hl, hr, &wl, &wr);
#endif
#else
        reverb(s, hl, hr, &wl, &wr);
#endif
#if S1C_HFR && S1C_RVB_DEC > 1 && S1C_HFR_RV
        if (s->rvb_fbt != s->t[RVFB] || s->hr_norm == 0.0f) {
            float fb = s->t[RVFB]; s->rvb_fbt = fb;
            s->rt_a = fb > 0.0f ? powf(fb, 2.0f / (FITV(s)[1] * 0.068390f * s->sr)) : 0.0f;
            bq_hp(&s->hr, S1C_HFR_FC * s->sr / (float)S1C_RVB_DEC, s->sr); s->hr_norm = bq_norm(s, &s->hr);
        }
        { float a = s->rt_a, b = 1.0f - a;
          float xl = bq_run(&s->hr, s->zra[0], hl), xr = bq_run(&s->hr, s->zra[1], hr);
          float ehf = 0.5f * (xl * xl + xr * xr), ein = 0.5f * (hl * hl + hr * hr) - ehf, eo = 0.5f * (wl * wl + wr * wr);
          s->rt_in = a * s->rt_in + b * (ein > 0.0f ? ein : 0.0f); s->rt_out = a * s->rt_out + b * eo; s->rt_hfin = a * s->rt_hfin + b * ehf;
          float g = s->rt_in > 1e-20f ? sqrtf(s->rt_out / s->rt_in * s->rt_hfin) * s->hr_norm * S1C_HFR_RG : 0.0f;
          wl += g * bq_run(&s->hr, s->zrs[0], hfr_noise(s)); wr += g * bq_run(&s->hr, s->zrs[1], hfr_noise(s)); }
#endif
#if !S1C_NO_RVCOMP
#if DNBOX_DIAG_COMP_STEREO && S1C_FAST
        S1C_COMP_ST(s->cmp[2], &wl, &wr, &cw);
        wl *= P(CWG); wr *= P(CWG);
#else
        wl = comp(s->cmp[2][0], wl, &cw) * P(CWG); wr = comp(s->cmp[2][1], wr, &cw) * P(CWG);
#endif
#endif
        float rm = P(RVMIX) * P(RVON) * lfo10(s, P(LRVMIX));
        L = fm_mac_add((1.0f - rm) * mL, rm, wl) * 2.0f * P(MVOL);
        R = fm_mac_add((1.0f - rm) * mR, rm, wr) * 2.0f * P(MVOL);
#endif
#else
        /* device: delay and reverb are the shared bus; the part glue reads these send levels */
        s->send_dly = P(DLMIX) * P(DLON);
        s->send_rev = P(RVMIX) * P(RVON) * lfo10(s, P(LRVMIX));
        L *= 2.0f * P(MVOL); R *= 2.0f * P(MVOL);
#endif
#if !DNBOX_DIAG_S1_ROOM_SPAN
#if DNBOX_DIAG_COMP_STEREO && S1C_FAST
        S1C_COMP_ST(s->cmp[0], &L, &R, &cm);
        L *= P(CMG); R *= P(CMG);
#else
        L = comp(s->cmp[0][0], L, &cm) * P(CMG); R = comp(s->cmp[0][1], R, &cm) * P(CMG);
#endif
        /* widen: the right channel through three allpasses, crossfaded */
#if WAP_L0
        R = S1_SETUP_ENTRY(s1u_widen_run)(&s->wid, R, P(WIDEN));
#else
        {
#if defined S1C_WIDEN_FLOAT
            float wd = s->wbuf[s->wpos]; s->wbuf[s->wpos] = R;
#else
            float wd = h16_get(s->wbuf[s->wpos]); s->wbuf[s->wpos] = h16_put(R);
#endif
            if (++s->wpos >= s->wlen) s->wpos = 0;
            R += P(WIDEN) * (wd - R);
        }
#endif
        outl[f] = L; outr[f] = R;
#endif
    }
#if DNBOX_DIAG_S1_ROOM_SPAN
    if (defer_room)
        finish_room_span(s, &span, outl, outr, outl, outr, 0, n);
    room_twin = span.room_twin;
#endif
#if DNBOX_DIAG_CENTERED_FX && S1C_FAST && S1C_NO_SEQ && !S1C_BUSFX
    if (centered) s1c_centered_frames += n;
    if (delay_input_twin) {
        memcpy(s->dlp[1], s->dlp[0], sizeof s->dlp[0]);
        s1c_centered_twin_frames += n;
    }
#endif
#if DNBOX_S1_ROOM_MONO_INPUT && !S1C_BUSFX && S1C_FAST
    if (room_twin) {
        memcpy(s->hp_y[1],s->hp_y[0],sizeof s->hp_y[0]);
#if !S1C_NO_RVCOMP
        memcpy(s->cmp[1][1],s->cmp[1][0],sizeof s->cmp[1][0]);
#endif
    }
#endif
#if DNBOX_DIAG_S1_LATE_FOLD
    s->prepared_voice.late_fold_frames = 0;
#endif
}
