/* SPDX-License-Identifier: GPL-3.0-only */
/* Real production framebuffer/input/engine regression. Missing SEQ keys, lost
 * stored chord pitches, a wrong pattern owner and invented playheads must fail.
 * Pixel witnesses below are hand-derived from the approved 240x240 GEN roll. */
#define SMC_UI_MAIN retained_fixture_main
#if X0X_CANVAS_TAPE && X0X_CANVAS_TAPE_FINAL
/* Compile the shared fixture's unused legacy drum-title check as its existing
 * production-tape fixtures do; the roll still uses the real display path. */
#define cv_commit_rect(region, x, y) cv_tape_commit_whole_main()
#endif
#include "smc_ui_test.c"
#if X0X_CANVAS_TAPE && X0X_CANVAS_TAPE_FINAL
#undef cv_commit_rect
#endif

static unsigned failures, expectations;
static int force_frames = 1, report_frames;
#define EXPECT(x, tag) do { ++expectations; if (!(x)) { ++failures; \
    fprintf(stderr, "FAIL %s line=%d owner=%d bank=%d theme=%d\n", tag, __LINE__, \
            bidx(), engine_bass_bank(bidx()), ui_theme_light); } } while (0)
static uint16_t pixel(int x, int y) { return fb[y * 240 + x]; }
static uint16_t ordinary_note(void)
{
    return swap16(dim(part_col(), ui_theme_light ? 14 : 9));
}

static const uint8_t chord_notes[] = {48, 52, 55, 60, 64, 72};
static const int chord_y[] = {137, 118, 104, 81, 63, 26};
static const int column_x[] = {36,48,60,72,87,99,111,123,138,150,162,174,189,201,213,225};

static void render(const char *tag)
{
    char name[96];
    snprintf(name, sizeof name, "%s-part%d-bank%d-%s", tag, bidx(),
             engine_bass_bank(bidx()), ui_theme_light ? "light" : "dark");
    ui.touched = -1; ui.touch_until = ui.msg_until = 0;
    if (force_frames) {
        memset(cv_tile_valid, 0, sizeof cv_tile_valid);
        memset(blit_hash, 0, sizeof blit_hash);
    }
#if X0X_CANVAS_TAPE
    unsigned rejects = cv_tape_rejects;
#endif
    ui_frame();
#if X0X_CANVAS_TAPE
    EXPECT(cv_tape_rejects == rejects, "PIANO_ROLL_TAPE_REJECTED");
#endif
    if (tag) shot(name);
    if (report_frames) {
        uint64_t hash = UINT64_C(1469598103934665603);
        for (unsigned n = 0; n < 240 * 240; ++n) hash = (hash ^ fb[n]) * UINT64_C(1099511628211);
        printf("FRAME %s %016llx\n", name, (unsigned long long)hash);
    }
}

static void prime(int owner, int bank, int light)
{
    setup(V_SEQ, PART_303A + owner);
    CHECK(!engine_bass_select_preset(owner, bank, 0, &proj.sound));
    for (int n = 0; n < 1024 && engine_bass_preset_pending(owner); ++n) {
        int32_t audio[512]; engine_render(audio, 256);
    }
    CHECK(engine_bass_bank(owner) == bank);
    pref_set((pref_t)PR(R_PALETTE, 0, 0, 0), light ? 5 : 0);
    CHECK(ui_theme_light == light);
    memset(proj.arr.lane, 0, sizeof proj.arr.lane);
    bpart_t *bp = &cur_pat()->bass[owner];
    memset(bp->step, 0, sizeof bp->step);
    bp->len = 16; bp->transpose = 24;
    ui.held_step = -1; ui.rec = 0; ui.spage = 0;
    *page_of(V_SEQ) = 0; build_pages();
}

static void check_backdrop(void)
{
    /* Range 48..72: C# is a short black key, with white behind it. */
    if (ui.view == V_SEQ && !arp_seq_page()) {
        EXPECT(pixel(20, 132) == swap16(ROLL_KEY_BLACK), "SEQ_KEYBOARD_BLACK_KEY_MISSING");
        EXPECT(pixel(7, 132) == swap16(ROLL_KEY_WHITE), "SEQ_KEYBOARD_KEY_MISSING");
        EXPECT(pixel(20, 137) == swap16(ROLL_KEY_WHITE), "SEQ_KEYBOARD_WHITE_KEY_MISSING");
    } else {
        EXPECT(pixel(6, 126) == swap16(C_LINE), "SEQ_KEYBOARD_BLACK_KEY_MISSING");
        EXPECT(pixel(21, 126) == swap16(C_GRAY), "SEQ_KEYBOARD_KEY_MISSING");
        EXPECT(pixel(6, 130) == swap16(C_GRAY), "SEQ_KEYBOARD_WHITE_KEY_MISSING");
    }
    EXPECT(pixel(86, 25) == swap16(C_DIM), "SEQ_BEAT_RAIL_MISSING");
    EXPECT(pixel(98, 25) == swap16(C_LINE), "SEQ_STEP_RAIL_MISSING");
}

