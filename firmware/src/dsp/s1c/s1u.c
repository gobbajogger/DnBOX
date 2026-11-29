/* SPDX-License-Identifier: GPL-3.0-only */
/* Synth One shared units (see s1u.h). The control laws are the compact engine's; moving them here
 * changes no output (checked bit-exact against the inline versions on the device configuration). */
#include "s1u.h"
#ifdef X0X_S1C
#include "s1c_config.h"
#endif
#ifdef S1C_FASTMATH
#if __has_include("../fastmath.h")
#include "../fastmath.h"
#else
#include "fastmath.h"
#endif
#define expf fm_expf
#define exp2f fm_exp2f
#define log2f fm_log2f
#define powf fm_powf
#define sinf fm_sinf
#define cosf fm_cosf
#define fabsf fm_fabsf
#else
#include <math.h>
#endif
#ifndef RVB_DEPTH
#define RVB_DEPTH 4
#endif
#ifndef WAP_G
#define WAP_G 0.6f
#endif
#define S1U_TWO_PI 6.28318530718f

/* ---- ADSR ---- */
static float pole(float t, float sr) { return t <= 0.0f ? 0.0f : expf(-1.0f / (t * sr)); }
float s1u_env_step(s1u_env *e, float gate, float atk, float dec, float sus, float rel, float sr)
{
    if (e->prev < gate && e->mode != S1U_E_DEC) { e->mode = S1U_E_ATK; e->a = pole(atk * 0.6f, sr); }
    else if (e->prev > gate) { e->mode = S1U_E_REL; e->a = pole(rel, sr); }
    e->prev = gate;
    if (e->mode == S1U_E_CLEAR) return 0.0f;
    float x = e->mode == S1U_E_ATK ? gate : gate * sus;
    e->y = (1.0f - e->a) * x + e->a * e->y;
    if (e->mode == S1U_E_ATK && e->y > 0.99f) { e->mode = S1U_E_DEC; e->a = pole(dec, sr); }
    return e->y;
}

/* ---- table sine ---- */
/* Expand the shipped quarter wave once, before the first Synth One render.
 * Standalone unit callers can read the same table values before preparation. */
#include "../../app/plat.h"
static const float sin_q[65] = {
    0.0f, 0.024541229f, 0.0490676761f, 0.0735645667f, 0.0980171412f, 0.122410677f, 0.146730468f, 0.170961887f,
    0.195090324f, 0.219101235f, 0.242980182f, 0.266712755f, 0.290284663f, 0.313681751f, 0.336889863f, 0.359895051f,
    0.382683426f, 0.405241311f, 0.427555084f, 0.449611336f, 0.471396744f, 0.492898196f, 0.514102757f, 0.534997642f,
    0.555570245f, 0.575808167f, 0.59569931f, 0.615231574f, 0.634393275f, 0.653172851f, 0.671558976f, 0.689540565f,
    0.707106769f, 0.724247098f, 0.740951121f, 0.757208824f, 0.773010433f, 0.78834641f, 0.803207517f, 0.817584813f,
    0.831469595f, 0.84485358f, 0.857728601f, 0.870086968f, 0.881921291f, 0.893224299f, 0.903989315f, 0.914209783f,
    0.923879504f, 0.932992816f, 0.941544056f, 0.949528158f, 0.956940353f, 0.963776052f, 0.970031261f, 0.975702107f,
    0.980785251f, 0.985277653f, 0.989176512f, 0.992479563f, 0.99518472f, 0.997290432f, 0.99879545f, 0.999698818f,
    1.0f,
};
static float sin_full[257] X0X_POOL;
static const float *sin_prepared;
static float sin_at(unsigned i)
{
    const unsigned q = i & 63u;
    const float v = sin_q[(i & 64u) ? 64u-q : q];
    return (i & 128u) ? -v : v;
}
void s1u_sine_prepare(void)
{
    if (sin_prepared) return;
    for (unsigned i=0; i<=256; ++i) sin_full[i] = sin_at(i);
    sin_prepared = sin_full;
}
static inline float sine_between(uint32_t ph, float a, float b)
{
    const float f=(float)(ph&0xFFFFFFu)*(1.0f/16777216.0f);
    return a+f*(b-a);
}

