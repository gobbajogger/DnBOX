/* SPDX-License-Identifier: GPL-3.0-only */
/* Real SMK input roles, production UI, project storage and both audio owners. */
#if X0X_S1C && !defined(BLEC_TWO_PEER)
#define BLEC_TWO_PEER 1
#endif
#define SMC_UI_MAIN existing_smc_fixture_main
#include "smc_ui_test.c"

static void select_bank(unsigned part, unsigned bank)
{
    CHECK(engine_bass_select_preset(part, bank, 0, &proj.sound) == 0);
    for (unsigned n = 0; n < 1000 && engine_bass_preset_pending(part); n++)
        audio_block();
    CHECK(!engine_bass_preset_pending(part));
    CHECK(engine_bass_bank(part) == (int)bank);
}

static void capture(unsigned part, int page, int knob, const char *stage)
{
    char file[72];
    snprintf(file, sizeof file, "bass-%c-page-%d-k%d-%s", 'A' + part,
             page + 1, knob < 0 ? 0 : UI_FIRST_KNOB + knob, stage);
    draw_header();
    draw_main();
    draw_knobs();
    shot(file);
}

static void check_readout(pref_t ref, const s1_patch_descriptor *d, float physical)
{
    char n[24], u[12], expected[24] = {0}, unit[12] = {0};
    unit_value(d->unit, s1_patch_display(d, physical), expected, unit);
    pref_value(ref, n, u);
    CHECK(!strcmp(n, expected) && !strcmp(u, unit));
#if X0X_S1C
    CHECK(s1_ref_id(ref) == d->factory_id && *pref_name(ref));
#else
    CHECK(!strcmp(pref_name(ref), d->label));
#endif
}

static int turn_crush(pref_t r, int encoder, int delta)
{
    unsigned owner = r.b;
    CHECK(r.kind == R_ENG && r.a == T_303 && r.c == ORIGINAL_SYNTHONE_CRUSH);
    CHECK(!strcmp(pref_name(r), "CRUSH RATE") && !pref_read_only(r));
    const pref_t other = PR(R_ENG,T_303,1-owner,ORIGINAL_SYNTHONE_CRUSH);
    int before = pref_get(r), peer = pref_get(other);
    s1_patch_snapshot patch_before, patch_after;
    CHECK(engine_s1_patch_snapshot(owner, &patch_before));
    for (int n = 0; n < abs(delta); ++n) {
        now_ms += 128;
        enc_acc[encoder] = delta > 0 ? 1 : -1;
        ui_input_only();
        audio_block();
    }
    int position = before + delta;
    CHECK(pref_get(r) == position && pref_get(other) == peer);
    CHECK(proj.sound.v[T_303][owner][ORIGINAL_SYNTHONE_CRUSH] == position);
    CHECK(engine_s1_patch_snapshot(owner, &patch_after));
    CHECK(!memcmp(patch_before.physical, patch_after.physical, sizeof patch_before.physical));
    float hz;
    CHECK(engine_param_si(T_303, owner, ORIGINAL_SYNTHONE_CRUSH, position, &hz) == X0X_U_HZ);
    char num[16], unit[8], expected[16];
    snprintf(expected, sizeof expected, "%d", (int)(hz + .5f));
    pref_value(r, num, unit);
    CHECK(!strcmp(num, expected) && !strcmp(unit, "Hz"));
    return position;
}