static void check_basic(int owner, int bank, int light)
{
    prime(owner, bank, light);
    bpart_t *bp = &cur_pat()->bass[owner];
    bp->step[0] = (bstep_t){48, G_NOTE, 96};
    bp->step[4] = (bstep_t){60, G_NOTE | BS_ACCENT, 96};
    bp->step[8] = (bstep_t){72, G_NOTE, 96};
    render("seq"); check_backdrop();
    EXPECT(pixel(40, 137) == ordinary_note(), "SEQ_LOW_NOTE_MISSING");
    EXPECT(pixel(91, 81) == swap16(part_col()), "SEQ_ACCENT_MISSING");
    EXPECT(pixel(142, 26) == ordinary_note(), "SEQ_HIGH_NOTE_MISSING");
    EXPECT(pixel(91, 25) != swap16(dim(part_col(), 2)), "STOPPED_PLAYHEAD");
    bpart_t saved = *bp;
    button_tap(B_ARP);
    CHECK(ui.view == V_GEN);
    render("gen-reference"); check_backdrop();
    EXPECT(!memcmp(bp, &saved, sizeof saved), "VIEW_CHANGED_PATTERN");
    button_tap(B_SEQ);
    CHECK(ui.view == V_SEQ);
    render("seq-return"); check_backdrop();
}

static void seed_chord(int step, int count)
{
    bpart_t *bp = &cur_pat()->bass[bidx()];
    bp->step[step] = (bstep_t){chord_notes[0], G_NOTE, 96};
    CHECK(held_chord_set(proj.arr.lane, seq.ppat[ui.part], bidx(), step, chord_notes, count));
}

static void check_chord(int owner, int bank, int light)
{
    prime(owner, bank, light);
    /* Each part may select its own pattern. Pattern zero is a wrong source. */
    seq.ppat[ui.part] = 7;
    seq.ppat[PART_303A + (owner ^ 1)] = 3;
    bpart_t *bp = &cur_pat()->bass[owner];
    memset(bp->step, 0, sizeof bp->step);
    bp->len = 16; bp->transpose = 24;
    seed_chord(0, 6);
    bp->step[1] = (bstep_t){0, G_TIE | (8u << BS_END_SHIFT), 96};
    pattern_t saved_pattern = *cur_pat();
    static lane_t saved_lanes[NLANE];
    memcpy(saved_lanes, proj.arr.lane, sizeof saved_lanes);
    render("chord"); check_backdrop();
    for (unsigned n = 0; n < 6; ++n) {
        EXPECT(pixel(40, chord_y[n]) == ordinary_note(), "CHORD_PITCH_MISSING");
        EXPECT(pixel(52, chord_y[n]) == ordinary_note(), "CHORD_TIE_MISSING");
        EXPECT(pixel(54, chord_y[n]) != ordinary_note(), "CHORD_RELEASE_OVERDRAW");
    }
    EXPECT(!memcmp(cur_pat(), &saved_pattern, sizeof saved_pattern), "SEQ_DRAW_CHANGED_PATTERN");
    EXPECT(!memcmp(proj.arr.lane, saved_lanes, sizeof saved_lanes), "SEQ_DRAW_CHANGED_CHORDS");
    button_tap(B_ARP); render("chord-gen");
    EXPECT(!memcmp(cur_pat(), &saved_pattern, sizeof saved_pattern), "GEN_DRAW_CHANGED_PATTERN");
    EXPECT(!memcmp(proj.arr.lane, saved_lanes, sizeof saved_lanes), "GEN_DRAW_CHANGED_CHORDS");
    button_tap(B_SEQ); render("chord-seq-return");
    memcpy(before_fb, fb, sizeof fb);
    const uint8_t other[] = {12, 127};
    CHECK(held_chord_set(proj.arr.lane, seq.ppat[ui.part], owner ^ 1, 0, other, 2));
    CHECK(held_chord_set(proj.arr.lane, (seq.ppat[ui.part] + 1) % NPAT, owner, 0, other, 2));
    render("chord-isolated");
    EXPECT(!memcmp(before_fb + 240 * 20, fb + 240 * 20, 240 * 122 * sizeof *fb), "CHORD_WRONG_OWNER");
    bp->step[0].flags |= BS_ACCENT;
    held_keys = 1u << WHITE_KEY[0]; ++now_ms; input();
    CHECK(ui.held_step == 0);
    render("chord-held");
    for (unsigned n = 0; n < 6; ++n) {
        EXPECT(pixel(36, chord_y[n]) == swap16(C_WHITE), "CHORD_HELD_OUTLINE_MISSING");
        EXPECT(pixel(40, chord_y[n]) == swap16(part_col()), "CHORD_HELD_ACCENT_MISSING");
    }
    enc_acc[EN_K1] = 1; ++now_ms; input();
    uint8_t moved[HELD_CHORD_NOTES];
    CHECK(held_chord_get(proj.arr.lane, seq.ppat[ui.part], owner, 0, bp->step[0].note, moved) == 6);
    for (unsigned n = 0; n < 6; ++n)
        EXPECT(moved[n] == chord_notes[n] + 1, "HELD_CHORD_EDIT_LOST_PITCH");
    held_keys = 0; now_ms += 350; input();
    EXPECT(ui.held_step < 0 && bstep_gate(&bp->step[0]) == G_NOTE, "HELD_CHORD_RELEASE_LOST_NOTE");
    render("chord-edited");
    for (unsigned n = 0; n < 6; ++n)
        EXPECT(pixel(40, chord_y[n]) == swap16(part_col()), "EDITED_CHORD_PITCH_MISSING");
}

