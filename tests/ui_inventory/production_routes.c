/* SPDX-License-Identifier: GPL-3.0-only */
#include "../host/inventory_smc_helpers.inc"
#include "app/smk_apc40.h"
#include "app/apc40_lcd565.h"
#include "app/apc40_lcd_idle.h"
#include "app/smk_clip_colour.h"

static uint8_t was_on;
static volatile uint8_t apc_led_velocity[SMK_APC40_CLIP_COUNT];
static volatile uint8_t apc_cell_flags[SMK_APC40_CLIP_COUNT];
static uint8_t apc_cols, apc_rows, apc_origin_col, apc_origin_row, apc_view, apc_view_has_clips;
static uint32_t irq_save(void) { return 0; }
static void irq_restore(uint32_t irq) { CHECK(!irq); }
#define SMK_CLIP_LCD_MIN_MS 64u
#define fm1_ms now_ms
#include "../host/inventory_banded_clip_grid.inc"
#undef fm1_ms

#define ck inventory_ck
#define ck_get inventory_ck_get
#define ck_val_txt inventory_ck_val_txt
#define CK_FLD_N INVENTORY_CK_FLD_N
#define CK_BASE ck_t *cp = &ck
#define CK_SET settings_t *sp = &proj.set
#include "../host/inventory_banded_clip_keys.inc"
#undef ck
#undef ck_get
#undef ck_val_txt
#undef CK_FLD_N
#undef CK_BASE
#undef CK_SET

static void f1_route_receipt(const char *name, const char *kind)
{
    printf("PRODUCTION_ROUTE %s %s", kind, name);
    for (unsigned i = 0; i < sizeof f1_route_seen; ++i)
        if (f1_route_seen[i]) printf(" %u", i);
    putchar('\n');
}

static void route_button(int button, int down)
{
    now_ms += 30;
    held_btn = down ? 1u << button : 0;
    input();
}

static void route_tap(int button)
{
    route_button(button, 1);
    route_button(button, 0);
}

static void route_turn(int encoder, int delta)
{
    now_ms += 100;
    enc_acc[encoder] = delta;
    input();
}

static void route_part(int part)
{
    for (int n = 0; ui.part != part && n < NPARTS; ++n)
        route_turn(EN_ALGO, part_position(part) > part_position(ui.part) ? 1 : -1);
    CHECK(ui.part == part);
}

static void frame_from(const char *name, const char *kind)
{
    unsigned previous = ui.frame;
#if X0X_CANVAS_TAPE
    unsigned rejects = cv_tape_rejects;
#endif
    for (int n = 0; n < 8; ++n) audio_block();
    memset(blit_hash, 0, sizeof blit_hash);
    memset(cv_tile_valid, 0, sizeof cv_tile_valid);
    ui_frame();
    CHECK(ui.frame == previous + 1);
#if X0X_CANVAS_TAPE
    CHECK(cv_tape_rejects == rejects);
#endif
    shot(name);
    f1_route_receipt(name, kind);
}

static void route_frame(const char *name)
{
    frame_from(name, "host-input");
}

static void clip_grid_fixture(void)
{
    /* APC feedback lives outside the host keyboard fixture. Exercise the exact
     * banded painter and LCD commit against explicit clip state. */
    setup(V_SEQ, PART_909);
    clip_grid_mode = 1;
    apc_cols = 8;
    apc_rows = 5;
    apc_view_has_clips = 1;
    for (unsigned n = 0; n < SMK_APC40_CLIP_COUNT; ++n) {
        apc_led_velocity[n] = (uint8_t)(1 + (n * 3) % 127);
        apc_cell_flags[n] = n % 3 == 0 ? SMK_APC40_CELL_QUEUED : 0;
    }
    frame_from("clip-grid-banded-queued", "fixture-ram");
    smk_apc40_lcd_map_t m = smk_apc40_lcd_map(apc_cols, apc_rows, apc_origin_col,
                                             apc_origin_row, 1, 240, MAIN_ROWS);
    CHECK(m.ncols == 8 && m.nrows == 5);
    for (unsigned row = 0; row < m.nrows; ++row) {
        for (unsigned col = 0; col < m.ncols; ++col) {
            unsigned note = (m.row0 + row) * SMK_APC40_SOURCE_COLS + m.col0 + col;
            unsigned x = m.x0 + col * m.pitch + m.pitch / 2;
            unsigned y = MAIN_Y + m.y0 + smk_apc40_lcd_screen_row(&m, m.row0 + row) * m.pitch + m.pitch / 2;
            uint16_t expected = apc_cell_flags[note] ? C_WHITE : smk_clip_lcd565(apc_led_velocity[note]);
            CHECK(note < SMK_APC40_CLIP_COUNT && x < 240 && y < 240);
            CHECK(fb[y * 240 + x] == swap16(expected));
        }
    }
    for (unsigned page = 1; page <= 3; ++page) {
        unsigned fields = page == 3 ? 9 : 4;
        for (unsigned field = 0; field < fields; ++field) {
            /* The retained input stub only tests page ownership. The actual
             * selected field and native display state belong to inventory_ck. */
            ck.pg = inventory_ck.pg = (uint8_t)(page | (CK_PAGE_FIELDS[page - 1][field] << 4));
            now_ms += 100;
            char name[48];
            snprintf(name, sizeof name, "clip-keys-banded-page-%u-field-%u", page, field);
            frame_from(name, "fixture-ram");
        }
    }
}