static void check_patch_knob(unsigned owner, int p, int k, pref_t ref,
                             const s1_patch_descriptor *d)
{
    s1_patch_value before, peer, after, peer_after;
    CHECK(engine_s1_patch_read(owner, d->factory_id, &before));
    CHECK(engine_s1_patch_read(1-owner, d->factory_id, &peer));
    check_readout(ref, d, before.physical);
    sound_t saved = proj.sound;
    ui.touched = -1;
    now_ms += 1000;
    capture(owner, p, k, "before");
    /* Use multiple slow physical detents so the displayed scale moves
     * visibly even where one q127 increment rounds to the same label. */
    int delta = before.position < 64 ? 12 : -12;
    for (int i = 0; i < 12; ++i) {
        now_ms += 100;
        enc_acc[EN_K1 + k] = delta < 0 ? -1 : 1;
        ui_input_only();
        CHECK(engine_s1_patch_pending());
        if (!i) {
            CHECK(engine_s1_patch_read(owner, d->factory_id, &after));
            CHECK(after.physical == before.physical);
            CHECK(project_save() == -8);
        }
        audio_block();
    }
    CHECK(engine_s1_patch_read(owner, d->factory_id, &after));
    CHECK(after.revision == before.revision && after.position == before.position + delta);
    CHECK(after.physical == s1_patch_physical(d, after.position));
    CHECK(engine_s1_patch_read(1-owner, d->factory_id, &peer_after));
    CHECK(peer_after.physical == peer.physical && peer_after.revision == peer.revision);
    CHECK(!memcmp(saved.v[T_303][1-owner], proj.sound.v[T_303][1-owner], ORIGINAL_SOUND_BYTES));
    CHECK(!memcmp(&saved.bass[1-owner], &proj.sound.bass[1-owner], sizeof saved.bass[0]));
    check_readout(ref, d, after.physical);
    capture(owner, p, k, "touched");
    now_ms += 1200;
    capture(owner, p, k, "applied");
}

#if X0X_S1C
static pref_t patch_refs[NBASS][S1_PATCH_COUNT];

static void choose_family(unsigned owner, const char *name)
{
    ui.part = (uint8_t)(PART_303A + owner);
    set_view(V_PART);
    ui_input_only();
    button_tap(B_SEL);
    CHECK(ui.overlay == O_LIST && ui.list_n == 16);
    int target = -1;
    for (int row = 0; row < ui.list_n; ++row) {
        CHECK(list_rows[row].kind == R_SECTION);
        if (!strcmp(pref_name(list_rows[row]), name)) target = row;
    }
    CHECK(target >= 0);
    for (int count = 0; count < ui.list_n && ui.list_sel != target; ++count) {
        now_ms += 100;
        enc_acc[EN_SELECT] = target > ui.list_sel ? 1 : -1;
        ui_input_only();
    }
    CHECK(ui.list_sel == target);
    button_tap(B_SEL);
    CHECK(ui.overlay == O_NONE && cur_page() == 0);
}

#if X0X_ARP_ENGINE
#if SMC_PEERS > 1
static void check_peek_peer(const pref_t faders[8], const pref_t knobs[8])
{
    smc_slot = 1;
    for (int i = 0; i < 8; ++i) {
        CHECK(smc_same(faders[i], smc_target(i)));
        CHECK(smc_same(knobs[i], smc_knob_target(i)));
    }
    smc_slot = 0;
}

static void check_filter_cursor(void)
{
    CHECK(ui.view == V_PART && ui.part == PART_303A && pg.n == 2 && cur_page() == 1);
    CHECK(pg.r[0][0].kind == R_S1PATCH && s1_ref_id(pg.r[0][0]) == 16);
    CHECK(pg.r[1][0].kind == R_S1PATCH && s1_ref_id(pg.r[1][0]) == 18);
}