static void check_chord_boundaries(int owner, int wrap)
{
    prime(owner, ORIGINAL_SOUND_SYNTHONE, 0);
    bpart_t *bp = &cur_pat()->bass[owner];
    bp->len = wrap ? 16 : 32;
    seed_chord(15, 6);
    bp->step[wrap ? 0 : 16] = (bstep_t){127, G_TIE, 96};
    render(wrap ? "loop-out" : "page-out");
    for (unsigned n = 0; n < 6; ++n)
        EXPECT(pixel(236, chord_y[n]) == ordinary_note(), "CHORD_RIGHT_CONTINUATION_MISSING");
    if (!wrap) button_tap(B_OCTUP);
    CHECK(ui.spage == !wrap);
    render(wrap ? "loop-in" : "page-in");
    for (unsigned n = 0; n < 6; ++n) {
        EXPECT(pixel(30, chord_y[n]) == ordinary_note(), "CHORD_LEFT_CONTINUATION_MISSING");
        EXPECT(pixel(40, chord_y[n]) == ordinary_note(), "CHORD_ORIGIN_LOST");
    }
}

static void check_sparse_validation(void)
{
    prime(0, ORIGINAL_SOUND_SYNTHONE, 0);
    bpart_t *bp = &cur_pat()->bass[0];
    seed_chord(0, 6);
    int lane = held_chord_find(proj.arr.lane, seq.ppat[ui.part], 0, 1);
    CHECK(lane >= 0);
    static const uint8_t invalid[] = {51, 200, MOT_NONE};
    for (unsigned n = 0; n < sizeof invalid; ++n) {
        proj.arr.lane[lane].val[0] = invalid[n];
        render("chord-valid-prefix");
        /* Only C3/E3 remain. The octave centers on D3. */
        EXPECT(pixel(40, 97) == ordinary_note(), "INVALID_CHORD_CHANGED_BOUNDS");
        EXPECT(pixel(40, 61) == ordinary_note(), "VALID_CHORD_PREFIX_LOST");
    }
    for (int step = 0; step < 16; ++step) bp->step[step].flags = G_TIE;
    render("orphan-ties");
    unsigned notes = 0;
    for (int y = 20; y < 142; ++y) for (int x = 36; x < 240; ++x)
        notes += pixel(x, y) == ordinary_note();
    EXPECT(notes == 0, "ORPHAN_CHORD_INVENTED_NOTE");
}

static void reach_step(int owner, int target)
{
    for (int block = 0; block < 1400; ++block) {
        int32_t audio[512]; engine_render(audio, 256);
        if (seq.playing && eng_step[TRK_BASS0 + owner] == target) return;
    }
    CHECK(0 && "sequencer did not reach the requested step");
}