static void generator_routes(void)
{
    route_part(PART_BRK);
    route_tap(B_ARP);
    CHECK(ui.view == V_HOME && ui.overlay == O_NONE);
    CHECK(!strcmp(ui.msg, "TB-3PO UNAVAILABLE"));
    route_frame("break-generator-unavailable");

    route_part(PART_303B);
    route_tap(B_ARP);
    CHECK(ui.view == V_GEN && cur_page() == 0);
    route_tap(B_OCTUP);
    route_frame("bass-generator-new-line");
    route_tap(B_ARP);
    CHECK(ui.view == V_GEN && cur_page() == 1);
    route_frame("bass-generator-scale");
    route_button(B_ARP, 1);
    now_ms += HELP_HOLD;
    input();
    CHECK(ui.help == B_ARP + 1);
    route_frame("bass-generator-help");
    route_button(B_ARP, 0);
    CHECK(!ui.help && cur_page() == 1);

    route_turn(EN_ALGO, -1);
    CHECK(ui.part == PART_BRK && ui.view == V_PART);
    route_frame("bass-generator-exits-to-break-loops");
    route_tap(B_HOME);
    CHECK(ui.view == V_HOME);
    route_frame("home-with-generated-bass-pattern");
}

static void mixer_routes(void)
{
    route_part(PART_909);
    route_tap(B_LFO);
    CHECK(ui.view == V_MIX);
    for (int n = 0; cur_page() != MIX_FIRST_KIT_PAGE && n < pg.n; ++n)
        route_tap(B_LFO);
    CHECK(cur_page() == MIX_FIRST_KIT_PAGE);
    route_turn(EN_K2, -1);
    CHECK(ui.touched == 1);
    route_frame("drum-mix-encoder-readout");
    CHECK(readout_box);
    now_ms += 1000;
    route_frame("drum-mix-readout-expired");
    CHECK(!readout_box && ui.touched == -1);

    for (int n = 0; strcmp(pg.title[cur_page()], "WAVE") && n < pg.n; ++n)
        route_tap(B_LFO);
    CHECK(!strcmp(pg.title[cur_page()], "WAVE"));
    route_tap(B_PLAY);
    audio_block();
    CHECK(seq.playing);
    route_frame("mix-wave-playing");
    route_tap(B_PLAY);
    audio_block();
    CHECK(!seq.playing);

    route_tap(B_HOME);
    CHECK(ui.view == V_HOME);
    fader(0, 0);
    CHECK(!smc_peek->on && smc_ui_active() && ui.view == V_HOME);
    route_frame("smc-home-fader");
    now_ms += 1200;
    route_frame("smc-home-fader-expired");
    CHECK(!smc_ui_active() && ui.view == V_HOME);
}

static void confirmation_route(void)
{
    route_button(B_SAVE, 1);
    held_btn |= 1u << B_REC;
    input();
    held_btn &= ~(1u << B_REC);
    input();
    route_button(B_SAVE, 0);
    CHECK(ui.overlay == O_ASK && ui.ask_act == ACT_CLEAR_PART);
    route_frame("clear-part-confirmation");
    route_tap(B_HOME);
    CHECK(ui.overlay == O_NONE);
}

static void synth_routes(void)
{
    route_part(PART_303A);
    route_tap(B_EDIT);
    CHECK(ui.view == V_PART);
    for (int n = 0; pg.r[cur_page()][0].kind != R_BENGINE && n < pg.n; ++n)
        route_tap(B_EDIT);
    CHECK(pg.r[cur_page()][0].kind == R_BENGINE);
    for (int n = 0; engine_bass_requested_bank(0) != ORIGINAL_SOUND_JUNO && n < 4; ++n) {
        int current = engine_bass_requested_bank(0);
        route_turn(EN_K1, current < (int)ORIGINAL_SOUND_JUNO ? 1 : -1);
    }
    CHECK(engine_bass_requested_bank(0) == ORIGINAL_SOUND_JUNO);
    now_ms += 150;
    for (int n = 0; n < 30; ++n) { input(); audio_block(); }
    CHECK(engine_bass_bank(0) == ORIGINAL_SOUND_JUNO);
    route_frame("superj6-sound-selector");
    route_tap(B_EDIT);
    route_frame("superj6-sound-first-bank");

    for (int n = 0; pg.r[cur_page()][0].kind != R_BENGINE && n < pg.n; ++n)
        route_tap(B_EDIT);
    CHECK(pg.r[cur_page()][0].kind == R_BENGINE);
    route_turn(EN_K1, ORIGINAL_SOUND_SYNTHONE < ORIGINAL_SOUND_JUNO ? -1 : 1);
    CHECK(engine_bass_requested_bank(0) == ORIGINAL_SOUND_SYNTHONE);
    now_ms += 150;
    for (int n = 0; n < 30; ++n) { input(); audio_block(); }
    CHECK(engine_bass_bank(0) == ORIGINAL_SOUND_SYNTHONE);
    route_frame("synthone-sound-selector");
    route_tap(B_EDIT);
    route_frame("synthone-sound-first-bank");
}

int main(void)
{
    setup(V_HOME, PART_909);
    generator_routes();
    mixer_routes();
    confirmation_route();
    synth_routes();
    clip_grid_fixture();
    printf("PASS physical route checks %u\n", checks);
    return 0;
}