static void check_controller_peek(void)
{
    choose_family(0, "FILTER");
    now_ms += 100;
    enc_acc[EN_SELECT] = 1;
    ui_input_only();
    check_filter_cursor();

    smc_ble_link_slot(1, 1);
    smc_poll();
    smc_slot = 1;
    smc.view = V_PART;
    smc.part = PART_303B;
    smc_page_set(0);
    pref_t faders[8], knobs[8];
    for (int i = 0; i < 8; ++i) {
        faders[i] = smc_target(i);
        knobs[i] = smc_knob_target(i);
    }
    CHECK(knobs[0].kind == R_S1PATCH && knobs[0].b == 1);

    smc_slot = 0;
    smc.view = V_PART;
    smc.part = PART_303A;
    smc_page_set(0);
    CHECK(smc_lock_toggle() && smc.locked && !smc_peek->on);
    CHECK(!smc_lock_button(1));
    CHECK(!smc_lock_button(0) && smc_peek->on);
    CHECK(cur_page() == 0 && pg.r[0][0].kind == R_S1PATCH && s1_ref_id(pg.r[0][0]) == 0);
    CHECK(smc_same(pg.r[0][0], smc_knob_target(0)));
    check_peek_peer(faders, knobs);
    now_ms += SMC_PEEK_MS + 1;
    smc_poll();
    CHECK(smc.locked && !smc_peek->on);
    check_filter_cursor();
    check_peek_peer(faders, knobs);

    smc_page_set(29);
    CHECK(smc_page_now() == 29 && !smc_peek->on);
    message(0x90, 0x63, 127);
    message(0x80, 0x63, 0);
    CHECK(smc_page_now() == 30 && smc_peek->on);
    CHECK(pg.n == 1 && cur_page() == 0 && pg.r[0][0].kind == R_BENGINE);
    CHECK(pg.r[0][1].kind == R_BPRESET && pg.r[0][2].kind == R_BSTATUS);
    CHECK(smc_same(pg.r[0][0], smc_knob_target(0)));
    check_peek_peer(faders, knobs);
    now_ms += SMC_PEEK_MS + 1;
    smc_poll();
    CHECK(smc.locked && !smc_peek->on);
    check_filter_cursor();
    check_peek_peer(faders, knobs);

    CHECK(smc_lock_toggle() && !smc.locked);
    smc_ble_link_slot(1, 0);
    smc_poll();
    puts("PASS compact Synth One locked PAGE and short Pause peeks restore the keyboard");
}
#endif

static void check_controller_pages(void)
{
    enum { SOUND_BANKS = 28, ARP_BANKS = 2, CONTROLLER_BANKS = SOUND_BANKS + ARP_BANKS + 1 };
    for (unsigned owner = 0; owner < NBASS; ++owner) {
        choose_family(owner, "FILTER");
        pref_t keyboard = pg.r[cur_page()][0];
        CHECK(pg.n == 2 && keyboard.kind == R_S1PATCH && s1_ref_id(keyboard) == 16);
        smc.view = V_PART;
        smc.part = PART_303A + owner;
        CHECK(smc_page_count() == CONTROLLER_BANKS);
        smc_page_set(CONTROLLER_BANKS - 1);
        CHECK(smc_page_now() == CONTROLLER_BANKS - 1);
        const smc_context_t context = smc_context();

        uint8_t ids[150] = {0};
        unsigned count = 0;
        for (int bank = 0; bank < SOUND_BANKS; ++bank) {
            const page_query_t *query = smc_query(&context, bank);
            CHECK(query->n == CONTROLLER_BANKS && query->page == bank && *query->title);
            for (unsigned knob = 0; knob < 4; ++knob) {
                pref_t ref = query->r[knob];
                if (ref.kind == R_NONE) continue;
                CHECK(ref.b == owner);
                CHECK(ref.kind == R_S1PATCH ||
                      (ref.kind == R_ENG && ref.a == T_303 && ref.c == ORIGINAL_SYNTHONE_CRUSH));
                unsigned id = ref.kind == R_S1PATCH ? s1_ref_id(ref) : 34;
                CHECK(id < sizeof ids && !ids[id]++);
                ++count;
            }
        }
        CHECK(count == 91);

        static const uint8_t arp_fields[] = {
            ARP_F_ON, ARP_F_RANGE, ARP_F_MODE, ARP_F_SPEED,
            ARP_F_LENGTH, ARP_F_INTERVAL, ARP_F_GATE
        };
        for (unsigned i = 0; i < sizeof arp_fields; ++i) {
            const page_query_t *query = smc_query(&context, SOUND_BANKS + (int)i / 4);
            pref_t ref = query->r[i % 4];
            CHECK(ref.kind == R_ARP && ref.a == arp_fields[i] && ref.b == owner);
        }
        CHECK(smc_query(&context, SOUND_BANKS + 1)->r[3].kind == R_NONE);
        const page_query_t sound = *smc_query(&context, context.page);
        CHECK(!strcmp(sound.title, "SOUND"));
        CHECK(sound.r[0].kind == R_BENGINE && sound.r[0].b == owner);
        CHECK(sound.r[1].kind == R_BPRESET && sound.r[1].b == owner);
        CHECK(sound.r[2].kind == R_BSTATUS && sound.r[2].b == owner);
        CHECK(sound.r[3].kind == R_NONE);

        smc_page_set(0);
        const smc_context_t oscillator_context = smc_context();
        const page_query_t oscillator = *smc_query(&oscillator_context, 0);
        CHECK(smc_page_now() == 0 && oscillator.r[0].kind == R_S1PATCH && s1_ref_id(oscillator.r[0]) == 0);
        /* Leave the controller on OSC 1 and cross from FILTER to ENVELOPES
         * using the keyboard's page encoder. */
        for (int step = 0; step < 2; ++step) {
            now_ms += 100;
            enc_acc[EN_SELECT] = 1;
            ui_input_only();
        }
        keyboard = pg.r[cur_page()][0];
        CHECK(cur_page() == 0 && keyboard.kind == R_S1PATCH && s1_ref_id(keyboard) == 22);
        CHECK(smc_page_count() == CONTROLLER_BANKS && smc_page_now() == 0);
        CHECK(!memcmp(&oscillator, smc_query(&oscillator_context, 0), sizeof oscillator));
        /* Exercise a refill as well as the cached page above. */
        smc_query(&oscillator_context, 1);
        smc_query(&oscillator_context, 2);
        CHECK(!memcmp(&oscillator, smc_query(&oscillator_context, 0), sizeof oscillator));
        CHECK(!memcmp(&sound, smc_query(&oscillator_context, CONTROLLER_BANKS - 1), sizeof sound));
    }
    puts("PASS 31 Synth One controller banks on both owners across keyboard family changes");
}
#endif

