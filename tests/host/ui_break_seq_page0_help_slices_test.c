/* BREAK SEQ page 0 help keeps the page's A/B SLICES in the empty cells beside
 * RATE, at the same offset from the RATE glyph as on the page: the help box
 * draws RATE 13 rows lower, so the slices move down with it. The SEL list's
 * footer draws the same box, so it shows them the same way on every row. */
#define SMC_UI_MAIN unused_smc_ui_main
#include "smc_ui_test.c"

static void paint(int help, int page, int light)
{
    setup(V_SEQ, PART_BRK);
    proj.set.palette = light ? 5 : 0;
    palette_set(proj.set.palette);
    *page_of(V_SEQ) = (uint8_t)page;
    build_pages();
    ui.help = (uint8_t)help;
    held_btn = ui.btn = help ? (1u << (help - 1)) : 0;
    ui.overlay = O_NONE;
    ui.touched = -1;
    ui.touch_until = 0;
    ui.msg_until = 0;
    memset(blit_hash, 0, sizeof blit_hash);
    memset(cv_tile_valid, 0, sizeof cv_tile_valid);
    ui_frame();
}
/* The SEL list over BREAK SEQ, one row selected. */
static void paint_list(int row, int light)
{
    setup(V_SEQ, PART_BRK);
    proj.set.palette = light ? 5 : 0;
    palette_set(proj.set.palette);
    *page_of(V_SEQ) = 0;
    build_pages();
    button_tap(B_SEL);
    CHECK(ui.overlay == O_LIST);
    ui.list_sel = (uint8_t)row;
    ui.list_top = (uint8_t)(row > 5 ? row - 5 : 0);
    ui.touched = -1;
    ui.touch_until = 0;
    ui.msg_until = 0;
    memset(blit_hash, 0, sizeof blit_hash);
    memset(cv_tile_valid, 0, sizeof cv_tile_valid);
    ui_frame();
}
static int rect_equal(const uint16_t *a, const uint16_t *b, int x0, int y0, int x1, int y1, int dy)
{
    for (int y = y0; y < y1; y++)
        for (int x = x0; x < x1; x++)
            if (a[y * 240 + x] != b[(y + dy) * 240 + x]) return 0;
    return 1;
}
/* First and last row holding RATE's tick ink (part colour) in column x0..x1. */
static void ink_rows(const uint16_t *p, int x0, int x1, uint16_t col, int *top, int *bot)
{
    *top = *bot = -1;
    for (int y = KNOB_Y; y < 216; y++)
        for (int x = x0; x < x1; x++)
            if (p[y * 240 + x] == swap16(col)) { if (*top < 0) *top = y; *bot = y; break; }
}
/* Antialiased FONT_T is not a flat C_GRAY. Ink is any pixel not the cell's
 * most common colour. */
static int rect_ink(const uint16_t *p, int x0, int y0, int x1, int y1)
{
    uint16_t seen[64]; int cnt[64]; int nseen = 0, best = 0, ink = 0;
    for (int y = y0; y < y1; y++)
        for (int x = x0; x < x1; x++) {
            uint16_t v = p[y * 240 + x];
            int i;
            for (i = 0; i < nseen; i++) if (seen[i] == v) break;
            if (i == nseen) { if (nseen == 64) continue; seen[nseen] = v; cnt[nseen] = 0; nseen++; }
            cnt[i]++;
            if (cnt[i] > cnt[best]) best = i;
        }
    for (int y = y0; y < y1; y++)
        for (int x = x0; x < x1; x++)
            if (p[y * 240 + x] != seen[best]) ink++;
    return ink;
}
int main(void)
{
    static uint16_t pagefb[240 * 240];
    const int ay0 = 183, ay1 = 191, ax0 = 65, ax1 = 115, bx0 = 125, bx1 = 175;
    for (int light = 0; light < 2; light++) {
        int page_top, page_bot;
        paint(0, 0, light);
        memcpy(pagefb, fb, sizeof pagefb);
        CHECK(rect_ink(pagefb, ax0, ay0, ax1, ay1) > 20);
        CHECK(rect_ink(pagefb, bx0, ay0, bx1, ay1) > 20);
        ink_rows(pagefb, 12, 50, part_col(), &page_top, &page_bot);
        CHECK(page_top > KNOB_Y && page_bot > page_top);
        for (int help = 1; help <= NB; help++) {
            int top, bot;
            paint(help, 0, light);
            ink_rows(fb, 12, 50, part_col(), &top, &bot);
            /* the same RATE glyph, and the slices at the same offset from it */
            CHECK(top - page_top == BREAK_HELP_DY && bot - page_bot == BREAK_HELP_DY);
            CHECK(rect_equal(pagefb, fb, ax0, ay0, ax1, ay1, BREAK_HELP_DY));
            CHECK(rect_equal(pagefb, fb, bx0, ay0, bx1, ay1, BREAK_HELP_DY));
            /* nothing left at the page's y, between RATE's label and glyph */
            CHECK(rect_ink(fb, ax0, ay0, ax1, ay1) == 0);
            CHECK(rect_ink(fb, bx0, ay0, bx1, ay1) == 0);
        }
        /* The SEL list footer: the same words, face, x and offset from RATE
         * as the page and the helps, on every selectable row. */
        {
            int rows = 0, n;
            paint_list(0, light);
            n = ui.list_n;
            CHECK(n > 1);
            for (int row = 0; row < n; row++) {
                int top, bot;
                if (list_skip(row)) continue;
                paint_list(row, light);
                rows++;
                ink_rows(fb, 12, 50, part_col(), &top, &bot);
                CHECK(top - page_top == BREAK_HELP_DY && bot - page_bot == BREAK_HELP_DY);
                CHECK(rect_equal(pagefb, fb, ax0, ay0, ax1, ay1, BREAK_HELP_DY));
                CHECK(rect_equal(pagefb, fb, bx0, ay0, bx1, ay1, BREAK_HELP_DY));
                CHECK(rect_ink(fb, ax0, ay0 + BREAK_HELP_DY, ax1, ay1 + BREAK_HELP_DY) > 20);
                CHECK(rect_ink(fb, bx0, ay0 + BREAK_HELP_DY, bx1, ay1 + BREAK_HELP_DY) > 20);
                CHECK(rect_ink(fb, ax0, ay0, ax1, ay1) == 0);
                CHECK(rect_ink(fb, bx0, ay0, bx1, ay1) == 0);
            }
            CHECK(rows > 1);
        }
        /* GROOVE help must not gain this page's A/B SLICES. Its own box stays
         * the four GROOVE knobs (checked on pixels against the page's look). */
        paint(1, 1, light);
        CHECK(!rect_equal(pagefb, fb, ax0, ay0, ax1, ay1, BREAK_HELP_DY));
        CHECK(!rect_equal(pagefb, fb, bx0, ay0, bx1, ay1, BREAK_HELP_DY));
    }
    printf("BREAK SEQ page 0 help A/B SLICES: %u checks PASS\n", checks);
    return 0;
}
