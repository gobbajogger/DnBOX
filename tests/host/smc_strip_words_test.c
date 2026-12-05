/* SPDX-License-Identifier: GPL-3.0-only */
/* The encoder words stay centered within their physical SMC strips. */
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

static int font_ink(const char *s, uint16_t *pix, int *w)
{
    int n = 0, yy, xx;
    *w = (int)tw(&FONT_T, s);
    cv_begin(240, 16, 0);
    cv_text(0, 0, &FONT_T, s, C_WHITE);
    for (yy = 0; yy < FONT_T.h; yy++)
        for (xx = 0; xx < *w; xx++)
            pix[n++] = cv_px[yy * 240 + xx];
    return n;
}

static int n_glyph(const uint16_t *pix, int n)
{
    int i, g = 0;
    for (i = 0; i < n; i++) if (pix[i] == swap16(C_WHITE)) g++;
    return g;
}

static int word_at(int y, const char *s, int x)
{
    uint16_t pix[16 * 64], col[16 * 64];
    int w, n, i, j, g = 0, bc = 0, best = 0;
    n = font_ink(s, pix, &w);
    if (x < 0 || x + w > 240) return 0;
    for (i = 0; i < n; i++) {
        uint16_t p;
        if (pix[i] != swap16(C_WHITE)) continue;
        p = fb[(y + i / w) * 240 + x + i % w];
        if (p == 0 || p == swap16(C_LINE)) continue;   /* the line under the labels may meet the last row */
        col[g++] = p;
    }
    if (g * 5 < n_glyph(pix, n) * 4) return 0;
    for (i = 0; i < g; i++) {
        int c = 1;
        for (j = i + 1; j < g; j++) if (col[j] == col[i]) c++;
        if (c > bc) { bc = c; best = i; }
    }
    if (bc * 5 < n_glyph(pix, n) * 4) return 0;
    for (i = 0; i < n; i++) {
        if (pix[i] == swap16(C_WHITE)) continue;
        if (fb[(y + i / w) * 240 + x + i % w] != col[best]) return 1;
    }
    return 0;
}

static void check_owned_word(int y, int strip, const char *word)
{
    int width = tw(&FONT_T, word);
    CHECK(width <= 28);
    if (!word_at(y, word, strip * 30 + 15 - width / 2)) {
        fprintf(stderr, "SMC strip %d misses centered %s at y=%d\n", strip + 1, word, y);
        CHECK(0);
    }
}

static void row(const char *name, int y, const char *const words[8])
{
    ui_frame();
    for (int strip = 0; strip < 8; strip++)
        check_owned_word(y, strip, words[strip]);
    shot(name);
}

static void wide_page_words(int light)
{
    page(V_SEQ, PART_BRK, 0, 0);
    theme(light);
    smc_page_set(1);
    knob(0, 4);
    ui_frame();
    check_owned_word(MAIN_Y + 14, 4, "2X");
    check_owned_word(MAIN_Y + 14, 7, "8X");
    shot(light ? "break-groove-light" : "break-groove-dark");

    page(V_PART, PART_303B, 0, 0);
    theme(light);
    smc_page_set(6);
    /* The original-sound selector has its own display order. */
    int choice = 0;
    while (choice < ORIGINAL_CHICAGO_FX_CHOICES &&
           strcmp(original_sound_fx_name(choice), "COMPRESSOR"))
        choice++;
    CHECK(choice < ORIGINAL_CHICAGO_FX_CHOICES);
    pref_set(smc_knob_target(0), choice);
    pref_set(smc_knob_target(1), 127);
    knob(1, 1);
    ui_frame();
    check_owned_word(MAIN_Y + 46, 0, "COMP");
    check_owned_word(MAIN_Y + 46, 1, "100");
    shot(light ? "chicago-effect-light" : "chicago-effect-dark");
}

int main(void)
{
    const char *r909[8] = {"TUNE", "ATK", "DEPTH", "PITCH", "DECAY", "--", "--", "--"};
    const char *r808[8] = {"TUNE", "TONE", "ATK", "DECAY", "ACC", "--", "--", "--"};
    const char *rcl[8] = {"TUNE", "ATK", "TYPE", "DECAY", "ACC", "--", "--", "--"};
    const char *rfx[8] = {"DECAY", "TONE", "HPF", "--", "TIME", "FDBK", "TONE", "TAPE"};
    const char *rb[8] = {"LOOP A", "LOOP B", "B CH", "PITCH", "--", "--", "--", "--"};
    const char *r303[8] = {"WAVE", "GLIDE", "--", "--", "CUT", "PEAK", "ENV", "--"};
    const char *r303a[8] = {"WAVE", "LEVEL", "SUB", "PITCH", "WAVE", "LEVEL", "TUNE", "DEPTH"};
    int light, y = MAIN_Y + 14, vy = MAIN_Y + 46;
    char v[8][32];
    const char *pv[8];
    int i;

    for (light = 0; light < 2; light++) {
        wide_page_words(light);
        const char *L = light ? "-light" : "";
        char n[96];
#define SH(fmt, y, s) do { snprintf(n, sizeof n, fmt "%s", L); row(n, y, s); } while (0)

        page(V_PART, PART_909, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-909-kick-knob1", y, r909);

        page(V_PART, PART_808, 0, 6); theme(light); knob(1, 4);
        SH("popup-part-808-clap-knob2", y, r808);

        page(V_PART, PART_808, 0, 6); smc.sel[PART_808] = 6; build_pages(); theme(light); knob(1, 4);
        SH("x-popup-part-808-clap-sel-knob2", y, rcl);

        page(V_FX, PART_909, 0, 0); theme(light); knob(0, 4);
        SH("popup-fx-knob1", y, rfx);

        page(V_PART, PART_BRK, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-break-knob1", y, rb);

        page(V_PART, PART_303B, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-303b-knob1", y, r303);
        for (i = 0; i < 8; i++) {
            pref_t k = smc_knob_target(i);
            if (k.kind == R_NONE) put_s(v[i], "--");
            else { char unit[12]; pref_value_of(k, pref_get(k), v[i], unit); }
            pv[i] = v[i];
        }
        CHECK(!strcmp(v[0], "SAW/PUL"));
        pv[0] = "S+P";
        snprintf(n, sizeof n, "popup-part-303b-knob1-values%s", L);
        row(n, vy, pv);

        page(V_PART, PART_303A, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-303a-knob1", y, r303a);
#undef SH
    }
    printf("PASS smc strip words (%u checks)\n", checks);
    return 0;
}