static void check_part(unsigned owner, uint8_t positions[S1_PATCH_COUNT])
{
    unsigned seen = 0, crush_count = 0;
    choose_family(owner, "OSCILLATORS");
    for (int bank = 0; bank < 28; ++bank) {
        for (int knob = 0; knob < 4; ++knob) {
            pref_t ref = pg.r[cur_page()][knob];
            if (ref.kind == R_ENG) {
                CHECK(ref.b == owner && pref_get(ref) == 0);
                capture(owner, bank, knob, "before");
                CHECK(turn_crush(ref, EN_K1 + knob, 12) == 12);
                capture(owner, bank, knob, "touched");
                now_ms += 1200;
                capture(owner, bank, knob, "applied");
                CHECK(turn_crush(ref, EN_K1 + knob, owner ? -1 : 1) == (owner ? 11 : 13));
                ++crush_count;
            }
            if (ref.kind != R_S1PATCH) continue;
            const int slot = s1_patch_slot(s1_ref_id(ref));
            if (slot < 0) continue;
            CHECK(ref.b == owner && !(seen & (1u << slot)));
            CHECK(pref_desc(ref)->max == S1_PATCH_STEPS && !pref_read_only(ref));
            seen |= 1u << slot;
            patch_refs[owner][slot] = ref;
            check_patch_knob(owner, bank, knob, ref, s1_patch_at((unsigned)slot));
            s1_patch_value value;
            CHECK(s1_read(ref, &value));
            positions[slot] = value.position;
        }
        now_ms += 100;
        enc_acc[EN_SELECT] = 1;
        ui_input_only();
    }
    CHECK(seen == (1u << S1_PATCH_COUNT) - 1u && crush_count == 1);
    CHECK(pg.n == 2 && pg.r[0][0].kind == R_ARP && pg.r[1][0].kind == R_ARP);
    choose_family(owner, "SOUND");
    CHECK(pg.n == 1 && pg.r[0][0].kind == R_BENGINE && pg.r[0][0].b == owner);
    CHECK(pg.r[0][1].kind == R_BPRESET && pref_read_only(pg.r[0][1]));
    CHECK(pg.r[0][2].kind == R_BSTATUS && pref_read_only(pg.r[0][2]));
    capture(owner, 30, -1, "sound");
}
#else
static void check_part(unsigned owner)
{
    static const unsigned ids[] = {2,5,16,17,19,22,23,24,25,26,27,28,29};
    static const char *const titles[] = {"OSCILLATOR", "FILTER", "FILTER ADSR", "AMP ADSR", "ARPEGGIATOR", "EFFECT", "SOUND"};
    int visited = 0;
    ui.part = (uint8_t)(PART_303A + owner);
    set_view(V_PART);
    ui_input_only(); /* Observe current bank before turning a physical control. */
    CHECK(pg.n == 7);
    for (int p = 0; p < pg.n; ++p) {
        *page_of(V_PART) = (uint8_t)p;
        CHECK(!strcmp(pg.title[p], titles[p]));
        ui.touched = -1;
        ui.msg_until = 0;
        capture(owner, p, -1, "overview");
        for (int k = 0; k < 4; ++k) {
            pref_t ref = pg.r[p][k];
            if (ref.kind == R_NONE) continue;
            if (p == 4) {
                static const int fields[] = {ARP_F_ON, ARP_F_RANGE, ARP_F_MODE, ARP_F_SPEED};
                CHECK(ref.kind == R_ARP && ref.b == owner && ref.a == fields[k]);
                continue;
            }
            if (p == 5) {
                CHECK(k == 0 && ref.b == owner && pref_get(ref) == 0);
                capture(owner, p, k, "before");
                CHECK(turn_crush(ref, EN_K1, 12) == 12);
                capture(owner, p, k, "touched");
                now_ms += 1200;
                capture(owner, p, k, "applied");
                continue;
            }
            if (p == 6) {
                CHECK(k < 3 && ref.b == owner);
                CHECK(ref.kind == (k == 0 ? R_BENGINE : k == 1 ? R_BPRESET : R_BSTATUS));
                continue;
            }
            CHECK(ref.kind == R_S1PATCH && ref.b == owner && ref.c == visited);
            const s1_patch_descriptor *d = s1_patch_at(ref.c);
            CHECK(d && d->factory_id == ids[visited++]);
            CHECK(pref_desc(ref)->max == S1_PATCH_STEPS && !pref_read_only(ref));
            if (p < 2) CHECK(tw(&FONT_T, matrix_name(ref)) <= 55);
            check_patch_knob(owner, p, k, ref, d);
        }
    }
    CHECK(visited == S1_PATCH_COUNT);
    *page_of(V_PART) = 0;
    button_tap(B_SEL);
    CHECK(ui.overlay == O_LIST);
    int seen = 0;
    /* Follow the selector through the real list, including group headings and
     * scrolling. Capture each selected control after the complete panel frame. */
    for (;;) {
        unsigned row = ui.list_sel;
        pref_t r = list_rows[row];
        if (r.kind == R_S1PATCH) {
            CHECK(r.b == owner && r.c == seen++);
            CHECK(row >= ui.list_top && row < (unsigned)ui.list_top + 9);
            s1_patch_value v;
            CHECK(s1_read(r, &v));
            const s1_patch_descriptor *d = s1_patch_at(r.c);
            check_readout(r, d, v.physical);
            char name[64];
            snprintf(name, sizeof name, "list-%c-factory-id-%02u", 'A' + owner, d->factory_id);
            ui_frame();
            shot(name);
        } else if (r.kind == R_ENG) {
            CHECK(r.b == owner && r.c == ORIGINAL_SYNTHONE_CRUSH);
            ui_frame();
            shot(owner ? "list-B-crush-rate" : "list-A-crush-rate");
        }
        now_ms += 100;
        enc_acc[EN_SELECT] = 1;
        ui_input_only();
        CHECK(ui.overlay == O_LIST);
        if (ui.list_sel == row) break;
        CHECK(ui.list_sel > row);
    }
    CHECK(seen == S1_PATCH_COUNT);
    CHECK(ui.list_sel + 1 == ui.list_n && list_rows[ui.list_sel].kind == R_BSTATUS);
    ui_frame();
    shot(owner ? "list-B-last" : "list-A-last");
    button_tap(B_HOME);
}