static void check_playback(int owner, int bank, int light)
{
    prime(owner, bank, light);
    seq.ppat[ui.part] = 9;
    seq.ppat[PART_303A + (owner ^ 1)] = 11;
    bpart_t *bp = &cur_pat()->bass[owner];
    memset(bp->step, 0, sizeof bp->step); bp->len = 16; bp->rate = RATE_16;
    bpart_t *peer = &seq.pat[11].bass[owner ^ 1];
    memset(peer->step, 0, sizeof peer->step); peer->len = 16; peer->rate = RATE_8;
    bp->step[0] = (bstep_t){0, G_NOTE, 96};
    bp->step[15] = (bstep_t){127, G_NOTE, 96};
    button_tap(B_PLAY);
    reach_step(owner, 4);
    CHECK(seq.ppat[ui.part] == 9 && eng_step[TRK_BASS0 + (owner ^ 1)] != 4);
    render("wide-playing-rest");
    EXPECT(pixel(91, 20) == swap16(C_WHITE), "REST_PLAYHEAD_MARKER_MISSING");
    for (int y = 33; y < 57; ++y) {
        EXPECT(pixel(86, y) == swap16(C_DIM), "WIDE_BEAT_RAIL_LOST");
        EXPECT(pixel(98, y) == swap16(C_LINE), "WIDE_STEP_RAIL_LOST");
        EXPECT(pixel(91, y) == swap16(dim(part_col(), 2)), "REAL_REST_PLAYHEAD_MISSING");
    }
    memcpy(before_fb, fb, sizeof fb);
    reach_step(owner, 5);
    render("wide-next-step");
    for (int y = 24; y <= 139; ++y)
        EXPECT(!memcmp(fb+240*y+3, before_fb+240*y+3, 26*sizeof *fb),
               "PLAYHEAD_MOVED_KEYBOARD");
    EXPECT(pixel(103, 20) == swap16(C_WHITE), "PLAYHEAD_MARKER_DID_NOT_ADVANCE");
    EXPECT(pixel(91, 20) != swap16(C_WHITE), "OLD_PLAYHEAD_MARKER_RETAINED");
    EXPECT(pixel(103, 40) == swap16(dim(part_col(), 2)), "PLAYHEAD_DID_NOT_ADVANCE");
    EXPECT(pixel(91, 40) != swap16(dim(part_col(), 2)), "OLD_PLAYHEAD_RETAINED");
    button_tap(B_PLAY);
    { int32_t audio[512]; engine_render(audio, 256); }
    CHECK(!seq.playing);
    render("wide-stopped");
    EXPECT(pixel(103, 20) != swap16(C_WHITE), "STOPPED_PLAYHEAD_MARKER_RETAINED");
    EXPECT(pixel(103, 40) != swap16(dim(part_col(), 2)), "STOPPED_PLAYHEAD_RETAINED");
}

static void check_slide_without_destination(void)
{
    prime(0, ORIGINAL_SOUND_CHICAGO, 0);
    bpart_t *bp = &cur_pat()->bass[0];
    bp->step[4] = (bstep_t){60, G_NOTE | BS_SLIDE, 96};
    for (int gate = G_REST; gate <= G_TIE; gate += G_TIE) {
        bp->step[5] = (bstep_t){0, (uint8_t)gate, 96};
        render("slide-no-destination"); memcpy(before_fb, fb, sizeof fb);
        bp->step[5].note = 127; render("slide-no-destination-control");
        EXPECT(!memcmp(before_fb + 240 * 20, fb + 240 * 20, 240 * 122 * sizeof *fb), "SLIDE_INVENTED_DESTINATION");
    }
}

static void arp_setting(int owner, unsigned field, int value)
{
    engine_arp_settings settings;
    CHECK(engine_arp_settings_read(owner, &settings));
    CHECK(engine_arp_set(owner, settings.revision, field, value) == S1_EDIT_QUEUED);
    int32_t audio[512]; engine_render(audio, 256);
}

