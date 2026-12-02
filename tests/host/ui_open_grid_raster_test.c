/* SPDX-License-Identifier: GPL-3.0-only */
/* Compare the six-row direct canvas to the production command tape. */
#define SMC_UI_MAIN unused_smc_fixture
#define cv_commit_rect(region, x, y) cv_tape_commit_whole_main()
#include "smc_ui_test.c"
#undef cv_commit_rect

static uint16_t direct[CV_MAX];

static void check_frames(uint16_t bg, uint16_t ink, int x, int y, int w, int h)
{
    cv_tape_scene scene;
    cv_begin(240, 240, bg);
    cv_tape_scene_begin(&scene);
    frame(x, y, w, h, ink);
    cv_tape_scene_end(&scene);
    cv_tape_capturing = 0;
    CHECK(!cv_tape_error);
    CHECK(scene.end - scene.begin <= 22); /* one legacy outline record */

    for (unsigned row = 0; row < 240; row += CV_ROWS) {
        cv_window(240, 240, row, CV_ROWS, bg);
        frame(x, y, w, h, ink);
        for (int sy = (int)row; sy < (int)row + (int)CV_ROWS; ++sy) {
            for (int sx = 0; sx < 240; ++sx) {
                int dx = sx - x, dy = sy - y;
                int edge = dx >= 0 && dx < w && dy >= 0 && dy < h &&
                           (dx == 0 || dy == 0 || dx == w - 1 || dy == h - 1);
                CHECK(cv_px[(sy - row) * 240 + sx] == swap16(edge ? ink : bg));
            }
        }
        memcpy(direct, cv_px, sizeof direct);
        cv_tape_replay(&scene, row, CV_ROWS);
        CHECK(!memcmp(direct, cv_px, sizeof direct));
    }
}

/* Compute one half-coverage pixel against the rectangle beneath the icon,
 * independently of the blend code and of the canvas clear color. */
static uint16_t half_ink(uint16_t face, uint16_t ink)
{
    return (uint16_t)((((face >> 11) + (ink >> 11)) / 2 << 11) |
                      ((((face >> 5) & 63) + ((ink >> 5) & 63)) / 2 << 5) |
                      (((face & 31) + (ink & 31)) / 2));
}

static int square_glyph(int glyph)
{
    return glyph == UI_G_STOP || glyph == UI_G_PATTERN || glyph == UI_G_KEY ||
           glyph == UI_G_FX_GATE8 || glyph == UI_G_FX_TRANCE;
}

static void draw_icon(int glyph, int scale, int x, int y, uint16_t face, uint16_t ink)
{
    cv_rect(x, y, 9 * scale, 9 * scale, face);
    ui_pictogram(x, y, glyph, scale, ink);
}

static void check_icon(int glyph, int scale, int x, int y, uint16_t bg, uint16_t face, uint16_t ink)
{
    cv_tape_scene scene;
    cv_begin(240, 240, bg);
    cv_tape_scene_begin(&scene);
    draw_icon(glyph, scale, x, y, face, ink);
    cv_tape_scene_end(&scene);
    cv_tape_capturing = 0;
    CHECK(!cv_tape_error);
    const unsigned start = y > (int)CV_ROWS ? (unsigned)y / CV_ROWS * CV_ROWS - CV_ROWS : 0;
    unsigned end = (unsigned)(y + 9 * scale + (int)CV_ROWS);
    if (end > 240) end = 240;

    for (unsigned row = start; row < end; row += CV_ROWS) {
        cv_window(240, 240, row, CV_ROWS, bg);
        draw_icon(glyph, scale, x, y, face, ink);
        for (int sy = (int)row; sy < (int)row + (int)CV_ROWS; ++sy) {
            for (int sx = 0; sx < 240; ++sx) {
                int dx = sx - x, dy = sy - y;
                uint16_t p = cv_px[(sy - row) * 240 + sx];
                if (dx < 0 || dx >= 9 * scale || dy < 0 || dy >= 9 * scale) {
                    CHECK(p == swap16(bg));
                } else {
                    unsigned mask = ui_pictogram_row(glyph, dy / scale);
                    if (mask & (1u << (8 - dx / scale))) CHECK(p == swap16(ink));
                    else if (square_glyph(glyph) || glyph == UI_G_NONE) CHECK(p == swap16(face));
                    /* PLAY's concave stair begins at atlas column 4, row 1.
                     * Its triangular edge touches the cell's lower left. */
                    if (glyph == UI_G_PLAY && dx / scale == 4 && dy / scale == 1) {
                        int toward_edge = dx % scale + scale - 1 - dy % scale;
                        uint16_t expected = toward_edge < scale - 1 ? ink :
                                            toward_edge == scale - 1 ? half_ink(face, ink) : face;
                        CHECK(p == swap16(expected));
                    }
                }
            }
        }
        memcpy(direct, cv_px, sizeof direct);
        cv_tape_replay(&scene, row, CV_ROWS);
        CHECK(!memcmp(direct, cv_px, sizeof direct));
    }
}

int main(int argc, char **argv)
{
    for (int theme = 0; theme < 2; ++theme) {
        palette_set(theme ? 5 : 1);
        if (argc == 1 || !strcmp(argv[1], "frame")) {
            check_frames(C_BLACK, C_WHITE, 13, 65, 27, 9);
            check_frames(C_BLACK, C_WHITE, -3, -1, 12, 4);
            check_frames(C_BLACK, C_WHITE, 234, 237, 9, 6);
            check_frames(C_BLACK, C_WHITE, 15, 15, 1, 8);
            check_frames(C_BLACK, C_WHITE, 15, 15, 8, 1);
        }
        if (argc == 1 || !strcmp(argv[1], "icon")) {
            for (int scale = 1; scale <= 3; ++scale) {
                for (int glyph = UI_G_NONE; glyph < UI_G_COUNT; ++glyph)
                    check_icon(glyph, scale, 17, 65, C_BLACK, SOUND_FACE, C_WHITE);
                check_icon(UI_G_CHECK, scale, -3, -2, C_BLACK, SOUND_FACE, C_WHITE);
                check_icon(UI_G_LOCK, scale, 234, 234, C_BLACK, SOUND_FACE, C_WHITE);
            }
        }
    }
    CHECK(!cv_tape_rejects);
    printf("PASS Open grid raster properties and command-tape parity (%u checks)\n", checks);
    return 0;
}
