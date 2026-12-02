/* PAGE-WRONG list of 6f0cd654, dark and light, on the painted framebuffer:
 * labels inside their panel, the ENVELOPE row gap, BREAK RATE's tick glyph,
 * MIX LEVEL in the label row, the inset SONG pill and one rounded modal. */
#define SMC_UI_MAIN unused_smc_ui_main
#include "smc_ui_test.c"

static void paint(int view, int part, int page, int help, int light)
{
    setup(view, part);
    proj.set.palette = light ? 5 : 0;
    palette_set(proj.set.palette);
    *page_of(view) = (uint8_t)page;
    build_pages();
    ui.help = (uint8_t)help;
    held_btn = ui.btn = help ? (1u << (help - 1)) : 0;
    ui.touched = -1; ui.touch_until = 0; ui.msg_until = 0;
    memset(blit_hash, 0, sizeof blit_hash);
    memset(cv_tile_valid, 0, sizeof cv_tile_valid);
    ui_frame();
}
static void repaint(void)
{
    ui.touched = -1; ui.touch_until = 0; ui.msg_until = 0;
    memset(blit_hash, 0, sizeof blit_hash);
    memset(cv_tile_valid, 0, sizeof cv_tile_valid);
    ui_frame();
}
static uint16_t at(int x, int y) { return fb[y * 240 + x]; }
/* ink: differs from the reference background pixel by more than a step */
static int ink(int x, int y, uint16_t bg)
{
    uint16_t a = swap16(at(x, y)), b = swap16(bg);
    int dr = ((a >> 11) & 31) - ((b >> 11) & 31), dg = ((a >> 5) & 63) - ((b >> 5) & 63), db = (a & 31) - (b & 31);
    return dr > 2 || dr < -2 || dg > 4 || dg < -4 || db > 2 || db < -2;
}
static int col_ink(int x, int y0, int y1, uint16_t bg)
{ for (int y = y0; y < y1; y++) if (ink(x, y, bg)) return 1; return 0; }
static int row_ink(int y, int x0, int x1, uint16_t bg)
{ for (int x = x0; x < x1; x++) if (ink(x, y, bg)) return 1; return 0; }
/* the knob strip's label row: FONT_XS at vc(13,10) on the knob canvas */
enum { LABEL_Y0 = KNOB_Y + 13, LABEL_Y1 = KNOB_Y + 23 };

