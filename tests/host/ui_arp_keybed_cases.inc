/* SPDX-License-Identifier: GPL-3.0-only */
/* A physical pad owns a step; the independent 37-key keybed assigns its pitch.
 * Includes alias collisions that a merged 27-key bitmap cannot distinguish. */
static unsigned checks;
#define T(c) do { ++checks; if (!(c)) { fprintf(stderr, "FAIL %d %s\n", __LINE__, #c); exit(1); } } while (0)
static void audio_block(void) { int32_t out[512]; engine_render(out, 256); }
static void physical(unsigned p, unsigned velocity)
{
    smk__key_event(p, velocity);
    held_keys = fm1_in.notes;
    for (unsigned k = 0; k < NKEYS; ++k) key_velocity[k] = fm1_in.key_vel[k + 5];
}
static void pad(unsigned step, int down)
{
    const uint32_t bit = 1u << WHITE_KEY[step];
    if (down) fm1_in.pnotes |= bit; else fm1_in.pnotes &= ~bit;
    held_keys = fm1_in.notes = fm1_in.knotes | fm1_in.pnotes;
}
static void scan(void) { ++now_ms; ui_input_only(); audio_block(); }
static engine_arp_steps steps(unsigned v)
{
    engine_arp_steps s; T(engine_arp_steps_read(v, &s)); return s;
}
static void prep(unsigned voice, int bank)
{
    for (unsigned p = 0; p < 37; ++p) physical(p, 0);
    for (unsigned s = 0; s < 16; ++s) pad(s, 0);
    ui.rec = ui.freeplay[0] = ui.freeplay[1] = 0;
    ui.overlay = O_NONE; held_btn = ui.btn = 0;
    test_clip_mode = test_padcal = test_smcui = 0;
    seq_stop(&seq); scan();
    engine_request_notes_off(); audio_block();
    T(!engine_bass_select_preset(voice, bank, 0, &proj.sound));
    for (unsigned n = 0; n < 4096 && engine_bass_preset_pending(voice); ++n) audio_block();
    T(engine_bass_bank(voice) == bank);
    ui.part = PART_303A + voice; set_view(V_SEQ); ui.oct = 0;
    *page_of(V_SEQ) = 3; build_pages(); scan(); scan();
    T(arp_seq_page()); T(arp_held < 0);
}
static void set_step(unsigned voice, unsigned step, int offset, int on, int oct)
{
    engine_arp_steps before = steps(voice);
    T(engine_arp_step_set(voice, before.revision, step, ARP_S_OFFSET, offset) == S1_EDIT_QUEUED);
    T(engine_arp_step_set(voice, before.revision, step, ARP_S_ON, on) == S1_EDIT_QUEUED);
    T(engine_arp_step_set(voice, before.revision, step, ARP_S_OCT, oct) == S1_EDIT_QUEUED);
    audio_block();
}
static void check_pitch(unsigned voice, unsigned step, int offset)
{
    engine_arp_steps s = steps(voice);
    T(s.offset[step] + 12 * !!(s.oct_mask & (1u << step)) == offset);
    T(s.on_mask & (1u << step));
    T(!!(s.oct_mask & (1u << step)) == (engine_bass_bank(voice) == ORIGINAL_SOUND_SYNTHONE && offset > 12));
    T(!live_keys[0].n && !live_keys[1].n);
    T(!engine_bass_keys_held());
}
static void assign_pitch(unsigned voice, int bank)
{
    const unsigned step = 5;
    prep(voice, bank); set_step(voice, step, -5, 0, 1);
    sound_t other_before = proj.sound;
    pattern_t pattern_before = *cur_pat();
    pad(step, 1); scan(); T(arp_held == (int)step);
    physical(13, 100); scan();
    check_pitch(voice, step, 1); /* physical C# key: MIDI49, displayed C3 root48 */
    physical(13, 0); pad(step, 0); scan();
    check_pitch(voice, step, 1); T(arp_held < 0);
    T(!memcmp(&pattern_before, cur_pat(), sizeof pattern_before));
    T(!memcmp(other_before.v[T_303][ARP_BLOCK_VOICE0 + (voice ^ 1u)],
              proj.sound.v[T_303][ARP_BLOCK_VOICE0 + (voice ^ 1u)], ARP_BLOCK_BYTES));
}
static int expected_offset(int bank, unsigned physical_key)
{
    int n = 36 + (int)physical_key + 12 * ui.oct - UI_ARP_ROOT;
    const int low = bank == ORIGINAL_SOUND_SYNTHONE ? -12 : -24;
    return n < low ? low : n > 24 ? 24 : n;
}
static void every_key(unsigned voice, int bank)
{
    prep(voice, bank);
    pattern_t pattern_before = *cur_pat();
    for (int octave = -2; octave <= 3; ++octave) {
        ui.oct = (int8_t)octave; scan();
        for (unsigned p = 0; p < 37; ++p) {
            const unsigned step = p % 16;
            set_step(voice, step, -7, 0, 1);
            pad(step, 1); scan();
            physical(p, 91); scan();
            check_pitch(voice, step, expected_offset(bank, p));
            /* Either release order must retain the edit, including alias collisions. */
            if (p & 1u) { pad(step, 0); scan(); physical(p, 0); }
            else { physical(p, 0); scan(); pad(step, 0); }
            scan(); check_pitch(voice, step, expected_offset(bank, p));
            T(arp_held < 0);
        }
    }
    T(!memcmp(&pattern_before, cur_pat(), sizeof pattern_before));
}
static void alias_and_fast_edges(unsigned voice, int bank)
{
    prep(voice, bank);
    for (unsigned s = 0; s < 16; ++s) {
        const unsigned p = WHITE_KEY[s] + 5;
        set_step(voice, s, -7, 0, 1);
        pad(s, 1); scan();
        const uint32_t merged = held_keys;
        physical(p, 100); T(held_keys == merged); scan();
        check_pitch(voice, s, expected_offset(bank, p));
        pad(s, 0); T(held_keys == merged); scan(); T(arp_held < 0);
        physical(p, 0); scan(); check_pitch(voice, s, expected_offset(bank, p));
    }
    /* All edges inside one UI scan: pad selection precedes the pitch FIFO. */
    set_step(voice, 6, -7, 0, 1);
    pad(6, 1); physical(36, 100); physical(36, 0); scan();
    check_pitch(voice, 6, expected_offset(bank, 36));
    pad(6, 0); scan(); check_pitch(voice, 6, expected_offset(bank, 36));
    /* Multiple strikes on one held step: last pitch wins before the audio callback. */
    pad(7, 1); scan();
    physical(0, 100); physical(0, 0); physical(15, 100); physical(15, 0); scan();
    check_pitch(voice, 7, 3); pad(7, 0); scan();
}
static void pending_edit_and_navigation(unsigned voice, int bank)
{
    prep(voice, bank); set_step(voice, 4, -7, 0, 0);
    uint8_t saved[ARP_BLOCK_BYTES];
    memcpy(saved, proj.sound.v[T_303][ARP_BLOCK_VOICE0 + voice], sizeof saved);
    engine_arp_steps before = steps(voice);
    uint8_t peer_before[ARP_BLOCK_BYTES];
    memcpy(peer_before, proj.sound.v[T_303][ARP_BLOCK_VOICE0 + (voice ^ 1u)], sizeof peer_before);
    pad(4, 1); scan(); physical(25, 100); ++now_ms; ui_input_only();
    engine_arp_steps queued = steps(voice);
    T(queued.revision == before.revision);
    T(queued.offset[4] + 12 * !!(queued.oct_mask & (1u << 4)) == 13);
    T((queued.on_mask & (1u << 4)) &&
      !!(queued.oct_mask & (1u << 4)) == (bank == ORIGINAL_SOUND_SYNTHONE));
    T(!memcmp(saved, proj.sound.v[T_303][ARP_BLOCK_VOICE0 + voice], sizeof saved));
    /* An accepted edit retains its part even if navigation precedes the callback. */
    set_view(V_PART); ui.part = PART_303A + (voice ^ 1u); build_pages();
    scan(); check_pitch(voice, 4, 13);
    T(!memcmp(peer_before, proj.sound.v[T_303][ARP_BLOCK_VOICE0 + (voice ^ 1u)], sizeof peer_before));
    T(steps(voice).revision == before.revision + 1);
    physical(25, 0); pad(4, 0); scan(); T(!engine_bass_keys_held());

    /* A queued physical strike loses admission when the page changes first. */
    prep(voice, bank); set_step(voice, 4, -7, 0, 1);
    before = steps(voice); pad(4, 1); scan(); physical(13, 100);
    set_view(V_PART); scan();
    queued = steps(voice);
    T(queued.offset[4] == before.offset[4] && queued.on_mask == before.on_mask && queued.oct_mask == before.oct_mask);
    T(!engine_bass_keys_held());
    physical(13, 0); pad(4, 0); scan();
    T(!engine_bass_keys_held()); T(arp_held < 0);

    /* Invalid or stale compound edits must not partially change step fields. */
    before = steps(voice);
    T(engine_arp_step_set(voice, before.revision, 4, ARP_S_PITCH, 25) == S1_EDIT_REJECTED);
    T(engine_arp_step_set(voice, before.revision - 1, 4, ARP_S_PITCH, 2) == S1_EDIT_REJECTED);
    audio_block(); queued = steps(voice);
    T(queued.offset[4] == before.offset[4] && queued.on_mask == before.on_mask && queued.oct_mask == before.oct_mask);
}
static void modes_and_previous_notes(unsigned voice, int bank)
{
    for (int mode = 0; mode < 3; ++mode) {
        prep(voice, bank);
        ui.freeplay[voice] = mode == 1; ui.rec = mode == 2; scan();
        pattern_t pattern_before = *cur_pat();
        set_step(voice, 3, -7, 0, 1);
        pad(3, 1); scan(); T(arp_held == 3);
        physical(13, 100); scan(); check_pitch(voice, 3, 1);
        physical(13, 0); pad(3, 0); scan();
        T(!memcmp(&pattern_before, cur_pat(), sizeof pattern_before));
        /* With no pad held, FREE PLAY / REC still own physical notes normally. */
        if (mode) {
            physical(13, 100); scan(); T(engine_bass_keys_held() & (1u << voice));
            physical(13, 0); scan(); T(!(engine_bass_keys_held() & (1u << voice)));
        }
    }
    for (unsigned p = 0; p < 37; p += 18) {
        prep(voice, bank); set_view(V_PART); scan(); physical(p, 100); scan();
        T(engine_bass_keys_held() & (1u << voice));
        set_view(V_SEQ); *page_of(V_SEQ) = 3; build_pages(); scan();
        T(engine_bass_keys_held() & (1u << voice));
        physical(p, 0); scan(); T(!(engine_bass_keys_held() & (1u << voice)));
    }
}
static void cancelled_context(unsigned voice, int bank)
{
    prep(voice, bank); set_step(voice, 8, -7, 0, 1);
    pad(8, 1); scan(); T(arp_held == 8);
    ui.overlay = O_ASK; scan();
    pad(8, 0); scan(); ui.overlay = O_NONE; scan();
    T(arp_held < 0);
    physical(13, 100); scan(); physical(13, 0); scan();
    engine_arp_steps before = steps(voice);
    T(before.offset[8] == -7 && !(before.on_mask & (1u << 8)) && (before.oct_mask & (1u << 8)));

    const unsigned peer = voice ^ 1u;
    T(!engine_bass_select_preset(peer, bank, 0, &proj.sound));
    for (unsigned n = 0; n < 4096 && engine_bass_preset_pending(peer); ++n) audio_block();
    set_step(peer, 8, -6, 0, 1);
    ui.page[V_SEQ][PART_303A + peer] = 3;
    pad(8, 1); scan(); T(arp_held == 8);
    /* Controller-origin part selection can change ui.part without set_view(). */
    ui.part = PART_303A + peer; build_pages(); scan(); T(arp_seq_page());
    T(arp_held < 0);
    physical(13, 100); scan(); physical(13, 0); pad(8, 0); scan();
    engine_arp_steps after = steps(peer);
    T(after.offset[8] == -6 && !(after.on_mask & (1u << 8)) && (after.oct_mask & (1u << 8)));
    after = steps(voice);
    T(before.offset[8] == after.offset[8] && before.on_mask == after.on_mask && before.oct_mask == after.oct_mask);
    T(!engine_bass_keys_held());
}
static void cancelled_replacement(unsigned voice, int bank)
{
    for (int reset = 0; reset < 2; ++reset) {
        prep(voice, bank); set_step(voice, 8, -7, 0, 1);
        pad(8, 1); scan(); T(arp_held == 8);
        uint32_t old_generation, old_context, generation, context;
        int arp;
        engine_live_key_state(voice, &old_generation, &arp, &old_context);
        /* A remote preset replacement or Panic keeps this page and part, but
         * neither may inherit a held step or its unadmitted physical strike. */
        physical(13, 100);
        if (reset) engine_request_notes_off();
        else T(!engine_bass_select_preset(voice, bank, 0, &proj.sound));
        audio_block();
        for (unsigned n = 0; n < 4096 && engine_bass_preset_pending(voice); ++n) audio_block();
        engine_live_key_state(voice, &generation, &arp, &context);
        T(generation != old_generation);
        T(context != old_context);
        engine_arp_steps before = steps(voice);
        scan(); T(arp_seq_page()); T(arp_held < 0);
        physical(13, 0); scan();
        physical(14, 100); scan();
        physical(14, 0); pad(8, 0); scan();
        engine_arp_steps after = steps(voice);
        T(before.revision == after.revision);
        T(!memcmp(before.offset, after.offset, sizeof before.offset));
        T(before.on_mask == after.on_mask && before.oct_mask == after.oct_mask);
        T(!engine_bass_keys_held());
    }
}
static void pad_controls_and_overflow(unsigned voice, int bank)
{
    prep(voice, bank); set_step(voice, 2, 0, 1, 0);
    pad(2, 1); scan(); pad(2, 0); scan(); T(!(steps(voice).on_mask & (1u << 2)));
    pad(2, 1); scan(); pad(2, 0); scan(); T(steps(voice).on_mask & (1u << 2));
    pad(2, 1); scan(); enc_acc[EN_K1] = 1; scan();
    T(steps(voice).offset[2] == 1);
    enc_acc[EN_K1 + 1] = 1; scan(); T(!(steps(voice).on_mask & (1u << 2)));
    enc_acc[EN_K1 + 2] = 1; scan(); T(steps(voice).oct_mask & (1u << 2));
    pad(2, 0); scan(); T(!(steps(voice).on_mask & (1u << 2)));

    /* A lost/ambiguous physical burst does not invent a pitch or a tap toggle. */
    set_step(voice, 2, 1, 1, 1); pad(2, 1); scan();
    for (unsigned p = 0; p < 37; ++p) physical(p, 100);
    scan(); T(steps(voice).offset[2] == 1 && (steps(voice).oct_mask & (1u << 2)));
    for (unsigned p = 0; p < 37; ++p) physical(p, 0);
    scan(); pad(2, 0); scan();
    T(steps(voice).on_mask & (1u << 2)); T(!engine_bass_keys_held());
}
int main(void)
{
    boot(); tick(300);
    for (int bank = ORIGINAL_SOUND_SYNTHONE; bank <= ORIGINAL_SOUND_JUNO; ++bank)
        for (unsigned voice = 0; voice < 2; ++voice) {
            assign_pitch(voice, bank);
            cancelled_replacement(voice, bank);
            every_key(voice, bank);
            alias_and_fast_edges(voice, bank);
            pending_edit_and_navigation(voice, bank);
            modes_and_previous_notes(voice, bank);
            pad_controls_and_overflow(voice, bank);
            cancelled_context(voice, bank);
        }
    T(!irq_depth);
    printf("PASS ui-arp-keybed %u checks\n", checks);
    return 0;
}
