/* SPDX-License-Identifier: GPL-3.0-only */
/* Verify column-local SMC labels and Chicago oscillator values. */
#define SMC_UI_MAIN retained_fixture_main
#include "smc_ui_test.c"

static void theme(int light) { pref_set(PR(R_PALETTE, 0, 0, 0), light ? 5 : 0); }
static void page(int view, int part, int pg_, int voice)
{
    setup(view, part);
    if (part < NKIT) ui.sel[part] = (uint8_t)voice;
    *page_of(view) = (uint8_t)pg_;
    build_pages();
    smc.view = (uint8_t)view;
    ui_frame();
}

static void chicago_values(const char *capture)
{
    const int value_y = MAIN_Y + 46;
    pref_t wave = smc_knob_target(0);
    char values[8][32], unit[12];
    CHECK(wave.kind == R_ENG && wave.a == T_303 && wave.b == 1 && wave.c == 0);
    for (int n = 0; n < 8; n++) {
        pref_t target = smc_knob_target(n);
        if (target.kind == R_NONE) put_s(values[n], "--");
        else pref_value_of(target, pref_get(target), values[n], unit);
    }
    CHECK(!strcmp(values[0], "SAW/PUL"));
    CHECK(tw(&FONT_T, values[0]) > 30);
    ui_frame();
    shot(capture);
    for (unsigned y = 0, rows; y < 16; y += rows) {
        rows = expected_band(y, 16);
        text_c(15, -2, &FONT_T, "SAW/", smc_ink(0, 1));
        text_c(15, 6, &FONT_T, "PUL", smc_ink(0, 1));
        for (int n = 1; n < 8; n++) {
            cv_rect(n * 30, 0, 1, 16, C_LINE);
            text_c(n * 30 + 15, 0, &FONT_T, values[n],
                   smc_knob_target(n).kind == R_NONE ? C_DIM : C_GRAY);
        }
        check_band(value_y, y, rows);
    }

    for (unsigned y = 0, rows; y < 26; y += rows) {
        rows = expected_band(y, 26);
        text_c(120, 0, &FONT_M, values[0], smc_ink(0, 1));
        check_band(KNOB_Y + 22, y, rows);
    }
}

static void check_strip_labels(const char *const labels[8])
{
    for (unsigned y = 0, rows; y < 11; y += rows) {
        rows = expected_band(y, 11);
        for (int n = 0; n < 8; n++) {
            pref_t target = smc_knob_target(n);
            uint16_t ink = target.kind == R_NONE ? C_DIM :
                           smc_ui.kind == 1 && n == smc_ui.strip ? smc_ink(n, 1) : C_GRAY;
            if (n) cv_rect(n * 30, 9, 1, 2, C_LINE);
            CHECK(tw(&FONT_T, labels[n]) <= 28);
            text_c(n * 30 + 15, 0, &FONT_T, labels[n], ink);
        }
        check_band(MAIN_Y + 14, y, rows);
    }
}

static void long_labels(int chicago, int light)
{
    const char *const break_names[] = {"CMPLX","ANCH","ROLL","FILL","2X","3X","4X","8X"};
    const char *const chicago_names[] = {"BITE","GNAW","--","--","ATTK","DECAY","SUST","REL"};
    int current_page = chicago ? 2 : 1;
    page(chicago ? V_PART : V_SEQ, chicago ? PART_303B : PART_BRK, current_page, 0);
    theme(light);
    smc_page_set(current_page);
    pref_t target = smc_knob_target(7);
    CHECK(chicago ? target.kind == R_ENG && target.a == T_303 && target.b == 1 && target.c == 10 :
                    target.kind == R_BRKSET && target.c == BRK_R8);
    pref_set(target, 40);
    knob(7, 4); ui_frame();
    CHECK(smc_ui.kind == 1 && smc_ui.strip == 7 && pref_get(target) > 40);
    shot(chicago ? light ? "popup-part-chicago-release-light" : "popup-part-chicago-release" :
                   light ? "popup-seq-break-retrig-light" : "popup-seq-break-retrig");
    check_strip_labels(chicago ? chicago_names : break_names);
    for (unsigned y = 4, rows; y < 20; y += rows) {
        rows = expected_band(y, 20);
        text_c(120, 4, &FONT_S, chicago ? "RELEASE" : "RETRIG 8X", C_WHITE);
        check_band(KNOB_Y, y, rows);
    }
}

int main(void)
{
    const char *r909[8] = {"TUNE", "ATTK", "DEPTH", "PITCH", "DECAY", "--", "--", "--"};
    const char *r808[8] = {"TUNE", "TONE", "ATTK", "DECAY", "ACCNT", "--", "--", "--"};
    const char *rcl[8] = {"TUNE", "ATTK", "TYPE", "DECAY", "ACCNT", "--", "--", "--"};
    const char *rfx[8] = {"DECAY", "TONE", "LO CUT", "--", "TIME", "FDBK", "TONE", "TAPE"};
    const char *rb[8] = {"LOOP A", "LOOP B", "B ODDS", "PITCH", "--", "--", "--", "--"};
    const char *r303[8] = {"WAVE", "GLIDE", "--", "--", "CUT", "PEAK", "ENV", "--"};
    const char *r303a[8] = {"WAVE", "LEVEL", "SUB", "PITCH", "WAVE", "LEVEL", "TUNE", "DEPTH"};
    int light;

    for (light = 0; light < 2; light++) {
        const char *L = light ? "-light" : "";
        char n[96];
#define SH(fmt, labels) do { ui_frame(); check_strip_labels(labels); snprintf(n, sizeof n, fmt "%s", L); shot(n); } while (0)

        page(V_PART, PART_909, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-909-kick-knob1", r909);

        page(V_PART, PART_808, 0, 6); theme(light); knob(1, 4);
        SH("popup-part-808-clap-knob2", r808);

        page(V_PART, PART_808, 0, 6); smc.sel[PART_808] = 6; build_pages(); theme(light); knob(1, 4);
        SH("x-popup-part-808-clap-sel-knob2", rcl);

        page(V_FX, PART_909, 0, 0); theme(light); knob(0, 4);
        SH("popup-fx-knob1", rfx);

        page(V_PART, PART_BRK, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-break-knob1", rb);

        page(V_PART, PART_303B, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-303b-knob1", r303);
        snprintf(n, sizeof n, "popup-part-303b-knob1-values%s", L);
        chicago_values(n);

        page(V_PART, PART_303A, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-303a-knob1", r303a);
#undef SH
        long_labels(0, light);
        long_labels(1, light);
    }
    printf("PASS smc strip words (%u checks)\n", checks);
    return 0;
}
