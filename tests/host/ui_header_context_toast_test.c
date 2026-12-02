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

static void check_pickup_context(const char *pattern, const char *range, int stacked)
{
    cv_begin(240, HDR_H, C_BLACK);
    night_panel(0, 0, 240, HDR_H, 0);
    int title_y = stacked ? vc(&FONT_T, 0, HDR_H / 2) : 4;
    int title_end = cv_text(132, title_y, &FONT_T, pattern, C_WHITE);
    if (range)
        cv_text(stacked ? 132 : title_end + 3,
                stacked ? vc(&FONT_T, HDR_H / 2, HDR_H / 2) : title_y,
                &FONT_T, range, SOUND_GRAY);
    text_r(215, 3, &FONT_T, "275", C_HI);
    for (int y = 0; y < HDR_H; ++y) {
        for (int x = 132; x < 175; ++x)
            CHECK(fb[y * 240 + x] == cv_px[y * 240 + x]);
        for (int x = 198; x < 217; ++x)
            CHECK(fb[y * 240 + x] == cv_px[y * 240 + x]);
    }
}

static void check_pickup_at_song_ends(int light)
{
    setup(V_SEQ, PART_909);
    palette_set(light ? 5 : 0);
    song_fill(NSONG - 1);
    seq.song_on = seq.playing = 1;
    seq.metro_view = 3;
    seq.bpm = 275;
    ui.rec = 1;
    host_battery_level = 2;
    say("PICK F1 UP", 0);
    for (int last = 0; last < 2; ++last) {
        const char *bar = last ? "BAR 192" : "BAR 1";
        seq.song_pos = last ? NSONG - 1 : 0;
        cur_pat()->drum[PART_909].len = 16;
        ui.spage = 0;
        draw_header();
        CHECK(fb[9 * 240 + 179] == swap16(C_WHITE));
        CHECK(fb[9 * 240 + 190] == swap16(RGB(255, 50, 50)));
        CHECK(fb[5 * 240 + 219] == swap16(SOUND_GRAY));
        check_pickup_context(bar, NULL, 0);
        memcpy(idle_header, fb, sizeof idle_header);

        cur_pat()->drum[PART_909].len = 32;
        ui.spage = 1;
        draw_header();
        for (int y = 0; y < HDR_H; ++y)
            for (int x = 0; x < 240; ++x)
                if (x < 126 || x >= 175) {
                    int i = y * 240 + x;
                    if (fb[i] != idle_header[i])
                        fprintf(stderr, "PICKUP_CONTEXT_OVERFLOW %s x=%d y=%d\n", bar, x, y);
                    CHECK(fb[i] == idle_header[i]);
                }
        check_pickup_context(bar, "17-32", 1);
    }
    seq.song_on = 0;
    seq.ppat[PART_909] = 15;
    cur_pat()->drum[PART_909].len = 64;
    ui.spage = 3;
    draw_header();
    check_pickup_context("P16", "49-64", 0);
}

static void check_save_marks(int light)
{
    unsigned masks[4] = {0};
    setup(V_HOME, PART_909);
    palette_set(light ? 5 : 0);
    ui.msg_until = 0;
    for (int state = SAVE_SAVED; state <= SAVE_FAILED; ++state) {
        ui.dirty = state == SAVE_UNSAVED;
        save_wait = state == SAVE_QUEUED;
        ui.save_failed = state == SAVE_FAILED;
        CHECK(save_state() == state);
        draw_header();
        uint16_t ink = state == SAVE_FAILED ? (light ? RGB(166,45,33) : RGB(255,70,70)) :
                       state == SAVE_QUEUED ? SOUND_AMBER : state == SAVE_UNSAVED ? SOUND_GRAY : SOUND_FACE;
        CHECK(fb[3 * 240 + 211] == swap16(ink));
        for (int y = 1; y < 6; ++y)
            for (int x = 209; x < 214; ++x)
                if (fb[y * 240 + x] != swap16(SOUND_FACE))
                    masks[state] |= 1u << ((y - 1) * 5 + x - 209);
    }
    CHECK(masks[SAVE_SAVED] == 0);
    for (int state = SAVE_UNSAVED; state <= SAVE_FAILED; ++state)
        for (int earlier = SAVE_SAVED; earlier < state; ++earlier)
            CHECK(masks[state] != masks[earlier]);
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
        check_pickup_at_song_ends(light);
        check_save_marks(light);
    }
    printf("ui header context: %u checks PASS\n", checks);
    return 0;
}
