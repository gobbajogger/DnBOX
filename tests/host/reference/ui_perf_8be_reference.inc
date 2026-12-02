/* SPDX-License-Identifier: GPL-3.0-only */
/* Frozen 8be16486 renderers before PR860 performance composition. */
static float arc_reference_turns(float y, float x)
{
    float ax = fm_fabsf(x), ay = fm_fabsf(y), a = ax < ay ? ax / (ay + 1e-9f) : ay / (ax + 1e-9f), s = a * a, r;
    r = ((-0.0464964749f * s + 0.15931422f) * s - 0.327622764f) * s * a + a;   /* atan on [0, 1] */
    if (ay > ax)
        r = 1.57079637f - r;
    if (x < 0.0f)
        r = FM_PI - r;
    if (y < 0.0f)
        r = FM_TWO_PI - r;
    return r * (1.0f / FM_TWO_PI);
}

static void arc_reference(int32_t cx, int32_t cy, int32_t r, float v, uint16_t track, uint16_t fill, int bipolar)
{
    const float th = 3.4f, a0 = 0.375f, sweep = 0.75f;  /* start at 135 degrees, in turns */
    float ro = (float)r, ri = ro - th, rm = ro - th * 0.5f, fx = (float)cx + 0.5f, fy = (float)cy + 0.5f;
    float lo = bipolar ? (v < 0.5f ? v : 0.5f) : 0.0f, hi = bipolar ? (v < 0.5f ? 0.5f : v) : v;
    int32_t x, y;
    v = fm_clampf(v, 0.0f, 1.0f);
    for (y = -r - 1; y <= r + 1; y++)
        for (x = -r - 1; x <= r + 1; x++) {
            float dx = (float)x + 0.5f - 0.5f, dy = (float)y + 0.5f - 0.5f, d = fm_sqrtf(dx * dx + dy * dy), t, a;
            a = fm_clampf(ro + 0.5f - d, 0.0f, 1.0f) * fm_clampf(d - ri + 0.5f, 0.0f, 1.0f);
            if (a <= 0.0f)
                continue;
            t = arc_reference_turns(dy, dx) - a0;
            if (t < 0.0f)
                t += 1.0f;
            t /= sweep;
            if (t > 1.0f)
                continue;                              /* the gap at the bottom; the caps close it */
            px_blend(cx + x, cy + y, (t >= lo && t <= hi) ? fill : track, (uint32_t)(a * 16.0f + 0.5f));
        }
    {   /* round ends: the track's, then the fill's, then the handle */
        float e0 = (a0) * FM_TWO_PI, e1 = (a0 + sweep) * FM_TWO_PI, ev = (a0 + sweep * v) * FM_TWO_PI;
        float el = (a0 + sweep * lo) * FM_TWO_PI;
        disc(fx + fm_cosf(e0) * rm - 0.5f, fy + fm_sinf(e0) * rm - 0.5f, th * 0.5f, lo <= 0.0f && hi > 0.0f ? fill : track);
        disc(fx + fm_cosf(e1) * rm - 0.5f, fy + fm_sinf(e1) * rm - 0.5f, th * 0.5f, hi >= 1.0f ? fill : track);
        if (hi > lo)
            disc(fx + fm_cosf(el) * rm - 0.5f, fy + fm_sinf(el) * rm - 0.5f, th * 0.5f, fill);
        disc(fx + fm_cosf(ev) * rm - 0.5f, fy + fm_sinf(ev) * rm - 0.5f, th * 0.5f + 1.3f, C_BLACK);
        disc(fx + fm_cosf(ev) * rm - 0.5f, fy + fm_sinf(ev) * rm - 0.5f, th * 0.5f + 0.6f, C_WHITE);
    }
}

static UI_DRAW void draw_master_wave_reference(void)
{
    enum { X0=8,W=188,MID=34,AMP=26 };
    static int16_t latched[SCOPE_N];
    static uint32_t last_ms, last_w, last_hash;
    static uint8_t have;
    uint32_t now = plat_ms(), w = eng_scope_w, h, base;
    int i;
    if (!have || (int32_t)(now - last_ms) >= 100) {
        base = w;
        h = 2166136261u;
        for (i = 0; i < (int)SCOPE_N; i++)
            h = (h ^ (uint32_t)(uint16_t)eng_scope[(base + (uint32_t)i) & (SCOPE_N - 1u)]) * 16777619u;
        if (!have || h != last_hash || w != last_w) {
            for (i = 0; i < (int)SCOPE_N; i++)
                latched[i] = eng_scope[(base + (uint32_t)i) & (SCOPE_N - 1u)];
            last_hash = h;
            last_w = w;
            have = 1;
        }
        last_ms = now;
    }
    night_panel(3,1,198,66,0);
    cv_rect(X0,MID,W,1,C_LINE);
    /* Retain the reference latch and panel. Intersect the fractional stroke
     * with each pixel to check the new trace across all latch transitions. */
    float points[W];
    for (int x = 0; x < W; x++) {
        int si = x * (int)SCOPE_N / W;
        points[x] = MID - floorf(latched[si] * (AMP / 2048.0f) + 0.5f) / 16.0f;
    }
    for (int x = 0; x < W; x++) {
        float y = points[x];
        float left = x ? (points[x - 1] + y) / 2 : y;
        float right = x + 1 < W ? (points[x + 1] + y) / 2 : y;
        float top = fminf(y, fminf(left, right)) - 0.5f;
        float bottom = fmaxf(y, fmaxf(left, right)) + 0.5f;
        for (int row = 0; row < BAND_H; row++) {
            float overlap = fminf(bottom, row + 0.5f) - fmaxf(top, row - 0.5f);
            if (overlap > 0)
                px_blend(X0 + x, row, part_col(), (unsigned)(overlap * 16 + 0.5f));
        }
    }
}
