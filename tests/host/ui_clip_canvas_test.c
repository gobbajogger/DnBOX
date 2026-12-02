/* SPDX-License-Identifier: GPL-3.0-only */
#define BOARD_SMK37 1
#define main simulator_main
#include "../../host/x0x_host.c"
#undef main

#include "app/smk_apc40.h"
#include "app/apc40_lcd565.h"
#include "app/apc40_lcd_idle.h"
#include "app/smk_clip_colour.h"
#include "app/smk_clip_keys.h"

#define SMK_BIG
#define FM1_BASE(p) ((void)(p))
#define fm1_ms now_ms
static uint8_t clip_grid_mode = 1u, apc_view;
static uint32_t irq_save(void) { return 0; }
static void irq_restore(uint32_t state) { (void)state; }
#include "clip_canvas_source.inc"

uint8_t smk_clip_transport_button(uint8_t b, uint8_t p) { return 0; }
uint8_t smk_clip_history_button(uint8_t b, uint8_t p, uint8_t h) { return 0; }
void smk_play_note_button(uint8_t p, uint8_t h) {}
void smk_ck_poll(void) {}
uint8_t smk_ck_flash_busy(void) { return 0; }
uint8_t smk_padcal_on(void) { return 0; }
void smk_padcal_enter(void) {}
uint8_t smk_padcal_draw(uint32_t w, uint32_t h) { return 0; }
void smc_frame(void) {}
void smc_poll(void) {}
void smc_project_reset(void) {}
int smc_project_active(void) { return 0; }
void smc_ui_cancel(void) {}
int smc_ui_active(void) { return 0; }
void smc_ui_draw(void) {}

static unsigned checks, captures;
#define CHECK(x) do { \
    ++checks; \
    if (!(x)) { fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #x); exit(1); } \
} while (0)

static uint16_t pixel(unsigned x, unsigned y) { return swap16(fb[y * 240 + x]); }

static void frame_clip(void)
{
    now_ms += 64;
    draw_header();
    draw_main();
    draw_knobs();
#if CV_TAPE_THIN
    CHECK(!cv_tape_capturing && !cv_tape_error && !cv_tape_rejects);
#endif
}

static void capture(const char *theme, const char *state)
{
    char path[80];
    snprintf(path, sizeof path, "%s-%s.png", theme, state);
    png_write(path);
    snprintf(path, sizeof path, "%s-%s.rgb565be", theme, state);
    FILE *raw = fopen(path, "wb");
    CHECK(raw);
    CHECK(fwrite(fb, sizeof fb, 1, raw) == 1);
    CHECK(fclose(raw) == 0);
    ++captures;
}

static void grid(const char *theme, const char *state)
{
    frame_clip();
    capture(theme, state);
    smk_apc40_lcd_map_t map = smk_apc40_lcd_map(apc_cols, apc_rows, apc_origin_col, apc_origin_row,
                                               apc_view_has_clips, 240, 2 * BAND_H);
    CHECK(map.pitch && map.ncols && map.nrows);
    uint8_t in_view[SMK_APC40_CLIP_COUNT] = {0};
    for (unsigned pad = 0; pad < SMK_APC40_PAD_COUNT; ++pad) {
        unsigned note = smk_apc40_note_for_pad_view(apc_cols, apc_rows, apc_origin_col, apc_origin_row, apc_view, pad);
        if (note < SMK_APC40_CLIP_COUNT)
            in_view[note] = 1u;
    }
    for (unsigned row = 0; row < map.nrows; ++row)
        for (unsigned col = 0; col < map.ncols; ++col) {
            unsigned note = (map.row0 + row) * SMK_APC40_SOURCE_COLS + map.col0 + col;
            int x = map.x0 + col * map.pitch + map.pitch / 2;
            int y = map.y0 + smk_apc40_lcd_screen_row(&map, map.row0 + row) * map.pitch + map.pitch / 2;
            CHECK(note < SMK_APC40_CLIP_COUNT && x >= 0 && x < 240 && y >= 0 && y < 2 * BAND_H);
            uint16_t expected = (apc_cell_flags[note] & SMK_APC40_CELL_QUEUED) ? C_AMB :
                apc_led_velocity[note] ? smk_clip_lcd565(apc_led_velocity[note]) : C_DIM;
            CHECK(pixel(x, MAIN_Y + y) == expected);
            CHECK(pixel(x - map.pitch / 2, MAIN_Y + y - map.pitch / 2) == (in_view[note] ? C_WHITE : C_BLACK));
            if (apc_cell_flags[note] & SMK_APC40_CELL_QUEUED)
                CHECK(pixel(x - map.pitch / 8, MAIN_Y + y) == C_BLACK);
        }
    uint32_t total = blits;
    draw_main();
    CHECK(blits == total);
    now_ms += 64;
    draw_main();
    CHECK(blits == total);
}

