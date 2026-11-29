/* SPDX-License-Identifier: GPL-3.0-only */
/* ---- phaser ---- */
/* In this interval the original reducer subtracts three positive zeros and
 * adding pi/2 cannot reach pi. Keep the original cosine at other angles. */
static inline float phaser_product(float v, float angle)
{
#ifdef S1C_FASTMATH
    if (fm_fabsf(angle) <= 1.0f)
        return v == 0.0f ? v : v * fm_sin_pi(angle + 0.5f * FM_PI);
#endif
    return v * cosf(angle);
}

static float phaser_sweep(float lfo)
{
    return 0.5f * (S1U_TWO_PI * 800.0f - S1U_TWO_PI * 100.0f) * (1.0f - lfo) + S1U_TWO_PI * 100.0f;
}

static float phaser_recurrence(float r[4][3], float *fb, float in, const float t[4], float f4, float f5, float fbk)
{
    float r40 = -((f5 * t[0] + f4 * r[0][2]) - (in + fbk * *fb));
    float r30 = f5 * (t[0] - t[1]) + r[0][2] + f4 * (r40 - r[1][2]);
    float r20 = f5 * (t[1] - t[2]) + r[1][2] + f4 * (r30 - r[2][2]);
    float r10 = f5 * (t[2] - t[3]) + r[2][2] + f4 * (r20 - r[3][2]);
    float out = f4 * r10 + f5 * t[3] + r[3][2];
    float nw[4] = {r40, r30, r20, r10};
    for (unsigned k = 0; k < 4; k++) { r[k][2] = r[k][1]; r[k][1] = nw[k]; }
    *fb = out;
    return out;
}
static float phaser_ch(float r[4][3], float *fb, float in, float lfo, float f4, float f5, float fbk, float sr)
{
    float w = phaser_sweep(lfo);
    float m = 1.5f, t[4] = {r[0][1], r[1][1], r[2][1], r[3][1]};
    int k;
    /* The largest multiplier is 1.5^4, below 8. With |w| < sr/8
     * all four cosines are positive and preserve signed zero. */
#ifdef S1C_FASTMATH
    if (!(fm_fabsf(w) < sr * 0.125f && t[0] == 0.0f && t[1] == 0.0f &&
          t[2] == 0.0f && t[3] == 0.0f))
#endif
    {
        for (k = 0; k < 4; k++) { t[k] = phaser_product(t[k], m * w / sr); m *= 1.5f; }
    }
    return phaser_recurrence(r, fb, in, t, f4, f5, fbk);
}
static void phaser_width(float width, float sr, s1u_phaser_width *cache)
{
    /* Both channels use the same width and sample rate for this sample. */
    if (width != cache->width) {
        const float g = expf(-3.14159f * width / sr);
        cache->f4 = g * g;
        cache->f5 = -2.0f * g;
        cache->width = width;
    }
}

static void phaser_lfo(float angle, float *sl, float *cl)
{
#ifdef S1C_FASTMATH
    float phase = fm_wrap_pi(angle), quadrature = phase + 0.5f * FM_PI;
    if (quadrature >= FM_PI) quadrature -= FM_TWO_PI;
    *sl = fm_sin_pi(phase); *cl = fm_sin_pi(quadrature);
#else
    *sl = sinf(angle); *cl = cosf(angle);
#endif
}

static void phaser_advance(float *phase, float rate, float sr)
{
    *phase += 0.10472f * rate / sr;
    if (*phase > S1U_TWO_PI) *phase -= S1U_TWO_PI;
}

uint8_t s1u_phaser_factors(float factors[8], float *phase, float rate, float sr)
{
    float lfo[2];
    uint8_t preserve_zero = 0;
    phaser_lfo(*phase, &lfo[0], &lfo[1]);
    phaser_advance(phase, rate, sr);
    for (unsigned ch = 0; ch < 2; ++ch) {
        float w = phaser_sweep(lfo[ch]), m = 1.5f;
        for (unsigned k = 4 * ch; k < 4 * ch + 4; ++k) {
            float angle = m * w / sr;
#ifdef S1C_FASTMATH
            if (fm_fabsf(angle) <= 1.0f) {
                preserve_zero |= 1u << k;
                factors[k] = fm_sin_pi(angle + 0.5f * FM_PI);
            } else
#endif
                factors[k] = cosf(angle);
            m *= 1.5f;
        }
    }
    return preserve_zero;
}

static float phaser_coeff_ch(float r[4][3], float *fb, float in, const float *factors, unsigned mask,
                             const s1u_phaser_width *cache, float fbk)
{
    float t[4];
    for (unsigned k = 0; k < 4; ++k) {
        float v = r[k][1];
        t[k] = (mask & (1u << k)) && v == 0.0f ? v : v * factors[k];
    }
    return phaser_recurrence(r, fb, in, t, cache->f4, cache->f5, fbk);
}

void s1u_phaser_apply(s1u_phaser *p, float *l, float *r, float pm, float rate, float width,
                      float fbk, float sr, s1u_phaser_width *cache, const float factors[8], unsigned mask)
{
    phaser_width(width, sr, cache);
    phaser_advance(&p->ph, rate, sr);
    float pl = phaser_coeff_ch(p->rec[0], &p->out[0], *l, factors, mask, cache, fbk);
    float pr = phaser_coeff_ch(p->rec[1], &p->out[1], *r, factors + 4, mask >> 4, cache, fbk);
    *l = (1.0f - pm) * *l + pm * pl; *r = (1.0f - pm) * *r + pm * pr;
}

void s1u_phaser_block(s1u_phaser *p, float *l, float *r, float pm, float rate, float width, float fbk, float sr, s1u_phaser_width *cache)
{
    if (pm == 0.0f) return;
    phaser_width(width, sr, cache);
    const float f4 = cache->f4, f5 = cache->f5;
    float sl, cl;
    phaser_lfo(p->ph, &sl, &cl);
    phaser_advance(&p->ph, rate, sr);
    float pl = phaser_ch(p->rec[0], &p->out[0], *l, sl, f4, f5, fbk, sr);
    float pr = phaser_ch(p->rec[1], &p->out[1], *r, cl, f4, f5, fbk, sr);
    *l = (1.0f - pm) * *l + pm * pl; *r = (1.0f - pm) * *r + pm * pr;
}

void s1u_phaser_run(s1u_phaser *p, float *l, float *r, float pm, float rate, float width, float fbk, float sr)
{
    s1u_phaser_width cache = {__builtin_nanf("")};
    s1u_phaser_block(p,l,r,pm,rate,width,fbk,sr,&cache);
}