/* K2 selects a row and K3 edits it through the part list on SMK-37. */
static void edit_part_list(unsigned owner, uint8_t positions[S1_PATCH_COUNT])
{
    ui.part = (uint8_t)(PART_303A + owner);
    set_view(V_PART);
    ui_input_only();
    *page_of(V_PART) = 0;
    button_tap(B_SEL);
    CHECK(ui.overlay == O_LIST);
    unsigned edited = 0, crush_edits = 0;
    for (;;) {
        unsigned row = ui.list_sel;
        pref_t ref = list_rows[row];
        if (ref.kind == R_S1PATCH) {
            CHECK(ref.b == owner && ref.c == edited++);
            const s1_patch_descriptor *d = s1_patch_at(ref.c);
            s1_patch_value before, after, peer, peer_after;
            CHECK(s1_read(ref, &before));
            CHECK(engine_s1_patch_read(1-owner, d->factory_id, &peer));
            int step = before.position < 64 ? 1 : -1;
            now_ms += 128;
            enc_acc[EN_ALGO] = step;
            ui_input_only();
            CHECK(ui.overlay == O_LIST && ui.list_sel == row && engine_s1_patch_pending());
            audio_block();
            CHECK(s1_read(ref, &after) && after.position == before.position + step);
            CHECK(after.physical == s1_patch_physical(d, after.position));
            check_readout(ref, d, after.physical);
            CHECK(engine_s1_patch_read(1-owner, d->factory_id, &peer_after));
            CHECK(peer_after.revision == peer.revision && peer_after.physical == peer.physical);
            positions[ref.c] = after.position;
        } else if (ref.kind == R_ENG) {
            CHECK(ref.b == owner && turn_crush(ref, EN_ALGO, owner ? -1 : 1) == (owner ? 11 : 13));
            ++crush_edits;
        }
        now_ms += 128;
        enc_acc[EN_SELECT] = 1;
        ui_input_only();
        if (ui.list_sel == row) break;
        CHECK(ui.list_sel > row);
    }
    CHECK(edited == S1_PATCH_COUNT && crush_edits == 1);
    button_tap(B_HOME);
}