/* s1c_init prepares the complete table before it starts either voice lane. */
__attribute__((noinline)) float s1u_sin_ready(uint32_t ph)
{
    const unsigned i=ph>>24;
    return sine_between(ph, sin_full[i], sin_full[i+1]);
}

float s1u_sin(uint32_t ph)
{
    if (sin_prepared) return s1u_sin_ready(ph);
    const unsigned i=ph>>24;
    return sine_between(ph, sin_at(i), sin_at(i+1));
}

/* ---- LFO ---- */
void s1u_lfo_tick(s1u_lfo *l, float step, int shape, float amount, float c2)
{
    l->ph += step; if (l->ph >= 1.0f) l->ph -= 1.0f;
    float ph = l->ph;
    float x = shape == 0 ? s1u_sin((uint32_t)(ph * 4294967296.0f)) :
              shape == 1 ? (ph > 0.5f ? 1.0f : -1.0f) : shape == 2 ? (ph - 0.5f) * 2.0f : (0.5f - ph) * 2.0f;
    l->sm = (1.0f - c2) * x + c2 * l->sm;
    l->o01 = 0.5f * (1.0f + l->sm) * amount; l->o10 = 1.0f - 0.5f * (1.0f - l->sm) * amount;
}

/* ---- filters ---- */
float s1u_ladder_a(float x)
{
    return 1.0f - x * (1.56874466f + x * (-1.73140822f + x * (1.55879259f + x * (-0.711601815f + x * 0.118475673f))));
}
float s1u_ladder(float *h, float in, float A, float fb)
{
    const float last = h[3], feedback=fb*0.5f;
    float v = in-feedback*(last+h[4]);
    const float z1=v+A*(h[0]-v), z2=z1+A*(h[1]-z1);
    const float z3=z2+A*(h[2]-z2), z4=z3+A*(last-z3);
    v = in-feedback*(z4+last);
    const float w1=v+A*(z1-v), w2=w1+A*(z2-w1);
    const float w3=w2+A*(z3-w2), w4=w3+A*(z4-w3);
    h[0]=w1; h[1]=w2; h[2]=w3; h[3]=w4; h[4]=z4;
    return 0.5f*((0.0f+z4)+w4);
}
float s1u_hp2(float *z, float x, float a1, float a4, float a5)
{
    float t = x - a4 * z[0] - a5 * z[1], o = (t - 2.0f * z[0] + z[1]) * a1;
    z[1] = z[0]; z[0] = t;
    return o;
}

/* ---- compressor ---- */
void s1u_comp_coef(s1u_cc *k, float ratio, float thr, float atk, float rel, float sr)
{
    k->s1 = atk > 0.0f ? expf(-2.0f / (sr * atk)) : 0.0f; k->s3 = atk > 0.0f ? expf(-1.0f / (sr * atk)) : 0.0f;
    k->s4 = rel > 0.0f ? expf(-1.0f / (sr * rel)) : 0.0f; k->s2 = (1.0f - k->s1) * (1.0f / ratio - 1.0f);
    k->thr = thr;
    k->immediate = ratio == 1.0f && atk <= 0.0f && rel <= 0.0f && thr >= 0.0f;
}
static inline __attribute__((always_inline)) float comp_sample(float *st, float x, const s1u_cc *k, int upd)
{
    const float ax = fabsf(x);
    /* With instantaneous attack/release and unity ratio, all four poles
     * are +0. The detector equals |x| and, below half scale with a
     * nonnegative threshold, the original clamped gain detector is zero.
     * Preserve its exact update phase and any gain carried from a preset. */
    if (k->immediate && st[1] == 0.0f && ax <= 0.5f) {
        st[0] = ax;
        st[1] = 0.0f;
        if (upd) { st[2] = 0.0f; st[3] = 1.0f; }
        return x * st[3];
    }
    float a = st[0] > ax ? k->s4 : k->s3;
    st[0] = st[0] * a + (1.0f - a) * ax;
    if (upd) {
        float over = st[0] > 0.0f ? 6.02059991f * log2f(st[0]) - k->thr : 0.0f;
        st[2] = over > 0.0f ? over : 0.0f;
        st[3] = st[1] != 0.0f ? exp2f(0.166096405f * st[1]) : 1.0f;
    }
    st[1] = k->s1 * st[1] + k->s2 * st[2];
    return x * st[3];
}

