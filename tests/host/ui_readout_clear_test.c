/* SPDX-License-Identifier: GPL-3.0-only */
/* A readout can cover the roll without leaving severed keys or grid lines. */
#define SMC_UI_MAIN unused_smc_ui_main
#if X0X_CANVAS_TAPE && X0X_CANVAS_TAPE_FINAL
#define cv_commit_rect(region, x, y) cv_tape_commit_whole_main()
#endif
#include "smc_ui_test.c"
#if X0X_CANVAS_TAPE && X0X_CANVAS_TAPE_FINAL
#undef cv_commit_rect
#endif

static void check_roll_readout(int view, int part, int light)
{
    enum { BOX_TOP = MAIN_Y + BAND_H + 14, BOX_END = BOX_TOP + 50 };
    static uint16_t idle[240 * 240];
    setup(view, part);
    palette_set(light ? 5 : 0);
    ui_frame();
    memcpy(idle, fb, sizeof idle);

    /* The fixture really has piano keys that the readout would cut through. */
    unsigned key_pixels = 0;
    for (int y = BOX_TOP; y < BOX_END; ++y)
        for (int x = 0; x < 8; ++x)
            key_pixels += idle[y * 240 + x] != swap16(C_BLACK);
    CHECK(key_pixels > 0);

    CHECK(pg.r[cur_page()][1].kind != R_NONE);
    ui.touched = 1;
    ui.touch_view = ui.view;
    ui.touch_part = ui.part;
    ui.touch_page = (uint8_t)cur_page();
    ui.touch_until = plat_ms() + 5000;
    ui_frame();
    CHECK(ui.touched == 1);
    CHECK(!memcmp(idle + MAIN_Y * 240, fb + MAIN_Y * 240,
                  (BOX_TOP - MAIN_Y) * 240 * sizeof *fb));
    CHECK(fb[BOX_TOP * 240 + 120] == swap16(part_col()));
    for (int y = BOX_TOP; y < MAIN_Y + 2 * BAND_H; ++y)
        for (int x = 0; x < 240; ++x)
            if (x < 8 || x >= 232 || y >= BOX_END)
                CHECK(fb[y * 240 + x] == swap16(C_BLACK));

    char name[48];
    snprintf(name, sizeof name, "bass-%c-%s-readout-%s",
             part == PART_303A ? 'a' : 'b', view == V_SEQ ? "seq" : "gen",
             light ? "light" : "dark");
    shot(name);
    now_ms = ui.touch_until;
    ui_frame();
    CHECK(ui.touched == -1);
    CHECK(!memcmp(idle + MAIN_Y * 240, fb + MAIN_Y * 240,
                  2 * BAND_H * 240 * sizeof *fb));
}

static void check_bound_touch(int view, int part, int light)
{
    static uint16_t touched[240 * 240];
    setup(view, part);
    palette_set(light ? 5 : 0);
    CHECK(pref_desc(pg.r[cur_page()][1]));
    now_ms += 128;
    enc_acc[EN_K2] = 1;
    ui_input_only();
    CHECK(ui.touched == 1);
    ui_frame();
    memcpy(touched, fb, sizeof touched);
    char name[48];
    snprintf(name, sizeof name, "bass-%c-%s-focused-%s",
             part == PART_303A ? 'a' : 'b', view == V_SEQ ? "seq" : "gen",
             light ? "light" : "dark");
    shot(name);
    now_ms = ui.touch_until;
    ui_frame();
    CHECK(ui.touched == -1);
    CHECK(!memcmp(touched + MAIN_Y * 240, fb + MAIN_Y * 240,
                  2 * BAND_H * 240 * sizeof *fb));
    CHECK(memcmp(touched + KNOB_Y * 240, fb + KNOB_Y * 240,
                 KNOB_H * 240 * sizeof *fb));
}

static void check_page_change_clears_touch(void)
{
    setup(V_SEQ, PART_303A);
    now_ms += 128;
    enc_acc[EN_K1] = 1;
    ui_input_only();
    CHECK(ui.touched == 0 && ui.touch_kind != R_NONE);
    int page = cur_page();
    enc_acc[EN_SELECT] = 1;
    ui_input_only();
    CHECK(cur_page() != page);
    CHECK((int32_t)(ui.touch_until - plat_ms()) > 0);
    ui_frame();
    CHECK(ui.touched == -1);
}
int main(void)
{
    for (int light = 0; light < 2; ++light)
        for (int part = PART_303A; part <= PART_303B; ++part) {
            check_roll_readout(V_SEQ, part, light);
            check_roll_readout(V_GEN, part, light);
            check_bound_touch(V_SEQ, part, light);
            check_bound_touch(V_GEN, part, light);
        }
    check_page_change_clears_touch();
    printf("bass readout: %u checks PASS\n", checks);
    return 0;
}
