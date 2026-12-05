/* SPDX-License-Identifier: GPL-3.0-only */
/* Real SMC MIDI input and native framebuffer for the FX and fill footers. */
#define SMC_UI_MAIN retained_fixture_main
#include "smc_ui_test.c"

static uint16_t footer[240 * KNOB_H];
static unsigned palette, failures;

static double luminance(uint16_t pixel)
{
    uint16_t color = swap16(pixel);
    double channel[] = {(color >> 11) / 31.0, ((color >> 5) & 63) / 63.0,
                        (color & 31) / 31.0};
    for (unsigned i = 0; i < 3; i++) {
        double v = channel[i];
        channel[i] = v <= 0.04045 ? v / 12.92 : pow((v + 0.055) / 1.055, 2.4);
    }
    return 0.2126 * channel[0] + 0.7152 * channel[1] + 0.0722 * channel[2];
}

/* A native opaque white mask identifies the actual glyph pixels. Read their
 * colors and an empty point on the same surface from the production frame. */
static void check_mask(const char *name, int bg_x, int bg_y, double minimum)
{
    unsigned pixels = 0;
    double lowest = 21.0, bg = luminance(footer[240 * bg_y + bg_x]) + 0.05;
    cv_commit_popup_knobs();
    for (unsigned i = 0; i < sizeof footer / sizeof *footer; i++) {
        if (fb[240 * KNOB_Y + i] != swap16(RGB(255,255,255))) continue;
        pixels++;
        double fg = luminance(footer[i]) + 0.05;
        double contrast = fg > bg ? fg / bg : bg / fg;
        if (contrast < lowest) lowest = contrast;
    }
    CHECK(pixels);
    if (lowest < minimum) {
        fprintf(stderr, "SMC %s %s contrast %.2f:1, expected %.1f:1\n",
                PALETTES[palette].name, name, lowest, minimum);
        failures++;
    }
}

static void check_text(const char *label, int y, const felucca_font_t *font,
                       const char *text, int center)
{
    cv_begin(240, KNOB_H, RGB(0,0,0));
    text_c(center, y, font, text, RGB(255,255,255));
    check_mask(label, 220, y, 4.5);
}

static void check_icon(const char *label, int x, int y, int glyph, int scale,
                       int bg_x, int bg_y)
{
    cv_begin(240, KNOB_H, RGB(0,0,0));
    ui_pictogram(x, y, glyph, scale, RGB(255,255,255));
    check_mask(label, bg_x, bg_y, 3.0);
}

static void render_footer(const char *state)
{
    char name[48];
    ui_frame();
    CHECK(smc_ui_active() && smc_ui.kind == 3);
    memcpy(footer, fb + 240 * KNOB_Y, sizeof footer);
    snprintf(name, sizeof name, "%s-%s", PALETTES[palette].name, state);
    shot(name);
}

static void test_held_fx(void)
{
    message(0x90, 0, 127);  /* 909 REC throws reverb on the ROOM FX page. */
    CHECK(smc_fx_header_note() == 0);
    render_footer("held-fx");
    check_text("held FX chord", 10, &FONT_B, "FX + < >", 146);
    check_text("held FX name", 34, &FONT_M, "REV THROW", 120);
    check_icon("held FX hold", 15, 10, UI_G_HOLD, 1, 12, 10);
    check_icon("held FX effect", 33, 10, UI_G_FX_REVERB, 1, 12, 10);
    check_icon("held FX previous", 16, 42, UI_G_PREV, 2, 10, 42);
    check_icon("held FX next", 206, 42, UI_G_NEXT, 2, 230, 42);
    message(0x80, 0, 0);
}

static void test_fill(void)
{
    message(0x90, 2, 127);  /* BREAK REC requests a fill on the next bar. */
    CHECK(seq.fill_req && smc_ui.action == 2);
    render_footer("queued-fill");
    check_icon("queued fill pattern", 15, 15, UI_G_PATTERN, 2, 9, 15);
    check_icon("queued fill roll", 49, 14, UI_G_FX_STUTTER, 2, 9, 15);
    check_icon("queued fill hold", 84, 19, UI_G_HOLD, 1, 9, 15);
    check_icon("fill previous", 137, 25, UI_G_PREV, 2, 131, 25);
    check_icon("fill next", 207, 25, UI_G_NEXT, 2, 232, 25);
    check_icon("fill replaced effect", 166, 21, UI_G_FX_REVERB, 3, 131, 25);
    check_icon("fill replaced hold", 175, 54, UI_G_HOLD, 1, 131, 54);
    cv_begin(240, KNOB_H, RGB(0,0,0));
    cv_rect(12, 52, 7, 12, RGB(255,255,255));
    check_mask("queued fill bars", 9, 52, 3.0);

    /* The sequencer has reached the bar boundary. Test the advancing cue
     * independently of simulated audio time. */
    seq.fill_on = 1;
    render_footer("active-fill");
    check_icon("active fill play", 84, 19, UI_G_PLAY, 1, 9, 15);
    cv_begin(240, KNOB_H, RGB(0,0,0));
    cv_rect(12, 52, 7, 12, RGB(255,255,255));
    check_mask("active fill bars", 9, 52, 3.0);
    message(0x80, 2, 0);
    CHECK(!seq.fill_req);
}

int main(void)
{
    for (palette = 0; palette < NPALETTES; palette++) {
        setup(V_FX, PART_303A);
        pref_set(PR(R_PALETTE, 0, 0, 0), palette);
        test_held_fx();
        test_fill();
    }
    CHECK(!failures);
    printf("PASS held FX and queued/active fill framebuffer contrast in all %u palettes (%u checks)\n",
           palette, checks);
    return 0;
}