static void check_arp_isolation(int owner, int bank, int light)
{
    prime(owner, bank, light);
    CHECK(arp_engine(owner));
    arp_setting(owner, ARP_F_MODE, ARP_SEQ);
    arp_setting(owner, ARP_F_LENGTH, 16);
    arp_setting(owner, ARP_F_SPEED, 0); /* A real slow clock can expose a stale last firing. */
    for (int step = 0; step < 16; ++step) for (unsigned field = ARP_S_OFFSET; field <= ARP_S_OCT; ++field) {
        engine_arp_settings settings;
        CHECK(engine_arp_settings_read(owner, &settings));
        int value = field == ARP_S_OFFSET ? (step == 4 ? 12 : step == 8 ? -12 : 0) : field == ARP_S_ON;
        CHECK(engine_arp_step_set(owner, settings.revision, step, field, value) == S1_EDIT_QUEUED);
        int32_t audio[512]; engine_render(audio, 256);
    }
    ui.spage = 2; /* enter ARP from ordinary steps 33–48 */
    *page_of(V_SEQ) = 3; build_pages();
    CHECK(arp_seq_page());
    arp_setting(owner, ARP_F_ON, 0);
    button_tap(B_OCTUP);
    EXPECT(ui.spage == 2, "ARP_OCTAVE_MOVED_PATTERN_WINDOW");
    render("arp"); check_backdrop();
    uint16_t inactive_note = swap16(dim(part_col(), light ? 12 : 7));
    EXPECT(pixel(40, 83) == inactive_note, "ARP_ROOT_STEP_MISSING");
    EXPECT(pixel(91, 35) == inactive_note, "ARP_HIGH_STEP_MISSING");
    EXPECT(pixel(142, 131) == inactive_note, "ARP_LOW_STEP_MISSING");
    ui.rec = 1; leds();
    EXPECT((lit_keys & (1u << WHITE_KEY[0])) != 0, "ARP_REC_PAD_LED_MISSING");
    key_event(WHITE_KEY[0], 1, 1);
    key_event(WHITE_KEY[0], 0, 1);
    { int32_t audio[512]; engine_render(audio, 256); }
    engine_arp_steps programmed;
    CHECK(engine_arp_steps_read(owner, &programmed));
    EXPECT(!(programmed.on_mask & 1u), "ARP_REC_PAD_EDITED_WRONG_OWNER");
    EXPECT(bstep_gate(&cur_pat()->bass[owner].step[32]) == G_REST, "ARP_REC_PAD_CHANGED_PATTERN");
    key_event(WHITE_KEY[0], 1, 1);
    key_event(WHITE_KEY[0], 0, 1);
    { int32_t audio[512]; engine_render(audio, 256); }
    ui.rec = 0; ui.freeplay[owner] = 1; leds();
    EXPECT((lit_keys & (1u << WHITE_KEY[0])) != 0, "ARP_FREE_PLAY_PAD_LED_MISSING");
    ui.freeplay[owner] = 0;
    memcpy(before_fb, fb, sizeof fb);
    seed_chord(0, 6);
    render("arp-pattern-chord-control");
    EXPECT(!memcmp(before_fb + 240 * 20, fb + 240 * 20, 240 * 122 * sizeof *fb), "ARP_READ_PATTERN_CHORD");
    cur_pat()->bass[owner].step[0].flags = G_REST;
    CHECK(held_chord_set(proj.arr.lane, seq.ppat[ui.part], owner, 0, 0, 0));
    arp_setting(owner, ARP_F_ON, 1);
    button_tap(B_PLAY);
    engine_bass_on(owner, 48, 0, 0);
    unsigned first = 99, current = 99, age = 0, moves = 0;
    for (int block = 0; block < 4000 && moves < 2; ++block) {
        int32_t audio[512]; engine_render(audio, 256);
        if (!engine_arp_view(owner, &current, &age) || age >= 250 || current == first) continue;
        CHECK(current < 16);
        render(moves ? "arp-moving" : "arp-started");
        EXPECT(pixel(column_x[current] + 4, 20) == swap16(C_WHITE), "ARP_PLAYHEAD_MARKER_MISSING");
        EXPECT(pixel(column_x[current] + 4, 25) == swap16(dim(part_col(), 2)), "ARP_REAL_PLAYHEAD_MISSING");
        if (moves) EXPECT(pixel(column_x[first] + 4, 25) != swap16(dim(part_col(), 2)), "ARP_OLD_PLAYHEAD_RETAINED");
        first = current; ++moves;
    }
    CHECK(moves == 2);
    for (int n = 0; n < 60; ++n) { int32_t audio[512]; engine_render(audio, 256); }
    CHECK(engine_arp_view(owner, &current, &age) && current == first && age >= 250);
    render("arp-stale");
    EXPECT(pixel(column_x[current] + 4, 20) != swap16(C_WHITE), "ARP_STALE_MARKER_RETAINED");
    EXPECT(pixel(column_x[current] + 4, 25) != swap16(dim(part_col(), 2)), "ARP_STALE_PLAYHEAD_RETAINED");
    arp_setting(owner, ARP_F_ON, 0); render("arp-off");
    for (int step = 0; step < 16; ++step)
        EXPECT(pixel(column_x[step] + 4, 25) != swap16(dim(part_col(), 2)), "ARP_OFF_PLAYHEAD_RETAINED");
    engine_bass_off(owner);
    button_tap(B_PLAY);
    { int32_t audio[512]; engine_render(audio, 256); }
    CHECK(!seq.playing);
    button_tap(B_SEQ);
    EXPECT(!arp_seq_page() && ui.spage == 2, "ARP_RETURN_LOST_PATTERN_WINDOW");
}