static void stages(const char *theme)
{
    for (unsigned stage = 1; stage <= 3; ++stage) {
        unsigned fields = stage == 3 ? 9 : 4;
        for (unsigned field = 0; field < fields; ++field) {
            char state[32];
            ck.pg = stage | (CK_PAGE_FIELDS[stage - 1][field] << 4);
            ck_t before = ck;
            settings_t settings = proj.set;
            frame_clip();
            snprintf(state, sizeof state, "stage-%u-field-%u", stage, field);
            capture(theme, state);
            CHECK(!memcmp(&before, &ck, sizeof ck));
            CHECK(!memcmp(&settings, &proj.set, sizeof settings));
            unsigned x = stage == 3 && field >= 5 ? 122 : 6;
            unsigned y = MAIN_Y + 16 + (field % 5) * (stage == 3 ? 11 : 14);
            CHECK(pixel(x, y + 4) == UI_N_ACCENT);
            CHECK(pixel(x + 2, y + 2) == UI_N_SELECT);
            CHECK(pixel(10, MAIN_Y + 76) == UI_N_ACCENT);
            CHECK(pixel(10, MAIN_Y + 121) == UI_N_ACCENT);
            CHECK(pixel(12 + (stage - 1) * 59, KNOB_Y + 18) == C_WHITE);
            CHECK(pixel(3, KNOB_Y + 7) == UI_N_ACCENT);
            CHECK(pixel(62, KNOB_Y + 7) == UI_N_FACE);
        }
    }
}

int main(void)
{
    boot();
    now_ms = 1000;
    ui.part = PART_909;
    set_view(V_SEQ);
    ui.touched = -1;
    ui.msg_until = 0;
    proj.set.ck_ch = 2;
    proj.set.ck_rate = 8;
    proj.set.ck_gate = 4;
    apc_link_host = 1;
    apc_view_has_clips = 1;
    for (unsigned light = 0; light < 2; ++light) {
        const char *theme = light ? "light" : "dark";
        palette_set(light ? 5 : 0);
        memset(blit_hash, 0, sizeof blit_hash);
        smk_clip_lcd_force();
        ck.pg = ck.on = 0;
        ck.keys[0] = ck.keys[1] = 0;
        apc_cols = 8;
        apc_rows = 5;
        apc_origin_col = apc_origin_row = apc_view = 0;
        memset((void *)apc_led_velocity, 0, sizeof apc_led_velocity);
        memset((void *)apc_cell_flags, 0, sizeof apc_cell_flags);
        grid(theme, "clip-grid-empty");
        for (unsigned i = 0; i < 40; ++i)
            apc_led_velocity[i] = (uint8_t)(1 + (i * 3) % 127);
        grid(theme, "clip-grid-full-view0");
        for (unsigned i = 0; i < 40; ++i)
            apc_cell_flags[i] = i % 3 == 0 ? SMK_APC40_CELL_QUEUED : 0;
        grid(theme, "clip-grid-queued-view0");
        apc_view = 1;
        grid(theme, "clip-grid-queued-view1");
        apc_cols = apc_rows = 4;
        apc_origin_col = 2;
        apc_origin_row = 1;
        apc_view = 0;
        grid(theme, "clip-grid-compact-offset");
        ck.on = CK_M_SCALE | CK_M_ARP;
        ck.keys[0] = 1u;
        ck.keys[1] = 1u << 4;
        stages(theme);
    }
    printf("PASS %u Clip Grid and Clip Keys captures, %u checks, six-row tape=%u\n",
           captures, checks, CV_ROWS == 6u);
    return 0;
}