#endif

static void simultaneous_detents(void)
{
    ui.part = PART_303A;
    set_view(V_PART);
    ui_input_only();
#if X0X_S1C
    choose_family(1, "FILTER");
    const pref_t peer_ref = pg.r[0][0];
    choose_family(0, "FILTER");
#else
    *page_of(V_PART) = 0;
    const pref_t peer_ref = PR(R_S1PATCH, 0, 1, 0);
#endif
    const pref_t left = pg.r[0][0], right = pg.r[0][1];
    s1_patch_value a, b, peer, value;
    CHECK(s1_read(left, &a) && s1_read(right, &b));
    CHECK(s1_read(peer_ref, &peer));
    const int left_step = a.position == S1_PATCH_STEPS ? -1 : 1;
    const int right_step = b.position == S1_PATCH_STEPS ? -1 : 1;
    const int peer_step = peer.position == S1_PATCH_STEPS ? -1 : 1;
    now_ms += 1000;
    enc_acc[EN_K1] = left_step;
    enc_acc[EN_K1+1] = right_step;
    ui_input_only();
    CHECK(!strcmp(ui.msg, "EDIT BUSY - RETRY"));
    CHECK(s1_read(left, &value) && value.physical == a.physical);
    CHECK(s1_read(right, &value) && value.physical == b.physical);
    pref_set(peer_ref, peer.position + peer_step);
    audio_block();
    CHECK(s1_read(left, &value) && value.position == a.position + left_step);
    CHECK(s1_read(right, &value) && value.physical == b.physical);
    CHECK(s1_read(peer_ref, &value) && value.position == peer.position + peer_step);
    now_ms += 100;
    enc_acc[EN_K1+1] = right_step;
    ui_input_only();
    audio_block();
    CHECK(s1_read(right, &value) && value.position == b.position + right_step);
}