static void check_generator_undo(void)
{
    prime(0, ORIGINAL_SOUND_SYNTHONE, 0);
    seed_chord(0, 4);
    bpart_t *bp = &cur_pat()->bass[0];
    bpart_t before = *bp;
    uint8_t expected[HELD_CHORD_NOTES], restored[HELD_CHORD_NOTES];
    int count = held_chord_get(proj.arr.lane, seq.ppat[ui.part], 0, 0, bp->step[0].note, expected);
    CHECK(count == 4);
    undo_start();
    button_tap(B_ARP);
    button_tap(B_OCTUP);
    CHECK(held_chord_find(proj.arr.lane, seq.ppat[ui.part], 0, 0) < 0);
    held_btn = 1u << B_HOME; ++now_ms; input();
    held_btn |= 1u << B_REC; ++now_ms; input();
    held_btn &= ~(1u << B_REC); ++now_ms; input();
    held_btn = 0; ++now_ms; input();
    EXPECT(!memcmp(bp, &before, sizeof before), "GEN_UNDO_LOST_PATTERN");
    EXPECT(held_chord_get(proj.arr.lane, seq.ppat[ui.part], 0, 0, bp->step[0].note, restored) == count &&
           !memcmp(expected, restored, count), "GEN_UNDO_LOST_CHORD");
}

static void check_dense_chords(void)
{
    prime(0, ORIGINAL_SOUND_SYNTHONE, 0);
    for (int step = 0; step < 16; ++step) {
        seed_chord(step, 6);
        cur_pat()->bass[0].step[step].flags = step & 1 ? G_TIE : G_NOTE | BS_ACCENT;
    }
    render("dense-chords");
    for (int step = 0; step < 16; ++step) for (unsigned n = 0; n < 6; ++n)
        EXPECT(pixel(column_x[step] + 4, chord_y[n]) == swap16(step & 1 ? dim(part_col(), 9) : part_col()), "DENSE_CHORD_PITCH_MISSING");
}

static void check_keyboard_window(void)
{
    prime(0, ORIGINAL_SOUND_SYNTHONE, 0);
    bpart_t *bp = &cur_pat()->bass[0];
    bp->step[0] = (bstep_t){48,G_NOTE,96};
    render("single-note-octave");
    EXPECT(pixel(40, 79) == ordinary_note(), "SINGLE_NOTE_OCTAVE_CENTER");

    bp->step[8] = (bstep_t){60,G_NOTE,96};
    render("one-octave");
    EXPECT(pixel(40, 133) == ordinary_note(), "OCTAVE_BOTTOM_NOTE");
    EXPECT(pixel(142, 26) == ordinary_note(), "OCTAVE_TOP_NOTE");
    EXPECT(pixel(27, 133) == swap16(ROLL_KEY_WHITE), "OCTAVE_BOTTOM_TICK");
    EXPECT(pixel(27, 26) == swap16(ROLL_KEY_WHITE), "OCTAVE_TOP_TICK");
    EXPECT(pixel(7, 135) == swap16(ROLL_KEY_WHITE), "BOTTOM_KEY_TOO_SHORT");

    bp->step[8].note = 84;
    render("three-octaves");
    EXPECT(pixel(40, 138) == ordinary_note(), "WIDE_RANGE_BOTTOM_NOTE");
    EXPECT(pixel(142, 26) == ordinary_note(), "WIDE_RANGE_TOP_NOTE");

    bp->step[8].note = 104;
    render("last-uncompressed-keyboard");
    EXPECT(pixel(40, 139) == ordinary_note(), "WIDE_BOTTOM_NOTE_OFF_KEYBOARD");
    EXPECT(pixel(27, 139) == swap16(ROLL_KEY_WHITE), "WIDE_BOTTOM_TICK_OFF_KEYBOARD");
    EXPECT(pixel(27, 140) != swap16(ROLL_KEY_WHITE), "WIDE_TICK_OVERDREW_KEYBOARD");

    bp->step[0].note = 0;
    bp->step[8].flags = G_REST;
    render("lowest-midi-octave");
    EXPECT(pixel(40, 133) == ordinary_note(), "LOWEST_MIDI_NOTE");
    bp->step[0].note = 127;
    render("highest-midi-octave");
    EXPECT(pixel(40, 26) == ordinary_note(), "HIGHEST_MIDI_NOTE");
}

