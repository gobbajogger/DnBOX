static unsigned base_calls;
static inline __attribute__((always_inline)) float base_blep(float t, float dt)
{
    ++base_calls;
    if (t < dt) { t /= dt; return t + t - t * t - 1.0f; }
    if (t > 1.0f - dt) { t = (t - 1.0f) / dt; return t * t + t + t + 1.0f; }
    return 0.0f;
}
/* the four morph shapes: triangle, square, 1/8 pulse, saw; polyBLEP when band-limiting is on */
static inline __attribute__((always_inline)) float base_shape(int k, float t, float dt, int bl)
{
    if (k == 0) return t < 0.5f ? 4.0f * t - 1.0f : 3.0f - 4.0f * t;
    if (k == 3) return 2.0f * t - 1.0f - (bl ? base_blep(t, dt) : 0.0f);
    float w = k == 1 ? 0.5f : 0.125f, y = t < w ? -1.0f : 1.0f;
    if (bl) { float u = t + 1.0f - w; if (u >= 1.0f) u -= 1.0f; y += base_blep(u, dt) - base_blep(t, dt); }
    return y;
}
/* Both band-limited shapes of a morph in one call. */
static  float base_shape_morph(int k, float f, float t, float dt)
{
    if (k == 0 && !(f > 0.0f))
        return t < 0.5f ? 4.0f * t - 1.0f : 3.0f - 4.0f * t;
    if (k == 2) {
        /* Pulse and saw use the same phase-edge correction. Keep the morph
         * arithmetic even at f == 1: returning the saw changes rounding. */
        float b = base_blep(t, dt), u = t + 1.0f - 0.125f;
        if (u >= 1.0f) u -= 1.0f;
        float y = t < 0.125f ? -1.0f : 1.0f;
        y += base_blep(u, dt) - b;
        if (f > 0.0f) {
            float z = 2.0f * t - 1.0f - b;
            y += f * (z - y);
        }
        return y;
    }
    /* One copy of the band-limited base_shape, evaluated for k and, when morphing, k + 1. */
    float r[2];
    const int n = f > 0.0f ? 2 : 1;
#pragma clang loop unroll(disable)
    for (int i = 0; i < n; ++i)
        r[i] = base_shape(k + i, t, dt, 1);
    float y = r[0];
    if (f > 0.0f) y += f * (r[1] - y);
    return y;
}

static unsigned candidate_calls;
static inline __attribute__((always_inline)) float candidate_blep(float t, float dt)
{
    ++candidate_calls;
    if (t < dt) { t /= dt; return t + t - t * t - 1.0f; }
    if (t > 1.0f - dt) { t = (t - 1.0f) / dt; return t * t + t + t + 1.0f; }
    return 0.0f;
}
/* the four morph shapes: triangle, square, 1/8 pulse, saw; polyBLEP when band-limiting is on */
static inline __attribute__((always_inline)) float candidate_shape(int k, float t, float dt, int bl, float b)
{
    if (k == 0) return t < 0.5f ? 4.0f * t - 1.0f : 3.0f - 4.0f * t;
    if (k == 3) return 2.0f * t - 1.0f - (bl ? b : 0.0f);
    float w = k == 1 ? 0.5f : 0.125f, y = t < w ? -1.0f : 1.0f;
    if (bl) { float u = t + 1.0f - w; if (u >= 1.0f) u -= 1.0f; y += candidate_blep(u, dt) - b; }
    return y;
}
/* Both band-limited shapes of a morph in one call. */
static  float candidate_shape_morph(int k, float f, float t, float dt)
{
    if (k == 0 && !(f > 0.0f))
        return t < 0.5f ? 4.0f * t - 1.0f : 3.0f - 4.0f * t;
    float b = candidate_blep(t, dt);
    if (k == 2) {
        /* Pulse and saw use the same phase-edge correction. Keep the morph
         * arithmetic even at f == 1: returning the saw changes rounding. */
        float u = t + 1.0f - 0.125f;
        if (u >= 1.0f) u -= 1.0f;
        float y = t < 0.125f ? -1.0f : 1.0f;
        y += candidate_blep(u, dt) - b;
        if (f > 0.0f) {
            float z = 2.0f * t - 1.0f - b;
            y += f * (z - y);
        }
        return y;
    }
    /* One copy of the band-limited candidate_shape, evaluated for k and, when morphing, k + 1. */
    float r[2];
    const int n = f > 0.0f ? 2 : 1;
#pragma clang loop unroll(disable)
    for (int i = 0; i < n; ++i)
        r[i] = candidate_shape(k + i, t, dt, 1, b);
    float y = r[0];
    if (f > 0.0f) y += f * (r[1] - y);
    return y;
}