float s1u_comp(float *st, float x, const s1u_cc *k, int upd)
{
    return comp_sample(st, x, k, upd);
}

static inline __attribute__((always_inline)) void comp_pair(float st[2][4], float *l, float *r,
                                                            const s1u_cc *k, int update)
{
    for (unsigned ch = 0; ch < 2; ++ch) {
        float *out = ch == 0 ? l : r;
        *out = comp_sample(st[ch], *out, k, update);
    }
}

void s1u_comp_refresh(float st[2][4], float *l, float *r, const s1u_cc *k)
{
    comp_pair(st, l, r, k, 1);
}

void s1u_comp_advance(float st[2][4], float *l, float *r, const s1u_cc *k)
{
    comp_pair(st, l, r, k, 0);
}

#ifndef S1C_PHASE_SEPARATE
#include "s1u_phaser.inc"
#endif

/* ---- bit-crush ---- */
void s1u_crush_clock(s1u_crush *c, float hz, float sr)
{
    c->inc = sr / hz; if (c->inc < 1.0f) c->inc = 1.0f;
}
float s1u_crush_run(s1u_crush *c, float y)
{
    if (c->idx <= c->n) { c->v = y; c->idx += c->inc - c->n; c->n = 0.0f; } else y = c->v;
    c->n += 1.0f;
    return y;
}

/* ---- auto-pan ---- */
void s1u_autopan(float *ph, float y, float rate, float amount, float sr, float *l, float *r)
{
    if (amount == 0.0f) {
        *ph += rate / sr; if (*ph >= 1.0f) *ph -= 1.0f;
        *l = *r = y * sin_q[32];
        return;
    }
    float pan = s1u_sin((uint32_t)(*ph * 4294967296.0f)) * amount;
    *ph += rate / sr; if (*ph >= 1.0f) *ph -= 1.0f;
    uint32_t pa = (uint32_t)((1.0f + pan) * 0.125f * 4294967296.0f);   /* angle / 2pi */
    *l = y * s1u_sin(pa + 0x40000000u); *r = y * s1u_sin(pa);
}

/* ---- half floats ---- */
typedef union { float f; uint32_t u; } s1u_fb;
uint16_t s1u_h16_put(float x)
{
    s1u_fb b; b.f = x;
    uint32_t a = (b.u & 0x7FFFFFFFu) + 0x1000u;          /* round the dropped 13 bits */
    uint32_t e = a >> 23;
    if (e < 113) return 0;
    if (e > 142) a = 142u << 23 | 0x7FFFFFu;
    return (uint16_t)((b.u >> 16 & 0x8000u) | ((a >> 13) - (112u << 10)));
}
float s1u_h16_get(uint16_t h)
{
    s1u_fb b;
    b.u = h & 0x7FFFu ? (uint32_t)(h & 0x8000u) << 16 | ((uint32_t)(h & 0x7FFFu) + (112u << 10)) << 13 : 0u;
    return b.f;
}