static void check_adaptive_chord(int owner, int light)
{
    prime(owner, ORIGINAL_SOUND_SYNTHONE, light);
    bpart_t *bp = &cur_pat()->bass[owner];
    const uint8_t adjacent[] = {48,49,50,51,52,53};
    bp->len = 32;
    bp->step[0] = (bstep_t){48,G_NOTE,96};
    bp->step[8] = (bstep_t){96,G_NOTE,96};
    CHECK(held_chord_set(proj.arr.lane, seq.ppat[ui.part], owner, 0, adjacent, 6));
    render("wide-adjacent-chord");
    int runs = 0, in_note = 0;
    for (int y = 22; y < 140; ++y) {
        int hit = pixel(40,y) == ordinary_note();
        runs += hit && !in_note;
        in_note = hit;
    }
    EXPECT(runs == 6, "ADJACENT_CHORD_TONES_MERGED");
    for (int y = 24; y < 140; ++y) {
        if (pixel(40,y) == ordinary_note() || pixel(142,y) == ordinary_note())
            EXPECT(pixel(27,y) == swap16(ROLL_KEY_WHITE), "CHORD_KEY_MARK_MISSING");
        else
            EXPECT(pixel(27,y) == swap16(ROLL_KEY_BLACK), "UNUSED_KEY_MARK_PAINTED");
    }
    memcpy(before_fb, fb, sizeof fb);
    bp->step[16] = (bstep_t){2,G_NOTE,96};
    render("off-page-extreme");
    EXPECT(!memcmp(before_fb+240*20,fb+240*20,240*116*sizeof *fb), "OFF_PAGE_PITCH_CHANGED_ROLL");

    const uint8_t extremes[] = {0,1,2,3,4,5};
    bp->step[0].note = 0;
    bp->step[8].note = 127;
    CHECK(held_chord_set(proj.arr.lane, seq.ppat[ui.part], owner, 0, extremes, 6));
    render("full-range-chord");
    runs = in_note = 0;
    for (int y = 22; y < 140; ++y) {
        int hit = pixel(40,y) == ordinary_note();
        runs += hit && !in_note;
        in_note = hit;
    }
    EXPECT(runs == 6, "FULL_RANGE_CHORD_TONES_MERGED");
}

static void check_keyboard_palettes(void)
{
    prime(0, ORIGINAL_SOUND_SYNTHONE, 0);
    bpart_t *bp = &cur_pat()->bass[0];
    const uint8_t tones[] = {48,49,50,51,52,53};
    bp->step[0] = (bstep_t){48,G_NOTE,96};
    CHECK(held_chord_set(proj.arr.lane, seq.ppat[ui.part], 0, 0, tones, 6));
    for (unsigned i = 0; i < NPALETTES; ++i) {
        palette_set(i);
        bp->transpose = 24;
        render(PALETTES[i].name);
        /* The range is 45..57. C3's key is white at its note-bar center. */
        int center = 106;
        EXPECT(pixel(20, center) == swap16(ROLL_KEY_WHITE), "KEYBOARD_NATURAL_SHAPE");
        EXPECT(pixel(40, center) == ordinary_note(), "KEYBOARD_NATURAL_NOTE");
        bp->transpose = 25;
        render("transposed-chord");
        EXPECT(pixel(20, center) == swap16(ROLL_KEY_BLACK), "KEYBOARD_TRANSPOSED_SHARP_SHAPE");
        EXPECT(pixel(40, center) == ordinary_note(), "KEYBOARD_TRANSPOSE_MOVED_BAR");
    }
}

