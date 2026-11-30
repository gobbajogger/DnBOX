/* SPDX-License-Identifier: GPL-3.0-only */
/* Real UI writers: each named pattern control edits only its saved field,
 * including bound controller refs, clamping, generator seed and stale state. */
#define SMC_UI_MAIN retained_smc_main
#include "smc_ui_test.c"

static void pattern_fields(void)
{
    project_t *expected = malloc(sizeof *expected);
    CHECK(expected);
    for (unsigned owner = 0; owner < 2; ++owner) {
        setup(V_GEN, PART_303A + owner);
        seq.ppat[PART_303A + owner] = (uint8_t)(1 + owner);
        seq.ppat[owner] = (uint8_t)(3 + owner);
        for (unsigned bound = 0; bound < 2; ++bound) {
            unsigned bass_pat = bound ? 5u : 1u + owner;
            unsigned drum_pat = bound ? 5u : 3u + owner;
            unsigned binding = bound ? 6u : 0u;
            for (int input = -1; input <= 256; ++input) {
#define CHECK_FIELD(kind_, field_, c_, bias_, stale_) do { \
    pref_t ref = PR(kind_, owner, binding, c_); \
    int maximum = pref_desc(ref)->max; \
    int value = input < 0 ? 0 : input > maximum ? maximum : input; \
    memcpy(expected, &proj, sizeof proj); \
    expected->field_ = (uint8_t)(value + (bias_)); \
    ui.gen_stale[0] = ui.gen_stale[1] = 0; ui.dirty = 0; \
    pref_set(ref, input); \
    CHECK(pref_get(ref) == value); \
    CHECK(!memcmp(expected, &proj, sizeof proj)); \
    CHECK(ui.dirty && ui.gen_stale[owner] == (stale_) && !ui.gen_stale[1 - owner]); \
} while (0)
                CHECK_FIELD(R_DLEN, pat[drum_pat].drum[owner].len, 0, 1, 0);
                CHECK_FIELD(R_DRATE, pat[drum_pat].drum[owner].rate, 0, 0, 0);
                CHECK_FIELD(R_BLEN, pat[bass_pat].bass[owner].len, 0, 1, 0);
                CHECK_FIELD(R_BRATE, pat[bass_pat].bass[owner].rate, 0, 0, 0);
                CHECK_FIELD(R_BDIR, pat[bass_pat].bass[owner].dir, 0, 0, 0);
                CHECK_FIELD(R_BTRANS, pat[bass_pat].bass[owner].transpose, 0, 0, 0);
                CHECK_FIELD(R_GEN, pat[bass_pat].bass[owner].gen.density, G_DENS, 0, 1);
                CHECK_FIELD(R_GEN, pat[bass_pat].bass[owner].gen.accent, G_ACC, 0, 1);
                CHECK_FIELD(R_GEN, pat[bass_pat].bass[owner].gen.slide, G_SLIDE, 0, 1);
                CHECK_FIELD(R_GEN, pat[bass_pat].bass[owner].gen.oct_range, G_OCTS, 1, 1);
                CHECK_FIELD(R_GEN, pat[bass_pat].bass[owner].gen.root, G_ROOT, 0, 1);
                CHECK_FIELD(R_GEN, pat[bass_pat].bass[owner].gen.scale, G_SCALE, 0, 1);
                CHECK_FIELD(R_GEN, pat[bass_pat].bass[owner].gen.base_oct, G_BASE, 0, 1);
                CHECK_FIELD(R_GEN, pat[bass_pat].bass[owner].gen.mutate_bars, G_MUT, 0, 0);
                /* Legacy unrecognized generator fields use the mutate byte
                 * and still mark the generator stale; they cannot hit seed. */
                CHECK_FIELD(R_GEN, pat[bass_pat].bass[owner].gen.mutate_bars, 8, 0, 1);
                CHECK_FIELD(R_GEN, pat[bass_pat].bass[owner].gen.mutate_bars, 255, 0, 1);
#undef CHECK_FIELD
            }
        }
    }
    free(expected);
}

int main(void)
{
    pattern_fields();
    printf("PASS UI pattern field dispatch: %u checks; both owners, live/bound patterns, clamping, seed and stale state\n", checks);
    return 0;
}
