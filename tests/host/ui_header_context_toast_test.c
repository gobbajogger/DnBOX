/* SPDX-License-Identifier: GPL-3.0-only */
/* Routine header cues preserve the current page, transport and battery. */
#define SMC_UI_MAIN unused_smc_ui_main
#include "smc_ui_test.c"

static uint16_t idle_header[240 * HDR_H];

static void check_context(const char *msg, const char *suffix, const char *label, int held)
{
    ui.msg_until = 0;
    draw_header();
    memcpy(idle_header, fb, sizeof idle_header);
    say(msg, suffix);
    uint32_t deadline = ui.msg_until;
    CHECK((int32_t)(deadline - plat_ms()) > 0);
    for (int pass = 0; pass < 2; ++pass) {
        if (pass) now_ms = deadline - 1;
        draw_header();
        unsigned changed = 0;
        for (int y = 0; y < HDR_H; ++y)
            for (int x = 0; x < 240; ++x) {
                unsigned i = (unsigned)y * 240 + x;
                if (held || x < 126 || x >= 168)
                    CHECK(fb[i] == idle_header[i]);
                else
                    changed += fb[i] != idle_header[i];
            }
        CHECK(held || changed > 0);
        CHECK(ui.msg_until == deadline);
        if (!held) {
            /* The complete label fits the bounded context, not merely a fragment. */
            CHECK(tw(&FONT_T, label) <= 40);
            cv_begin(240, HDR_H, C_BLACK);
            cv_text_clip(128,4,&FONT_T,label,C_AMB,126,168);
            unsigned ink = 0;
            for (int y = 0; y < HDR_H; ++y)
                for (int x = 126; x < 168; ++x) {
                    unsigned i = (unsigned)y * 240 + x;
                    if (cv_px[i] == swap16(C_AMB)) {
                        CHECK(fb[i] == cv_px[i]);
                        ++ink;
                    }
                }
            CHECK(ink > 0);
        }
    }
    now_ms = deadline;
    draw_header();
    CHECK(ui.msg_until == 0);
    CHECK(!memcmp(idle_header, fb, sizeof idle_header));
}

int main(void)
{
    for (int light = 0; light < 2; ++light) {
        setup(V_HOME, PART_909);
        proj.set.palette = light ? 5 : 0;
        palette_set(proj.set.palette);
        check_context("SAVED", 0, "SAVED", 0);
        check_context("NEXT: PAT ", "16", "> P16", 0);
        /* Drive the same snapshot with the transport and unsaved marks on. */
        ui.dirty = 1;
        seq.playing = 1;
        check_context("NEXT: PAT ", "16", "> P16", 0);
        setup(V_PART, PART_303A);
        proj.set.palette = light ? 5 : 0;
        palette_set(proj.set.palette);
        ui.held_step = -1;
        check_context("SAVED", 0, "SAVED", 0);
        check_context("NEXT: PAT ", "2", "> P2", 0);
        ui.rec = 0;
        ui.held_step = 3;
        CHECK(lock_step() == 3);
        check_context("SAVED", 0, "SAVED", 1);
        check_context("NEXT: PAT ", "16", "> P16", 1);
    }
    printf("ui header context: %u checks PASS\n", checks);
    return 0;
}
