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
    switch (glyph) {
    case UI_G_PATTERN:
    case UI_G_STOP:
    case UI_G_MIX:
    case UI_G_SONG:
    case UI_G_LIST:
    case UI_G_SELECT:
    case UI_G_FADER:
    case UI_G_KEY:
    case UI_G_TARGET:
    case UI_G_FX_GATE8:
    case UI_G_FX_GATE16:
    case UI_G_FX_TRANCE:
    case UI_G_FX_STUTTER:
    case UI_G_FX_SHUFFLE:
        return 1;
    default:
        return 0;
    }
}

#define ALTERNATE_FACE RGB(75,109,173)
static void draw_icon(int glyph, int scale, int x, int y, uint16_t face, uint16_t ink)
{
    cv_rect(x, y, 9 * scale, 9 * scale, face);
    cv_rect(x + 5 * scale, y, 4 * scale, 9 * scale, ALTERNATE_FACE);
    ui_pictogram(x, y, glyph, scale, ink);
}

static void check_icon(int glyph, int scale, int x, int y, int offset,
                       uint16_t bg, uint16_t face, uint16_t ink)
{
    cv_tape_scene scene;
    cv_begin(240, 240, bg);
    cv_band(offset, 240 - offset);
    cv_tape_scene_begin(&scene);
    draw_icon(glyph, scale, x, y, face, ink);
    cv_tape_scene_end(&scene);
    cv_tape_capturing = 0;
    CHECK(!cv_tape_error);
    const int absolute_y = y + offset;
    const unsigned start = absolute_y > (int)CV_ROWS ? (unsigned)absolute_y / CV_ROWS * CV_ROWS - CV_ROWS : 0;
    unsigned end = (unsigned)(absolute_y + 9 * scale + (int)CV_ROWS);
    if (end > 240) end = 240;

    for (unsigned row = start; row < end; row += CV_ROWS) {
        cv_window(240, 240, row, CV_ROWS, bg);
        cv_band(offset, 240 - offset);
        draw_icon(glyph, scale, x, y, face, ink);
        for (int sy = (int)row; sy < (int)row + (int)CV_ROWS; ++sy) {
            for (int sx = 0; sx < 240; ++sx) {
                int dx = sx - x, dy = sy - absolute_y;
                uint16_t p = cv_px[(sy - row) * 240 + sx];
                if (dx < 0 || dx >= 9 * scale || dy < 0 || dy >= 9 * scale) {
                    CHECK(p == swap16(bg));
                } else {
                    int column = dx / scale, atlas_row = dy / scale;
                    uint16_t surface = column < 5 ? face : ALTERNATE_FACE;
                    unsigned mask = ui_pictogram_row(glyph, atlas_row);
                    if (mask & (1u << (8 - column))) CHECK(p == swap16(ink));
                    else if (square_glyph(glyph) || glyph == UI_G_NONE) CHECK(p == swap16(surface));
                    /* Measure both PLAY slopes and the mirrored CHECK slope.
                     * The latter two sit over the alternate surface color. */
                    int sub_x = dx % scale, sub_y = dy % scale;
                    int toward_edge = -1;
                    if (glyph == UI_G_PLAY && column == 4 && atlas_row == 1)
                        toward_edge = sub_x + scale - 1 - sub_y;
                    if (glyph == UI_G_PLAY && column == 5 && atlas_row == 6)
                        toward_edge = sub_x + sub_y;
                    if (glyph == UI_G_CHECK && column == 7 && atlas_row == 1)
                        toward_edge = 2 * (scale - 1) - sub_x - sub_y;
                    if (toward_edge >= 0) {
                        uint16_t expected = toward_edge < scale - 1 ? ink :
                                            toward_edge == scale - 1 ? half_ink(surface, ink) : surface;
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

/* RGB565 with coverage in sixteenths, for the trace pixel oracle. */
static uint16_t covered_ink(uint16_t bg, uint16_t ink, unsigned coverage)
{
    unsigned r = ((bg >> 11) * (16 - coverage) + (ink >> 11) * coverage) / 16;
    unsigned g = (((bg >> 5) & 63) * (16 - coverage) + ((ink >> 5) & 63) * coverage) / 16;
    unsigned b = ((bg & 31) * (16 - coverage) + (ink & 31) * coverage) / 16;
    return (uint16_t)(r << 11 | g << 5 | b);
}

/* The hand-derived coverage is in sixteenths, indexed by row then sample. */
static void check_trace(uint16_t bg, uint16_t ink, int x, int y, int offset, int height,
                        const int16_t *points, unsigned count, const uint8_t *coverage,
                        unsigned rows)
{
    cv_tape_scene scene;
    cv_begin(240, 240, bg);
    cv_band(offset, height);
    cv_tape_scene_begin(&scene);
    cv_trace(x, points, count, ink);
    cv_tape_scene_end(&scene);
    cv_tape_capturing = 0;
    CHECK(!cv_tape_error);
    CHECK((unsigned)(scene.end - scene.begin) == sizeof(cv_tape_record) + (3 + count) * sizeof *points);

    for (unsigned row = 0; row < 240; row += CV_ROWS) {
        cv_window(240, 240, row, CV_ROWS, bg);
        cv_band(offset, height);
        cv_trace(x, points, count, ink);
        for (int sy = (int)row; sy < (int)row + (int)CV_ROWS; ++sy) {
            for (int sx = 0; sx < 240; ++sx) {
                unsigned dy = (unsigned)(sy - offset - y), dx = (unsigned)(sx - x);
                unsigned a = dy < rows && dx < count && sy >= offset && sy < offset + height
                             ? coverage[dy * count + dx] : 0;
                uint16_t col = a && (points[dx] & 1) ? SOUND_INK : ink;
                CHECK(cv_px[(sy - row) * 240 + sx] == swap16(covered_ink(bg, col, a)));
            }
        }
        memcpy(direct, cv_px, sizeof direct);
        cv_tape_replay(&scene, row, CV_ROWS);
        CHECK(!memcmp(direct, cv_px, sizeof direct));
    }
}

static void check_traces(uint16_t bg, uint16_t ink)
{
    const int16_t axis[] = { 11*32, 11*32, 11*32 };
    const uint8_t axis_coverage[] = { 16, 16, 16 };
    check_trace(bg, ink, 20, 11, 0, 240, axis, 3, axis_coverage, 1);

    const int16_t shallow[] = { 11*32, (11*32+16)|1, 12*32 };
    const uint8_t shallow_coverage[] = { 16, 12, 4, 4, 12, 16 };
    check_trace(bg, ink, 20, 11, 0, 240, shallow, 3, shallow_coverage, 2);

    const int16_t half_step[] = { 11*32, 11*32+2, 11*32 };
    const uint8_t half_step_coverage[] = { 16, 16, 16, 1, 1, 1 };
    check_trace(bg, ink, 20, 11, 0, 240, half_step, 3, half_step_coverage, 2);

    const int16_t turn[] = { 11*32, 17*32, 11*32 };
    const uint8_t turn_coverage[] = {
        16, 0, 16,
        16, 0, 16,
        16, 0, 16,
        16, 16, 16,
        0, 16, 0,
        0, 16, 0,
        0, 16, 0,
    };
    check_trace(bg, ink, -1, 11, 0, 240, turn, 3, turn_coverage, 7);

    /* The span extends outside its band. The band edges share strip rows with it. */
    const int16_t clipped[] = { -32, 3*32, -32 };
    const uint8_t clipped_coverage[] = {
        16, 0, 16,
        16, 0, 16,
        16, 16, 16,
        0, 16, 0,
        0, 16, 0,
    };
    check_trace(bg, ink, 238, -1, 11, 3, clipped, 3, clipped_coverage, 5);
}

/* A falling wobble ramp begins at row -1 within this logical band. The
 * next sample is 1 5/8 pixels below the glyph origin, so its midpoint
 * leaves five sixteenths of ink in the first visible row. */
static void check_original_wave(uint16_t bg, uint16_t ink)
{
    enum { X = 20, Y = -2, CLIP_TOP = 11, CLIP_HEIGHT = 15 };
    ui_original_wave_cache wave = {0};
    ui_original_curve(&wave, 2, 1, 0, 1);
    cv_tape_scene scene;
    cv_begin(240, 240, bg);
    cv_band(CLIP_TOP, CLIP_HEIGHT);
    cv_tape_scene_begin(&scene);
    draw_original_wave(X + 14, Y, &wave, 2, ink, bg);
    cv_tape_scene_end(&scene);
    cv_tape_capturing = 0;
    CHECK(!cv_tape_error);

    for (unsigned row = 6; row < 30; row += CV_ROWS) {
        cv_window(240, 240, row, CV_ROWS, bg);
        cv_band(CLIP_TOP, CLIP_HEIGHT);
        draw_original_wave(X + 14, Y, &wave, 2, ink, bg);
        if (row == 6)
            CHECK(cv_px[(CLIP_TOP - row) * 240 + X] == swap16(covered_ink(bg, ink, 5)));
        if (row == 18)
            CHECK(cv_px[X] == swap16(blend(bg, ink, 3))); /* row 9 is the DC guide */
        memcpy(direct, cv_px, sizeof direct);
        cv_tape_replay(&scene, row, CV_ROWS);
        CHECK(!memcmp(direct, cv_px, sizeof direct));
    }
}

/* Repeated envelope knots and a zero-length final attack segment must not
 * change the coverage of a path. Check the actual RGB565 canvas and replay,
 * with a clipped band and with the ordinary full-height band. */
static void check_poly_knots(uint16_t bg, uint16_t ink, int offset, int height)
{
    const float path[] = {3.25f,4.5f,16.25f,10.5f,28.5f,25.25f};
    const float repeated[] = {3.25f,4.5f,3.25f,4.5f,16.25f,10.5f,
        16.25f,10.5f,16.25f,10.5f,28.5f,25.25f,28.5f,25.25f};
    const float dot[] = {16.25f,10.5f,16.25f,10.5f};
    const float dots[] = {16.25f,10.5f,16.25f,10.5f,16.25f,10.5f,16.25f,10.5f};
    for (int collapsed=0; collapsed<2; ++collapsed) {
        const float *a=collapsed?dot:path, *b=collapsed?dots:repeated;
        int na=collapsed?2:3, nb=collapsed?4:7;
        cv_tape_scene scene;
        cv_begin(240,240,bg);
        cv_band(offset,height);
        cv_tape_scene_begin(&scene);
        cv_rect(16,0,224,height,ALTERNATE_FACE);
        cv_poly_aa(b,nb,ink);
        cv_tape_scene_end(&scene);
        cv_tape_capturing=0;
        CHECK(!cv_tape_error);
        for (unsigned row=0; row<240; row+=CV_ROWS) {
            cv_window(240,240,row,CV_ROWS,bg);
            cv_band(offset,height);
            cv_rect(16,0,224,height,ALTERNATE_FACE);
            cv_poly_aa(a,na,ink);
            memcpy(direct,cv_px,sizeof direct);
            cv_poly_aa(a,0,ink);
            cv_poly_aa(a,1,ink);
            CHECK(!memcmp(direct,cv_px,sizeof direct));
            cv_window(240,240,row,CV_ROWS,bg);
            cv_band(offset,height);
            cv_rect(16,0,224,height,ALTERNATE_FACE);
            cv_poly_aa(b,nb,ink);
            CHECK(!memcmp(direct,cv_px,sizeof direct));
            cv_tape_replay(&scene,row,CV_ROWS);
            CHECK(!memcmp(direct,cv_px,sizeof direct));
        }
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
        if (argc == 1 || !strcmp(argv[1], "trace"))
            check_traces(SOUND_FACE, C_AMB);
        if (argc == 1 || !strcmp(argv[1], "poly")) {
            check_poly_knots(SOUND_FACE, C_AMB, 0, 240);
            check_poly_knots(SOUND_FACE, C_AMB, 69, 15);
        }
        if (argc == 1 || !strcmp(argv[1], "wave"))
            check_original_wave(SOUND_FACE, C_AMB);
        if (argc == 1 || !strcmp(argv[1], "icon")) {
            for (int scale = 1; scale <= 3; ++scale) {
                for (int glyph = UI_G_NONE; glyph < UI_G_COUNT; ++glyph)
                    check_icon(glyph, scale, 17, 65, 0, C_BLACK, SOUND_FACE, C_WHITE);
                check_icon(UI_G_CHECK, scale, -3, -2, 0, C_BLACK, SOUND_FACE, C_WHITE);
                check_icon(UI_G_LOCK, scale, 234, 234, 0, C_BLACK, SOUND_FACE, C_WHITE);
                check_icon(UI_G_PLAY, scale, 17, 2, 69, C_BLACK, SOUND_FACE, C_WHITE);
                check_icon(UI_G_CHECK, scale, 190, 2, 69, C_BLACK, SOUND_FACE, C_WHITE);
            }
        }
    }
    CHECK(!cv_tape_rejects);
    printf("PASS Open grid raster properties and command-tape parity (%u checks)\n", checks);
    return 0;
}