int main(void)
{
    setup(V_PART, PART_303A);
    /* The SMC-only fixture replaces the BT byte. Keep its role and restore
     * the shipping clock-input bit before exercising complete project I/O. */
    proj.set.bt |= PROJ_BT_CLK_IN;
    CHECK(project_validate_for(&proj) == 0);
    select_bank(0, ORIGINAL_SOUND_SYNTHONE);
    select_bank(1, ORIGINAL_SOUND_SYNTHONE);
#if X0X_S1C && X0X_ARP_ENGINE
#if SMC_PEERS > 1
    check_controller_peek();
#endif
    check_controller_pages();
#endif
    simultaneous_detents();
    uint8_t positions[2][S1_PATCH_COUNT];
#if X0X_S1C
    check_part(0, positions[0]);
    check_part(1, positions[1]);
#else
    check_part(0);
    check_part(1);
    edit_part_list(0, positions[0]);
    edit_part_list(1, positions[1]);
#endif
    CHECK(project_validate_for(&proj) == 0);
    CHECK(project_save() == 0);
    sound_t saved = proj.sound;
    s1_patch_value original, fresh;
    CHECK(engine_s1_patch_read(0, 16, &original));
    CHECK(engine_s1_patch_set(0, original.revision, 16, 0) == S1_EDIT_QUEUED);
    select_bank(0, ORIGINAL_SOUND_SYNTHONE);
#if X0X_S1C
    const float init_cutoff = 20000.f;
    const pref_t cutoff = patch_refs[0][2];
#else
    const float init_cutoff = 2000.f;
    const pref_t cutoff = PR(R_S1PATCH, 0, 0, 2);
#endif
    CHECK(engine_s1_patch_read(0, 16, &fresh) && fresh.physical == init_cutoff);
    CHECK(fresh.revision != original.revision);
    CHECK(engine_s1_patch_set(0, original.revision, 16, 0) == S1_EDIT_REJECTED);
    check_readout(cutoff, s1_patch_at(2), init_cutoff);
    CHECK(engine_s1_patch_set(0, fresh.revision, 16, 0) == S1_EDIT_QUEUED);
    CHECK(project_load() == 0);
    engine_apply_sound(&proj.sound);
    audio_block();
    CHECK(!memcmp(&saved, &proj.sound, sizeof saved));
    CHECK(engine_s1_patch_set(0, fresh.revision, 16, 0) == S1_EDIT_REJECTED);
    for (unsigned part = 0; part < 2; ++part)
        for (unsigned i = 0; i < S1_PATCH_COUNT; ++i) {
#if X0X_S1C
            pref_t ref = patch_refs[part][i];
#else
            pref_t ref = PR(R_S1PATCH, 0, part, i);
#endif
            s1_patch_value v;
            CHECK(s1_read(ref,&v));
            CHECK(v.position == positions[part][i]);
            check_readout(ref,s1_patch_at(i),v.physical);
        }
    for (unsigned part = 0; part < 2; ++part) {
        pref_t crush = PR(R_ENG, T_303, part, ORIGINAL_SYNTHONE_CRUSH);
        CHECK(pref_get(crush) == (part ? 11 : 13));
    }
    select_bank(0, ORIGINAL_SOUND_MIAMI);
    CHECK(!s1_read(cutoff, &fresh));
    char number[24], unit[12];
    pref_value(cutoff, number, unit);
#if X0X_S1C
    CHECK(!*number && !*unit);
#else
    CHECK(!strcmp(number, "--") && !*unit);
#endif
    sound_t switched = proj.sound;
    pref_set(cutoff, 0);
    CHECK(!engine_s1_patch_pending() && !memcmp(&switched, &proj.sound, sizeof switched));
#if X0X_S1C
    CHECK(s1_part_programs() == 0);
#else
    CHECK(original_sound_factories(ORIGINAL_SOUND_SYNTHONE) == 1);
#endif
    CHECK(engine_bass_select_preset(0, ORIGINAL_SOUND_SYNTHONE, 1, &proj.sound) == -1);
    CHECK(engine_bass_bank(0) == ORIGINAL_SOUND_MIAMI && !engine_bass_preset_pending(0));
    CHECK(engine_s1_patch_read(1, 16, &fresh));
    CHECK(pref_read_only(PR(R_BPRESET,0,1,0)));
    printf("PASS Synth One INIT patch: %u checks on both owners, including CRUSH RATE and save/load\n", checks);
    return 0;
}
