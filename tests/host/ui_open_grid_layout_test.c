/* SPDX-License-Identifier: GPL-3.0-only */
#define SMC_UI_MAIN retained_fixture_main
/* Hold the metered reduction steady while painting both palettes and pages. */
#define engine_gr_db fixture_gr_db
#if X0X_UI_SMALL_CANVAS && X0X_CANVAS_TAPE && X0X_CANVAS_TAPE_FINAL
/* The included fixture also builds its legacy non-tape drum-title check. */
#define cv_commit_rect(region, x, y) cv_tape_commit_whole_main()
#endif
#include "smc_ui_test.c"
#undef cv_commit_rect
#undef engine_gr_db
static float reduction_db;
float fixture_gr_db(void) { return reduction_db; }

static void expect_text_on(int x, int y, const felucca_font_t *font, const char *s, uint16_t ink, uint16_t face)
{
    int width = tw(font, s);
    unsigned pixels = 0;
    for (int top = 0; top < font->h; top += CV_ROWS) {
        int rows = font->h - top;
        if (rows > (int)CV_ROWS) rows = CV_ROWS;
        cv_begin(240, rows, face);
        cv_text(2, -top, font, s, ink);
        for (int dy = 0; dy < rows; dy++)
            for (int dx = 0; dx < width; dx++) {
                uint16_t pixel = cv_px[dy * 240 + 2 + dx];
                if (pixel == swap16(face)) continue;
                if (fb[(y + top + dy) * 240 + x + dx] != pixel) {
                    fprintf(stderr, "Missing %s pixels at (%d,%d)\n", s, x, y);
                    CHECK(0);
                }
                pixels++;
            }
    }
    CHECK(pixels > 0);
}

static void expect_text(int x, int y, const felucca_font_t *font, const char *s, uint16_t ink)
{
    expect_text_on(x, y, font, s, ink, SOUND_FACE);
}

static void expect_rule(int y, int left, int right)
{
    for (int x = left; x <= right; ++x)
        CHECK(fb[y * 240 + x] == swap16(SOUND_EDGE));
}

static void choose_shared_chicago(void)
{
    CHECK(engine_bass_select_preset(0, ORIGINAL_SOUND_CHICAGO, 0, &proj.sound) == 0);
    for (int n = 0; n < 128 && engine_bass_preset_pending(0); n++)
        audio_block();
    CHECK(engine_bass_bank(0) == ORIGINAL_SOUND_CHICAGO);
    CHECK(engine_bass_bank(1) == ORIGINAL_SOUND_CHICAGO);
}

static void fx_rows(void)
{
    for (int delay = 0; delay <= 1; delay++) {
        setup(V_FX, PART_909);
        *page_of(V_FX) = delay;
        build_pages();
        pref_set(PR(R_ENG,T_FX,0,FX_RV_DECAY), 0);
        pref_set(PR(R_ENG,T_FX,0,FX_DL_FDBK), 52);
        ui_frame();
        shot(delay ? "fx-delay" : "fx-reverb");

        expect_rule(155, 3, 236);
        expect_text(9, 141, &FONT_T, delay ? "REVERB DECAY" : "DELAY FEEDBACK", C_GRAY);
        const char *value = delay ? "20%" : "35%";
        expect_text(232 - tw(&FONT_T, value), 141, &FONT_T, value, C_WHITE);
    }
}

static void mix_rows(void)
{
    const int pages[] = {0, MIX_FIRST_KIT_PAGE + NKIT, MIX_FIRST_KIT_PAGE + NKIT + 1};
    for (unsigned i = 0; i < sizeof pages / sizeof *pages; i++) {
        setup(V_MIX, PART_909);
        *page_of(V_MIX) = pages[i];
        build_pages();
        if (!i) {
            choose_shared_chicago();
            pref_set(PR(R_ENG,T_MST,0,MST_PUMP), 0);
            audio_block();
        }
        engine_load(93, 128);
        CHECK(engine_guard_active());
        cpu_pct = 93;
        reduction_db = 17.0f;
        ui_frame();
        shot(i == 0 ? "mix-parts" : i == 1 ? "mix-master" : "mix-wave");

        expect_rule(133, 3, 236);
        expect_rule(156, 3, 236);
        expect_text(9, 111, &FONT_XS, "WET GR", C_GRAY);
        int right = i == 0 ? 111 : 232;
        expect_text(right - tw(&FONT_XS, "-17 dB"), 111, &FONT_XS, "-17 dB", PART_COL[PART_808]);
        expect_text(9, 138, &FONT_XS, "AUDIO LOAD", SOUND_AMBER);
        expect_text(232 - tw(&FONT_XS, "93%"), 138, &FONT_XS, "93%", SOUND_AMBER);
        expect_text(184 - tw(&FONT_XS, "GUARD"), 138, &FONT_XS, "GUARD", SOUND_AMBER);
        CHECK(fb[25 * 240 + 208] == swap16(PART_COL[PART_808]));

        if (!i) {
            expect_text(128, 111, &FONT_XS, "PUMP", C_GRAY);
            expect_text(232 - tw(&FONT_XS, "0.0 dB"), 111, &FONT_XS, "0.0 dB", C_WHITE);
            expect_text_on(144 - tw(&FONT_T, "CH-B") / 2, 88, &FONT_T, "CH-B", PART_COL[PART_303B], C_BLACK);
            expect_text_on(185 - tw(&FONT_T, "CH-A") / 2, 88, &FONT_T, "CH-A", PART_COL[PART_303A], C_BLACK);
            CHECK(fb[20 * 240 + 201] == swap16(SOUND_FACE));
            CHECK(fb[20 * 240 + 202] == swap16(C_BLACK));
        }
    }
}

