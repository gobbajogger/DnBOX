/* SPDX-License-Identifier: GPL-3.0-only */
/* Verify FONT_T label spacing and Chicago's column-local octave controls. */
#define SMC_UI_MAIN retained_fixture_main
#include "smc_ui_test.c"

enum { STRIP_GAP = 3 };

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

/* Expected centered positions, allowing the three-pixel inter-label gap. */
static void place(const char *const s[8], int left[8])
{
    int w[8], i;
    for (i = 0; i < 8; i++) {
        w[i] = (int)tw(&FONT_T, s[i]);
        left[i] = i * 30 + 15 - w[i] / 2;
        if (left[i] < 0) left[i] = 0;
    }
    for (i = 1; i < 8; i++) {
        int minl = left[i - 1] + w[i - 1] + STRIP_GAP;
        if (left[i] < minl) left[i] = minl;
    }
}

static void row(const char *name, int y, const char *const s[8], const int stay[8])
{
    int i, left[8], w;
    ui_frame();
    place(s, left);
    for (i = 0; i < 8; i++) {
        w = (int)tw(&FONT_T, s[i]);
        int nat = i * 30 + 15 - w / 2;
        if (nat < 0) nat = 0;
        if (i) CHECK(left[i] - (left[i - 1] + (int)tw(&FONT_T, s[i - 1])) >= STRIP_GAP);
        if (stay[i]) {
            if (left[i] != nat)
                fprintf(stderr, "SMC_STRIP_WORDS %s y=%d [%d] [%s] would move %d -> %d\n",
                        name, y, i, s[i], nat, left[i]);
            CHECK(left[i] == nat);
        }
        if (!word_at(y, s[i], left[i]))
            fprintf(stderr, "SMC_STRIP_WORDS %s y=%d [%d] [%s] not at %d\n", name, y, i, s[i], left[i]);
        CHECK(word_at(y, s[i], left[i]));
        (void)w;
    }
    shot(name);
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

int main(void)
{
    const int stay909[8] = {1, 1, 0, 1, 1, 1, 1, 1};          /* DEPTH moves */
    const int stay808[8] = {1, 1, 1, 0, 0, 1, 1, 1};          /* DECAY, ACCENT move */
    const int stayclap[8] = {1, 1, 1, 1, 0, 1, 1, 1};         /* ACCENT moves */
    const int stayfx[8] = {1, 1, 0, 1, 1, 1, 1, 1};           /* LOW CUT moves */
    const int staybrk[8] = {1, 1, 0, 0, 1, 1, 1, 1};          /* B CHANCE, PITCH move */
    const int stayall[8] = {1, 1, 1, 1, 1, 1, 1, 1};
    const char *r909[8] = {"TUNE", "ATTACK", "DEPTH", "PITCH", "DECAY", "--", "--", "--"};
    const char *r808[8] = {"TUNE", "TONE", "ATTACK", "DECAY", "ACCENT", "--", "--", "--"};
    const char *rcl[8] = {"TUNE", "ATTACK", "TYPE", "DECAY", "ACCENT", "--", "--", "--"};
    const char *rfx[8] = {"DECAY", "TONE", "LOW CUT", "--", "TIME", "FDBK", "TONE", "TAPE"};
    const char *rb[8] = {"LOOP A", "LOOP B", "B CHANCE", "PITCH", "--", "--", "--", "--"};
    const char *r303[8] = {"WAVE", "GLIDE", "--", "--", "CUTOFF", "PEAK", "ENV", "--"};
    const char *r303a[8] = {"WAVE", "LEVEL", "SUB", "PITCH", "WAVE", "LEVEL", "TUNE", "DEPTH"};
    int light, y = MAIN_Y + 14;

    for (light = 0; light < 2; light++) {
        const char *L = light ? "-light" : "";
        char n[96];
#define SH(fmt, y, s, stay) do { snprintf(n, sizeof n, fmt "%s", L); row(n, y, s, stay); } while (0)

        page(V_PART, PART_909, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-909-kick-knob1", y, r909, stay909);

        page(V_PART, PART_808, 0, 6); theme(light); knob(1, 4);
        SH("popup-part-808-clap-knob2", y, r808, stay808);

        page(V_PART, PART_808, 0, 6); smc.sel[PART_808] = 6; build_pages(); theme(light); knob(1, 4);
        SH("x-popup-part-808-clap-sel-knob2", y, rcl, stayclap);

        page(V_FX, PART_909, 0, 0); theme(light); knob(0, 4);
        SH("popup-fx-knob1", y, rfx, stayfx);

        page(V_PART, PART_BRK, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-break-knob1", y, rb, staybrk);

        page(V_PART, PART_303B, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-303b-knob1", y, r303, stayall);
        snprintf(n, sizeof n, "popup-part-303b-knob1-values%s", L);
        chicago_values(n);

        page(V_PART, PART_303A, 0, 0); theme(light); knob(0, 4);
        SH("popup-part-303a-knob1", y, r303a, stayall);
#undef SH
    }
    printf("PASS smc strip words (%u checks)\n", checks);
    return 0;
}
