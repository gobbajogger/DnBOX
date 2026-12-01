/* BREAK SEQ page 0 help keeps the page's A/B SLICES in the empty cells beside RATE. */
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
static int rect_equal(const uint16_t *a, const uint16_t *b, int x0, int y0, int x1, int y1)
{
    for (int y = y0; y < y1; y++)
        for (int x = x0; x < x1; x++)
            if (a[y * 240 + x] != b[y * 240 + x]) return 0;
    return 1;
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
        paint(0, 0, light);
        memcpy(pagefb, fb, sizeof pagefb);
        CHECK(rect_ink(pagefb, ax0, ay0, ax1, ay1) > 20);
        CHECK(rect_ink(pagefb, bx0, ay0, bx1, ay1) > 20);
        for (int help = 1; help <= NB; help++) {
            paint(help, 0, light);
            CHECK(rect_equal(pagefb, fb, ax0, ay0, ax1, ay1));
            CHECK(rect_equal(pagefb, fb, bx0, ay0, bx1, ay1));
        }
        /* GROOVE help must not gain this page's A/B SLICES. Its own box stays
         * the four GROOVE knobs (checked on pixels against the page's look). */
        paint(1, 1, light);
        CHECK(!rect_equal(pagefb, fb, ax0, ay0, ax1, ay1));
        CHECK(!rect_equal(pagefb, fb, bx0, ay0, bx1, ay1));
    }
    printf("BREAK SEQ page 0 help A/B SLICES: %u checks PASS\n", checks);
    return 0;
}
