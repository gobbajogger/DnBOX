/* SPDX-License-Identifier: GPL-3.0-only */
/* Physical BREAK knobs commit their sound immediately, as in 0.0.26. */
#define SMC_UI_MAIN inherited_direct_break_fixture
#include "smc_ui_test.c"
#include "dsp/ima_adpcm.h"

static uint8_t direct_assets[3][4096];
static uint8_t direct_outlines[3][232];
static int direct_first;

static void direct_turn(int bank, int delta)
{
    now_ms += 20;
    enc_acc[EN_K1 + bank] = delta;
    input();
}

static void direct_tap(int button)
{
    held_btn = 1u << button; now_ms += 20; input();
    held_btn = 0; now_ms += 20; input();
}

static int direct_slot(int bank)
{
    return bank ? cur_pat()->brk.slot_b : cur_pat()->brk.slot_a;
}

static void direct_outline(int bank, int asset)
{
    uint8_t actual[232];
    CHECK(engine_brk_outline(bank, actual, sizeof actual));
    CHECK(!memcmp(actual, direct_outlines[asset], sizeof actual));
}

static void direct_setup(int theme)
{
    memset(slot_nz, 0, sizeof slot_nz);
    setup(V_PART, PART_BRK);
    proj.set.palette = theme ? NPALETTES - 1 : 0;
    palette_set(proj.set.palette);
    for (int i = 0; i < 16; ++i) audio_block();
    direct_first = engine_brk_nslots();
    const uint8_t packed[3] = {0x10, 0x21, 0x32};
    for (int k = 0; k < 3; ++k) {
        memset(direct_assets[k], packed[k], sizeof direct_assets[k]);
        slot_is_img[k] = 0; slot_nz[k] = 1;
        slot_data[k][0] = direct_assets[k]; slot_n[k][0] = 8192;
        slot_rate[k][0] = 22050;
        /* Independently decode known storage bytes into the visible signature. */
        uint32_t per = (8192u + 231u) / 232u, col = 0;
        int32_t pred = 0, index = 0, peak = 0;
        memset(direct_outlines[k], 0, sizeof direct_outlines[k]);
        for (uint32_t i = 0; i < 8192; ++i) {
            int32_t sample = ima_decode(direct_assets[k], i, &pred, &index);
            uint32_t next = i / per;
            if (next != col) {
                direct_outlines[k][col] = (uint8_t)(peak >= 32768 ? 255 : peak >> 7);
                col = next; peak = 0;
            }
            if (sample < 0) sample = -sample;
            if (sample > peak) peak = sample;
        }
        direct_outlines[k][col] = (uint8_t)(peak >= 32768 ? 255 : peak >> 7);
    }
    CHECK(memcmp(direct_outlines[0], direct_outlines[1], 232));
    CHECK(memcmp(direct_outlines[1], direct_outlines[2], 232));
    engine_brk_loops();
    CHECK(engine_brk_nslots() == direct_first + 3);
    CHECK(pg.r[0][0].kind == R_BRKSLOT && pg.r[0][0].a == 0);
    CHECK(pg.r[0][1].kind == R_BRKSLOT && pg.r[0][1].a == 1);
    pref_set(PR(R_BRKSLOT, 0, 0, 0), direct_first);
    pref_set(PR(R_BRKSLOT, 1, 0, 0), direct_first);
    audio_block();
    ui.dirty = 0;
}