static void labels_inside(int light)
{
    for (int part = PART_303A; part <= PART_303B; part++)
        for (int help = 0; help < 2; help++) {
            /* 1: TRANSPOSE inside the right border, apart from DIRECTION */
            paint(V_SEQ, part, 0, help, light);
            uint16_t bg = at(120, KNOB_Y + 40);
            for (int x = 234; x < 236; x++) CHECK(!col_ink(x, LABEL_Y0, LABEL_Y1, bg));
            CHECK(col_ink(230, LABEL_Y0, LABEL_Y1, bg) || col_ink(231, LABEL_Y0, LABEL_Y1, bg) ||
                  col_ink(232, LABEL_Y0, LABEL_Y1, bg) || col_ink(233, LABEL_Y0, LABEL_Y1, bg));
            int blank = 0, run = 0;
            for (int x = 150; x < 200; x++) {
                run = col_ink(x, LABEL_Y0, LABEL_Y1, bg) ? 0 : run + 1;
                if (run > blank) blank = run;
            }
            CHECK(blank >= 8);
            /* 2: PAT SOUND and FREE PLAY inset from the left border */
            for (int page = 1; page <= 2; page++) {
                paint(V_SEQ, part, page, help, light);
                bg = at(120, KNOB_Y + 40);
                for (int x = 4; x < 8; x++) CHECK(!col_ink(x, LABEL_Y0, LABEL_Y1, bg));
                CHECK(col_ink(8, LABEL_Y0, LABEL_Y1, bg) || col_ink(9, LABEL_Y0, LABEL_Y1, bg));
            }
        }
    /* 7: GROOVE help COMPLEXITY inside the left border */
    paint(V_SEQ, PART_BRK, 1, 1, light);
    uint16_t bg = at(120, KNOB_Y + 40);
    for (int x = 0; x < 8; x++) if (x != 3) CHECK(!col_ink(x, LABEL_Y0, LABEL_Y1, at(x, KNOB_Y + 40)));
    CHECK(col_ink(8, LABEL_Y0, LABEL_Y1, bg) || col_ink(9, LABEL_Y0, LABEL_Y1, bg));
}
/* 3: three blank rows between the ENVELOPE title and its first labels */
static void envelope_gap(int light)
{
    static const struct { unsigned kind; int y0, y1; } env[] = {{3, 125, 150}, {0, 175, 200}};
    for (unsigned e = 0; e < 2; e++)
        for (int part = PART_303A; part <= PART_303B; part++) {
            setup(V_PART, part);
            proj.set.palette = light ? 5 : 0; palette_set(proj.set.palette);
            CHECK(engine_bass_select_preset(part - PART_303A, env[e].kind, 0, &proj.sound) == 0);
            for (int b = 0; b < 12; b++) { int32_t a[512]; engine_render(a, 256); }
            build_pages(); repaint();
            uint16_t bg = at(30, env[e].y0);
            int y = env[e].y0, title0, title1, gap = 0;
            while (y < env[e].y1 && !row_ink(y, 10, 60, bg)) y++;
            title0 = y;
            while (y < env[e].y1 && row_ink(y, 10, 60, bg)) y++;
            title1 = y;
            while (y < env[e].y1 && !row_ink(y, 10, 60, bg)) { y++; gap++; }
            CHECK(title1 - title0 >= 6 && title1 - title0 <= 9);   /* the row title */
            CHECK(gap == 3);
        }
}
/* 5: BREAK RATE 1/16 draws four tick bars (the |||| glyph), page and help */
static int tick_bars(int y0, int y1)
{
    uint16_t c = swap16(part_col());
    int bars = 0, prev = 0;
    for (int x = 8; x < 56; x++) {
        int full = 1;
        for (int y = y0; y < y1; y++) if (fb[y * 240 + x] != c) { full = 0; break; }
        if (full && !prev) bars++;
        prev = full;
    }
    return bars;
}
static void break_rate(int light)
{
    paint(V_SEQ, PART_BRK, 0, 0, light);
    CHECK(tick_bars(176, 191) == 4);
    for (int help = 1; help <= NB; help++) {
        paint(V_SEQ, PART_BRK, 0, help, light);
        CHECK(tick_bars(189, 204) == 4);
    }
}
/* 8: 909/808 MIX: LEVEL in the label row with PAN, REV and DLY */
static void mix_level(int light)
{
    for (int part = PART_909; part <= PART_808; part++)
        for (int page = 1; page <= 2; page++) {
            paint(V_MIX, part, page, 0, light);
            uint16_t bg = at(120, KNOB_Y + 40);
            int level0 = -1, pan0 = -1;
            for (int y = KNOB_Y + 11; y < KNOB_Y + 30 && level0 < 0; y++) if (row_ink(y, 14, 46, bg)) level0 = y;
            for (int y = KNOB_Y + 11; y < KNOB_Y + 30 && pan0 < 0; y++) if (row_ink(y, 76, 104, bg)) pan0 = y;
            CHECK(level0 >= 0 && level0 == pan0);
            for (int y = KNOB_Y + 66; y < KNOB_Y + 76; y++) CHECK(!row_ink(y, 14, 46, bg));
        }
}
static void master_wave_status(int light)
{
    uint16_t master[240 * BAND_H];
    paint(V_MIX, PART_909, MIX_FIRST_KIT_PAGE + NKIT, 0, light);
    const uint16_t trace = swap16(part_col());
    for (int x = 4; x < 12; ++x) {
        CHECK(at(x, MAIN_Y + 59) == trace);
        CHECK(at(x, MAIN_Y + 65) != trace);
    }
    shot(light ? "master-light" : "master-dark");
    memcpy(master, fb + (MAIN_Y + BAND_H) * 240, sizeof master);
    paint(V_MIX, PART_909, MIX_FIRST_KIT_PAGE + NKIT + 1, 0, light);
    shot(light ? "wave-light" : "wave-dark");
    CHECK(!memcmp(master, fb + (MAIN_Y + BAND_H) * 240, sizeof master));
}

static void mixer_strip_names_fit(int light)
{
    paint(V_MIX, PART_909, 0, 0, light);
    for (int voice = 0; voice < 2; voice++) {
        int32_t audio[512];
        CHECK(engine_bass_select_preset(voice, ORIGINAL_SOUND_SYNTHONE, 0, &proj.sound) == 0);
        for (int n = 0; n < 128 && engine_bass_preset_pending(voice); n++)
            engine_render(audio, 256);
        CHECK(engine_bass_bank(voice) == ORIGINAL_SOUND_SYNTHONE);
    }
    const char *names[NPARTS];
    mix_strip_names(names);
    for (int pos = 0; pos < NPARTS; pos++) CHECK(tw(&FONT_T, names[pos]) <= 34);
    CHECK(strcmp(names[part_position(PART_303A)], names[part_position(PART_303B)]));
    repaint();
    shot(light ? "mixer-two-synth-one-light" : "mixer-two-synth-one-dark");
}