/* ---- widen ---- */
float s1u_widen_run(s1u_widen *wd, float r, float amount)
{
    float d0 = r; uint16_t *wb = wd->buf;
    for (int q = 0; q < 3; q++) {            /* Schroeder allpass, g = WAP_G */
        int w = wd->w[q]; float d = s1u_h16_get(wb[w]), v = d0 + WAP_G * d;
        wb[w] = s1u_h16_put(v); d0 = d - WAP_G * v;
        wd->w[q] = w + 1 == wd->len[q] ? 0 : w + 1; wb += wd->len[q];
    }
    return r + amount * (d0 - r);
}

/* ---- reverb ---- */
void s1u_rvb_init(s1u_rvb *r, const uint16_t len48[4], const uint16_t off[5], float sr)
{
    for (int i = 0; i < 4; i++) r->ln[i] = (int32_t)(len48[i] * sr / 48000.0f);
    r->off = off; r->fb = -1.0f;
    r->fit[0] = r->fit[1] = r->fit[2] = 1.0f;
}
void s1u_rvb_attach(s1u_rvb *r, void *mem)
{
    unsigned words = r->off[4];
    r->m = (int8_t *)mem; r->e = r->m + words; r->st = (int16_t *)(void *)(r->e + words / 16);
    uint8_t *p = (uint8_t *)mem;
    for (unsigned i = 0; i < words + words / 16 + 128; i++) p[i] = 0;
    for (int n = 0; n < 4; n++) { r->bn[n] = 0; r->w[n] = 0; r->lp[n] = 0.0f; }
}
/* 8-bit block-float lines: one exponent per 16 writes, the block being written kept at 16 bits */
/* The writer stores whole exponents. Scaling the rounded reciprocal by
 * an exact power of two commutes with rounding throughout the normal
 * range. Keep the shared unit's original behaviour at smaller exponents. */