static void test_direct_bank(int theme, int bank)
{
    direct_setup(theme);
    const int peer = 1 - bank;
    pref_set(PR(R_BRKSLOT, peer, 0, 0), direct_first + 2);
    audio_block(); ui.dirty = 0;
    brkpart_t expected = cur_pat()->brk;
    if (bank) expected.slot_b = direct_first + 1;
    else expected.slot_a = direct_first + 1;
    direct_turn(bank, 1);
    /* No button or audio callback is required to persist the requested sound. */
    CHECK(direct_slot(bank) == direct_first + 1);
    CHECK(!memcmp(&cur_pat()->brk, &expected, sizeof expected));
    CHECK(ui.dirty && !engine_brk_preview_active());
    CHECK(pref_get(PR(R_BRKSLOT, bank, 0, 0)) == direct_slot(bank));
    audio_block();
    direct_outline(bank, 1); direct_outline(peer, 2);
    CHECK(!engine_brk_held());
    CHECK(ui.msg_until == 0 || !strstr(ui.msg, "PREVIEW"));

    /* Fast turns still advance one named sound and clamp at the bank ends. */
    direct_turn(bank, 12); CHECK(direct_slot(bank) == direct_first + 2);
    direct_turn(bank, 12); CHECK(direct_slot(bank) == direct_first + 2);
    direct_turn(bank, -12); CHECK(direct_slot(bank) == direct_first + 1);
    direct_turn(bank, -1); CHECK(direct_slot(bank) == direct_first);
    for (int i = direct_first; i > 0; --i) {
        direct_turn(bank, -1); CHECK(direct_slot(bank) == i - 1);
    }
    direct_turn(bank, -12); CHECK(direct_slot(bank) == 0);
    direct_turn(bank, 12); CHECK(direct_slot(bank) == 1);
    CHECK(direct_slot(peer) == direct_first + 2);

    pref_set(PR(R_BRKSLOT, bank, 0, 0), direct_first);
    audio_block(); direct_turn(bank, 1); audio_block();
    now_ms += 1500; ui_frame();
    CHECK(direct_slot(bank) == direct_first + 1 && !engine_brk_preview_active());
    draw_header(); draw_main(); draw_knobs();
    char name[80];
    snprintf(name, sizeof name, "break-direct-%c-%s", bank ? 'B' : 'A', theme ? "light" : "dark");
    shot(name);

    /* SCALE opens its ordinary list immediately; PATCH navigates back/home. */
    direct_tap(B_SEL); CHECK(ui.overlay == O_LIST);
    CHECK(direct_slot(bank) == direct_first + 1);
    direct_tap(B_HOME); CHECK(ui.overlay == O_NONE && ui.view == V_PART);
    CHECK(direct_slot(bank) == direct_first + 1);
    direct_tap(B_HOME); CHECK(ui.view == V_HOME);
    CHECK(direct_slot(bank) == direct_first + 1);
    direct_tap(B_EDIT); CHECK(ui.view == V_PART);
    direct_outline(bank, 1); direct_outline(peer, 2);
    CHECK(!engine_brk_preview_active());
}

static void test_playing_bank(int theme, int bank)
{
    direct_setup(theme);
    brkpart_t *bp = &cur_pat()->brk;
    bp->steps = 0xffff;
    bp->set[BRK_BCHANCE] = bank ? 100 : 0;
    bp->set[BRK_COMPLEX] = bp->set[BRK_PHRASE] = 0;
    engine_brk_loops(); seq.mute = 0; seq.req_start = 1;
    int slice = -1, sounding = -1, div = 0, running = 0;
    for (int i = 0; i < 400; ++i) {
        audio_block();
        engine_brk_state(&slice, &sounding, &div, &running);
        if (running && sounding == bank && slice >= 0) break;
    }
    CHECK(running && sounding == bank && slice >= 0);
    direct_turn(bank, 1);
    CHECK(direct_slot(bank) == direct_first + 1);
    CHECK(direct_slot(1 - bank) == direct_first);
    CHECK(seq.playing && !engine_brk_preview_active());
    for (int i = 0; i < 16; ++i) audio_block();
    engine_brk_flush();
    direct_outline(bank, 1); direct_outline(1 - bank, 0);
    now_ms += 1500; ui_frame(); draw_header(); draw_main(); draw_knobs();
    char name[80];
    snprintf(name, sizeof name, "break-direct-playing-%c-%s", bank ? 'B' : 'A', theme ? "light" : "dark");
    shot(name);
    seq.req_stop = 1; audio_block();
}

static void test_held_slice(void)
{
    direct_setup(0);
    engine_brk_live(32, 1); audio_block();
    CHECK(engine_brk_held());
    uint32_t held = engine_brk_held();
    direct_turn(0, 1);
    CHECK(direct_slot(0) == direct_first + 1);
    CHECK(ui.dirty && !engine_brk_preview_active() && engine_brk_held() == held);
    /* Same slice count publishes the new bank without releasing held input. */
    direct_outline(0, 1);
    engine_brk_live(32, 0); audio_block(); engine_brk_flush();
    CHECK(!engine_brk_held());
    direct_outline(0, 1); direct_outline(1, 0);
    CHECK(direct_slot(0) == direct_first + 1);
}

int main(void)
{
    for (int theme = 0; theme < 2; ++theme)
        for (int bank = 0; bank < 2; ++bank) {
            test_direct_bank(theme, bank);
            test_playing_bank(theme, bank);
        }
    test_held_slice();
    printf("BREAK direct selection: %u checks, both banks/themes, stored/audio identity, stopped/playing/held selection, bounds and normal SCALE/PATCH navigation PASS\n", checks);
    return 0;
}