static int selected_word_row(int x0, int x1, int from_bottom)
{
    for (int i = 3; i < 38; i++) {
        int y = MAIN_Y + (from_bottom ? 40 - i : i);
        for (int x = x0; x < x1; x++)
            if (at(x, y) == swap16(C_WHITE)) return y;
    }
    return -1;
}

static void settings_row(int light)
{
    paint(V_HOME, PART_909, 0, 0, light);
    button_tap(B_GLO);
    list_move(3);
    button_tap(B_SEL);
    CHECK(ui.glo_section == 3 && ui.list_sel == 0);
    repaint();
    shot(light ? "keys-screen-light" : "keys-screen-dark");
    int label = selected_word_row(8, 70, 0), value = selected_word_row(198, 226, 0);
    CHECK(label >= 0 && value >= 0 && abs(label - value) <= 1);
    label = selected_word_row(8, 70, 1);
    value = selected_word_row(198, 226, 1);
    CHECK(label >= 0 && value >= 0 && abs(label - value) <= 1);
}

/* 9: the SONG row pill inset from the screen edge, its number clear of the cap */
static void song_pill(int light)
{
    paint(V_SONG, 0, 0, 0, light);
    int y = MAIN_Y + 14 + 6;                  /* the first bar row's middle */
    uint16_t screen = at(1, MAIN_Y + 60);
    for (int x = 0; x < 3; x++) CHECK(at(x, y) == screen);
    CHECK(at(3, y) != screen);
    uint16_t face = at(20, y);
    for (int x = 6; x < 9; x++) CHECK(!col_ink(x, MAIN_Y + 18, MAIN_Y + 22, face));
    CHECK(col_ink(9, MAIN_Y + 16, MAIN_Y + 24, face) || col_ink(10, MAIN_Y + 16, MAIN_Y + 24, face));
}

static void song_row_clearance(int light)
{
    paint(V_SONG, PART_909, 0, 0, light);
    shot(light ? "song-empty-light" : "song-empty-dark");
    const uint16_t edge = swap16(SOUND_SELECT_EDGE);
    const uint16_t word = swap16(C_WHITE);
    int top = -1, bottom = -1, first = -1, last = -1;
    for (int y = MAIN_Y + 10; y < MAIN_Y + 45; y++) {
        if (at(130, y) == edge) { if (top < 0) top = y; bottom = y; }
        for (int x = 50; x < 97; x++) {
            if (at(x, y) != word) continue;
            if (first < 0) first = y;
            last = y;
        }
    }
    CHECK(top >= 0 && first >= top + 2 && last <= bottom - 2 && last >= first);
}
/* 10: one rounded red outline: round bottom corners, a straight side */
static void modal_frame(int light, int clear)
{
    setup(V_HOME, PART_909);
    proj.set.palette = light ? 5 : 0; palette_set(proj.set.palette);
    if (clear) {
        button_tap(B_GLO); ui.list_sel = 4; button_tap(B_SEL);
        for (int r = 0; r < ui.list_n; r++)
            if (list_rows[r].kind == R_ACT && list_rows[r].a == ACT_CLEAR_PAT) ui.list_sel = (uint8_t)r;
        button_tap(B_SEL);
    } else ask(ACT_RESET, 0, "RESET PROJECT", "SAMPLES KEPT; EDITS LOST");
    CHECK(ui.overlay == O_ASK);
    repaint();
    uint16_t red = swap16(RGB(255, 80, 60));
    int top = MAIN_Y + 10, bot = MAIN_Y + BAND_H + 44;
    for (int y = top + 6; y <= bot - 6; y++) { CHECK(at(6, y) == red); CHECK(at(233, y) == red); CHECK(at(5, y) != red); CHECK(at(7, y) != red); }
    CHECK(at(6, bot) != red && at(233, bot) != red && at(6, top) != red && at(233, top) != red);
    for (int x = 12; x < 228; x++) { CHECK(at(x, top) == red); CHECK(at(x, bot) == red); }
}
int main(void)
{
    for (int light = 0; light < 2; light++) {
        labels_inside(light);
        envelope_gap(light);
        break_rate(light);
        mix_level(light);
        master_wave_status(light);
        mixer_strip_names_fit(light);
        settings_row(light);
        song_pill(light);
        song_row_clearance(light);
        modal_frame(light, 0);
        modal_frame(light, 1);
    }
    printf("PAGE-WRONG 6f0cd654 list: %u checks PASS\n", checks);
    return 0;
}