static void check_full_scale_dense(void)
{
    prime(1, ORIGINAL_SOUND_SYNTHONE, 1);
    bpart_t *bp = &cur_pat()->bass[1];
    for (int step = 0; step < 16; ++step) {
        uint8_t tones[6];
        for (int i = 0; i < 6; ++i)
            tones[i] = step * 8 + i + 2;
        bp->step[step] = (bstep_t){tones[0],G_NOTE,96};
        CHECK(held_chord_set(proj.arr.lane, seq.ppat[ui.part], 1, step, tones, 6));
    }
    render("chromatic-density");
    int root_y[16] = {0};
    for (int step = 0; step < 16; ++step) {
        int rows = 0;
        for (int y = 22; y < 142; ++y) {
            uint16_t c = pixel(column_x[step]+4, y);
            if (c == ordinary_note() || c == swap16(C_WHITE)) {
                root_y[step] = y;
                ++rows;
            }
        }
        EXPECT(rows == 6, "DENSE_KEY_ROWS_COLLIDED");
    }
    bp->step[0].flags |= BS_ACCENT;
    int chance=motion_alloc(proj.arr.lane,seq.ppat[ui.part],ui.part,T_PROB,ui.part<<4,0);
    CHECK(chance>=0);
    proj.arr.lane[chance].val[0]=50;
    held_keys = 1u << WHITE_KEY[0]; ++now_ms; input();
    CHECK(ui.held_step == 0);
    render("dense-held-accent");
    EXPECT(lock_marks(-1, -1, 0) == 0, "CHORD_WRONGLY_MARKED_AS_LOCK");
    unsigned focus = 0, secondary = 0, accents = 0;
    for (int y = 22; y < 142; ++y) {
        uint16_t c = pixel(40, y);
        focus += c == swap16(C_WHITE);
        secondary += c == ordinary_note();
        accents += (c == swap16(C_WHITE) || c == ordinary_note()) &&
                   pixel(37, y) == swap16(part_col());
    }
    EXPECT(focus == 3 && secondary == 3, "DENSE_HELD_CHORD_MERGED");
    EXPECT(accents == 6, "DENSE_HELD_ACCENT_MISSING");
    memcpy(before_fb, fb, sizeof fb);

    /* Maximize recorded bars, lock notches and slide connectors in one frame. */
    int lock = motion_alloc(proj.arr.lane, seq.ppat[ui.part], ui.part, T_MIX, ui.part, MX_LEVEL);
    CHECK(lock >= 0);
    for (int step = 0; step < 16; ++step)
        proj.arr.lane[lock].val[step] = (uint8_t)(64 + step);
    CHECK(lock_of(PR(R_ENG, T_MIX, PART_303B, MX_LEVEL), 0) == 64);
    CHECK(lock_marks(-1, -1, 0) == UINT16_MAX);
    render("dense-held-lock");
    EXPECT(memcmp(before_fb, fb, sizeof fb) != 0, "REAL_LOCK_NOT_VISIBLE");
    memcpy(before_fb, fb, sizeof fb);
    for (int step = 0; step < 16; ++step)
        bp->step[step].flags |= BS_SLIDE;
    render("dense-held-lock-slide");
    for (int step = 0; step < 16; ++step) {
        unsigned notes = 0;
        for (int y = 22; y < 142; ++y) {
            uint16_t ink = pixel(column_x[step] + 4, y);
            if (ink != ordinary_note() && ink != swap16(C_WHITE)) continue;
            ++notes;
        }
        EXPECT(pixel(column_x[step] + SEQ_CELL_W / 2, MAIN_Y + ROLL_BOT + 4) == swap16(C_AMB),
               "DENSE_LOCK_NOTCH_MISSING");
        EXPECT(notes == 6, "DENSE_LOCK_SLIDE_LOST_NEIGHBOR_BAR");
        if (step < 15) {
            unsigned connector = 0;
            for (int y = root_y[step + 1] + 1; y < root_y[step]; ++y)
                for (int x = column_x[step] + SEQ_CELL_W - 1; x <= column_x[step + 1]; ++x)
                    connector += pixel(x,y) != before_fb[240 * y + x];
            EXPECT(connector > 0, "DENSE_SLIDE_CONNECTOR_MISSING");
        }
    }
    int slide_end = column_x[15] + SEQ_CELL_W + 2;
    EXPECT(pixel(slide_end, root_y[15] + 2) == swap16(C_WHITE), "DENSE_RIGHT_EDGE_SLIDE_MISSING");
    EXPECT(pixel(239, root_y[15] + 2) == before_fb[240 * (root_y[15] + 2) + 239],
           "DENSE_RIGHT_EDGE_RAIL_OVERDRAWN");
}

int main(int argc, char **argv)
{
    report_frames = argc > 1;
    if (report_frames) force_frames = strcmp(argv[1], "warm") != 0;
    for (int owner = 0; owner < 2; ++owner) {
        for (int bank = 0; bank < 4; ++bank) for (int light = 0; light < 2; ++light) {
            check_basic(owner, bank, light);
            check_playback(owner, bank, light);
            if (bank >= 2) check_chord(owner, bank, light);
        }
        check_adaptive_chord(owner, 0); check_adaptive_chord(owner, 1);
        check_chord_boundaries(owner, 0); check_chord_boundaries(owner, 1);
        for (int light = 0; light < 2; ++light) {
            check_arp_isolation(owner, ORIGINAL_SOUND_SYNTHONE, light);
            check_arp_isolation(owner, ORIGINAL_SOUND_JUNO, light);
        }
    }
    check_sparse_validation(); check_slide_without_destination(); check_dense_chords(); check_generator_undo();
    check_keyboard_window(); check_keyboard_palettes(); check_full_scale_dense();
    printf("%s ui-seq-piano-roll %u checks, %u failures\n", failures ? "FAIL" : "PASS", expectations, failures);
    return failures != 0;
}