static float room_scale(int e)
{
#ifdef S1C_FASTMATH
    if (e >= -119 && e <= 127) {
        fm_bits_t b;
        b.f = 1.0f / 127.0f;
        b.u += (uint32_t)e << 23;
        return b.f;
    }
#endif
    return exp2f((float)e) / 127.0f;
}
static float rb_get(const s1u_rvb *r, int n, int i, int w)
{
    int idx = r->off[n] + i;
    if ((i >> 4) == (w >> 4) && (i & 15) < r->bn[n]) return (float)r->st[n * 16 + (i & 15)] * (1.0f / 2048.0f);
    int e = r->e[idx >> 4];
    if (e == -128) return 0.0f;
    return (float)r->m[idx] * room_scale(e);
}
static void rb_put(s1u_rvb *r, int n, int w, float x)
{
    int16_t *st = r->st + n * 16;
    float v = x * 2048.0f;
    st[w & 15] = (int16_t)(v > 32767.0f ? 32767.0f : v < -32768.0f ? -32768.0f : v);
    if (++r->bn[n] == 16) {
        int base = r->off[n] + (w & ~15);
#ifdef S1C_FASTMATH
        unsigned peak = 0;
        r->bn[n] = 0;
        for (unsigned i = 0; i < 16; ++i) {
            int v = st[i];
            unsigned a = (unsigned)(v < 0 ? -v : v);
            if (a > peak) peak = a;
        }
        if (peak) {
            unsigned shift = peak == 1 ? 0 : 32u - (unsigned)__builtin_clz(peak - 1u);
            unsigned half = (1u << shift) >> 1;
            for (unsigned i = 0; i < 16; ++i) {
                int v = st[i];
                unsigned a = (unsigned)(v < 0 ? -v : v);
                int q = (int)((127u * a + half) >> shift);
                r->m[base+i] = (int8_t)(v < 0 ? -q : q);
            }
            r->e[base >> 4] = (int8_t)((int)shift - 11);
        } else r->e[base >> 4] = -128;
#else
        int i; float pk = 0.0f;
        r->bn[n] = 0;
        for (i = 0; i < 16; i++) { float a = fabsf((float)st[i] * (1.0f / 2048.0f)); if (a > pk) pk = a; }
        if (pk > 0.0f) {
            float e = __builtin_ceilf(log2f(pk)), sc = exp2f(e) / 127.0f;
            for (i = 0; i < 16; i++) r->m[base + i] = (int8_t)__builtin_roundf((float)st[i] * (1.0f / 2048.0f) / sc);
            r->e[base >> 4] = (int8_t)e;
        } else r->e[base >> 4] = -128;
#endif
    }
}
void s1u_rvb_run(s1u_rvb *r, float fb, float il, float ir, float *ol, float *or_, float sr)
{
    float y[4];
    int n;
    if (fb != r->fb) {                    /* per-line gains when feedback changes */
        float lref = 0.068390f * sr, G = 0.70710678f;
        r->fb = fb;
        for (n = 0; n < 4; n++) {
            float q = (float)r->ln[n] / lref;
            r->g[n] = fb > 0.0f ? powf(fb, q / r->fit[1]) : 0.0f;
            float gn = powf(G, q * r->fit[2]);
            r->d[n] = (1.0f - gn) / (1.0f + gn);
        }
    }
    for (n = 0; n < 4; n++) {
        int len = r->off[n + 1] - r->off[n], w = r->w[n];
#if S1C_RVB_NOMOD   /* fixed taps */
        int ip = w - r->ln[n] - RVB_DEPTH - 1; if (ip < 0) ip += len;
        float v = rb_get(r, n, ip, w);
#else               /* taps swept by a slow triangle, cubic interpolation */
        r->ph[n] += (0.6f + 0.37f * (float)n) / sr; if (r->ph[n] >= 1.0f) r->ph[n] -= 1.0f;
        float tri = r->ph[n] < 0.5f ? 4.0f * r->ph[n] - 1.0f : 3.0f - 4.0f * r->ph[n];
        float rp = (float)w - (float)r->ln[n] - (float)RVB_DEPTH * (1.0f + tri) - 1.0f;
        if (rp < 0.0f) rp += (float)len;
        int i1 = (int)rp; float fr = rp - (float)i1;
        int i0 = i1 ? i1 - 1 : len - 1, i2 = i1 + 1 == len ? 0 : i1 + 1, i3 = i2 + 1 == len ? 0 : i2 + 1;
        float a0 = rb_get(r, n, i0, w), a1 = rb_get(r, n, i1, w), a2 = rb_get(r, n, i2, w), a3 = rb_get(r, n, i3, w);
        float c1 = 0.5f * (a2 - a0), c2 = a0 - 2.5f * a1 + 2.0f * a2 - 0.5f * a3, c3 = 0.5f * (a3 - a0) + 1.5f * (a1 - a2);
        float v = ((c3 * fr + c2) * fr + c1) * fr + a1;
#endif
        v *= r->g[n];
        r->lp[n] = v + r->d[n] * (r->lp[n] - v);
        y[n] = r->lp[n];
    }
    /* Householder-style orthogonal mix (H4 / 2) back into the lines */
    float h0 = 0.5f * (y[0] + y[1] + y[2] + y[3]), h1 = 0.5f * (y[0] - y[1] + y[2] - y[3]);
    float h2 = 0.5f * (y[0] + y[1] - y[2] - y[3]), h3 = 0.5f * (y[0] - y[1] - y[2] + y[3]);
    float x[4] = {h0 + il, h1 + ir, h2 + il, h3 + ir};
    for (n = 0; n < 4; n++) {
        int len = r->off[n + 1] - r->off[n], w = r->w[n];
        rb_put(r, n, w, x[n]);
        r->w[n] = w + 1 == len ? 0 : w + 1;
    }
    *ol = (y[0] + y[2]) * 0.35f * 2.0f * r->fit[0];
    *or_ = (y[1] + y[3]) * 0.35f * 2.0f * r->fit[0];
}