static void song_rows(void)
{
    setup(V_SONG, PART_909);
    ui_frame();
    shot("song-empty");
    expect_text_on(8, 20, &FONT_T, "BAR", C_GRAY, C_BLACK);
    expect_text_on(163 - tw(&FONT_T, "CHICAGO") / 2, 20, &FONT_T, "CHICAGO", PART_COL[PART_303B], C_BLACK);
    expect_text_on(8, 31, &FONT_T, "1", C_WHITE, SOUND_SELECT);
    choose_shared_chicago();
    ui_frame();
    shot("song-shared-engine");
    expect_text_on(163 - tw(&FONT_T, "CH-B") / 2, 20, &FONT_T, "CH-B", PART_COL[PART_303B], C_BLACK);
    expect_text_on(200 - tw(&FONT_T, "CH-A") / 2, 20, &FONT_T, "CH-A", PART_COL[PART_303A], C_BLACK);

    song_fill(NSONG - 1);
    ui.song_sel = NSONG - 1;
    song_bar_t *last = &song()->bar[NSONG - 1];
    song_bar_t *crossing = &song()->bar[NSONG - 6];
    last->mute = crossing->mute = 7u << 5;
    for (int p = 0; p < NPARTS; p++) last->pat[p] = crossing->pat[p] = NPAT - 1;
    seq.song_on = seq.playing = 1;
    seq.song_pos = NSONG - 1;
    ui_frame();
    shot("song-playing");
    expect_text(132, 4, &FONT_T, "BAR 192", C_WHITE);
    expect_text_on(8, 86, &FONT_T, "192", C_WHITE, SOUND_SELECT);
    expect_text_on(163 - tw(&FONT_T, "P32") / 2, 86, &FONT_T, "P32", PART_COL[PART_303B], SOUND_SELECT);
    expect_text_on(200 - tw(&FONT_T, "P32") / 2, 86, &FONT_T, "P32", PART_COL[PART_303A], SOUND_SELECT);
    expect_text_on(232 - tw(&FONT_XS, "x8"), 84, &FONT_XS, "x8", C_WHITE, SOUND_SELECT);
    expect_rule(85, 3, 236);
    expect_rule(96, 3, 236);
    CHECK(fb[91 * 240 + 34] == swap16(C_WHITE));

    button_tap(B_REC);
    ui_frame();
    shot("song-recording");
    CHECK(seq.song_rec);
    CHECK(fb[91 * 240 + 36] == swap16(PART_COL[PART_808]));
    expect_rule(96, 3, 236);
}

static void global_rows(void)
{
    setup(V_GLO, PART_909);
    global_section(5);
    ui_frame();
    shot("settings-system");
    expect_rule(41, 3, 231);
    expect_rule(64, 3, 231);
    CHECK(fb[42 * 240 + 3] == swap16(C_BLACK));
    CHECK(fb[43 * 240 + 3] == swap16(C_BLACK));
    CHECK(fb[44 * 240 + 3] == swap16(SOUND_FACE));

    setup(V_PART, PART_909);
    ui.overlay = O_LIST;
    ui.list_n = 3;
    for (int i = 0; i < 3; i++) list_rows[i] = PR(R_ACT,ACT_ABOUT,0,0);
    ui_frame();
    expect_rule(64, 3, 231);
    expect_rule(133, 3, 231);
}

int main(void)
{
    const char *screen = getenv("OPEN_GRID_LAYOUT_SCREEN");
    if (!screen || !strcmp(screen, "fx")) fx_rows();
    if (!screen || !strcmp(screen, "mix")) mix_rows();
    if (!screen || !strcmp(screen, "song")) song_rows();
    if (!screen || !strcmp(screen, "global")) global_rows();
    CHECK(checks > 0);
    printf("PASS Open Grid layout: %u framebuffer checks (%s)\n", checks, ui_theme_light ? "Light" : "Dark");
    return 0;
}
