/* A knob's readout box leaves no page glyph sliced around it: the bottom band
 * is cleared full width from the first page row the top band does not reach
 * (on the 303's, from its caption line under the roll; on a drum MIX page,
 * from the box's top, under the fader bank), the rows above that
 * stay as the page drew them, and the top band is not touched. A page panel
 * the clear cuts off above the box (HOME's PATTERNS, BREAK GEN's slices) is
 * closed with a rounded foot, like the page's own panel (HOME's keeps the page's
 * 2 px margin round its last 808 cell; the drum MIX fader panel closes at the
 * box's top, and a selected strip's highlight follows that arc). HOME LIVE STEPS
 * keeps its BREAK pill whole behind the box. The HOME FILTER value is drawn in
 * the big value face like every other boxed value. */
#define SMC_UI_MAIN unused_smc_ui_main
#include "smc_ui_test.c"

static void paint(int view, int part, int page, int knob, int light, int live, int sel)
{
    setup(view, part);
    proj.set.palette = light ? 5 : 0;
    palette_set(proj.set.palette);
    *page_of(view) = (uint8_t)page;
    ui.home_live = (uint8_t)live;
    build_pages();
    if (sel >= 0) {
        int kit = view == V_MIX ? drum_mix_page() : part;
        if (kit >= 0) ui.sel[kit] = (uint8_t)sel;
    }
    ui.help = 0;
    ui.overlay = O_NONE;
    ui.msg_until = 0;
    ui.touched = -1;
    ui.touch_until = 0;
    if (knob >= 0) {
        ui.touched = (int8_t)knob;
        ui.touch_view = ui.view;
        ui.touch_part = ui.part;
        ui.touch_page = (uint8_t)cur_page();
        ui.touch_until = plat_ms() + 5000;
    }
    memset(blit_hash, 0, sizeof blit_hash);
    memset(cv_tile_valid, 0, sizeof cv_tile_valid);
    ui_frame();
}
/* topmost row of exactly-white value ink in x0..x1 of the box, or -1 */
static int white_top(int x0, int x1)
{
    for (int y = MAIN_Y + BAND_H + 16; y < MAIN_Y + BAND_H + 62; y++)
        for (int x = x0; x < x1; x++)
            if (fb[y * 240 + x] == swap16(C_WHITE)) return y;
    return -1;
}
typedef struct { int view, part, page, knob; const char *name;
                 int foot, xl, w;      /* closed panel: last row, left x, width (0: none) */
                 int label;            /* a covered note name must leave no first letter */
                 int live;             /* HOME LIVE STEPS */
                 int margin;           /* HOME: the page's face margin round the last 808 cell */
                 int adjacent;         /* the foot's row touches the box's top */
               } rc_t;
int main(void)
{
    static uint16_t pagefb[240 * 240];
    const int band1 = MAIN_Y + BAND_H, bx0 = 8, bx1 = 232, by0 = band1 + 14, by1 = band1 + 64;
    static const rc_t C[] = {
        {V_FX, PART_909, 0, 0, "FX"}, {V_FX, PART_909, 0, 1, "FX k2"},
        {V_HOME, PART_909, 0, 4, "HOME tempo", MAIN_Y + BAND_H + 4, 3, 234, 0, 0, 1},
        {V_HOME, PART_909, 0, 0, "HOME k1", MAIN_Y + BAND_H + 4, 3, 234, 0, 0, 1},
        {V_HOME, PART_909, 0, 2, "HOME filter", MAIN_Y + BAND_H + 4, 3, 234, 0, 0, 1},
        {V_HOME, PART_909, 0, 0, "LIVE k1", 0, 0, 0, 0, 1}, {V_HOME, PART_909, 0, 2, "LIVE filter", 0, 0, 0, 0, 1},
        {V_HOME, PART_909, 0, 4, "LIVE tempo", 0, 0, 0, 0, 1},
        {V_SONG, PART_909, 0, 0, "SONG"},
        {V_SEQ, PART_909, 0, 0, "909 SEQ"}, {V_SEQ, PART_808, 0, 0, "808 SEQ"},
        {V_GEN, PART_303A, 0, 1, "BASS A GEN", 0, 0, 0, 1},
        {V_SEQ, PART_303A, 0, 1, "BASS A SEQ", 0, 0, 0, 1},
        {V_GEN, PART_303B, 0, 1, "BASS B GEN", 0, 0, 0, 1},
        {V_SEQ, PART_303B, 0, 1, "BASS B SEQ", 0, 0, 0, 1},
        {V_GEN, PART_BRK, 0, 0, "BREAK GEN", MAIN_Y + BAND_H + 5, 3, 234},
        {V_MIX, PART_909, 0, 2, "MIX strips"},
        {V_MIX, PART_909, 1, 2, "909 MIX", MAIN_Y + BAND_H + 13, 4, 232, 0, 0, 0, 1},
        {V_MIX, PART_909, 2, 2, "808 MIX", MAIN_Y + BAND_H + 13, 4, 232, 0, 0, 0, 1},
        {V_MIX, PART_909, 3, 2, "MASTER"},
        {V_MIX, PART_909, 4, 2, "WAVE"}, {V_MIX, PART_909, 0, 4, "MIX tempo"},
#if X0X_UI_PERF
        {V_PERF, PART_909, 0, 0, "PERF"},
#endif
    };
    for (int light = 0; light < 2; light++)
        for (unsigned c = 0; c < sizeof C / sizeof C[0]; c++) {
            const rc_t *k = &C[c];
            paint(k->view, k->part, k->page, -1, light, k->live, -1);
            memcpy(pagefb, fb, sizeof pagefb);
            paint(k->view, k->part, k->page, k->knob, light, k->live, -1);
            int clear = readout_clear_y(), changed = 0, sliver = 0;
            uint16_t bg = fb[(band1 + BAND_H - 1) * 240 + 1];
            const int yb = k->foot, xl = k->xl, xr = k->xl + k->w - 1;
            CHECK(clear >= 0 && clear < BAND_H);
            /* the box is up (its frame differs from the page) */
            for (int x = bx0; x < bx1; x++) changed += fb[by0 * 240 + x] != pagefb[by0 * 240 + x];
            CHECK(changed > 100);
            /* top band, and the bottom band's rows above the clear: the page's
             * (the 303 roll stays round the box down to its caption line) */
            for (int y = MAIN_Y; y < band1 + clear; y++)
                for (int x = 0; x < 240; x++) {
                    /* the panel's foot: its two bottom corners and its bottom row are new */
                    if (yb && y > yb - 8 && y <= yb && (x < xl + 8 || x > xr - 8 || y == yb)) continue;
                    if (k->label && x < bx0 && y >= by0 && y < by1) continue;
                    /* LIVE STEPS: the BREAK pill's range line the box would cut through is not drawn */
                    if (k->live && x >= 8 && x < 70 && y >= band1 + 6 && y < band1 + 16) continue;
                    if ((x < bx0 || x >= bx1 || y < by0 || y >= by1) &&
                        fb[y * 240 + x] != pagefb[y * 240 + x]) { sliver++; break; }
                }
            /* below: nothing of the page around the box */
            for (int y = band1 + clear; y < band1 + BAND_H; y++)
                for (int x = 0; x < 240; x++)
                    if ((x < bx0 || x >= bx1 || y < by0 || y >= by1) && fb[y * 240 + x] != bg) { sliver++; break; }
            if (sliver) printf("  %s %s: %d rows off\n", k->name, light ? "light" : "dark", sliver);
            CHECK(sliver == 0);
            if (k->label)       /* a note name the box covers leaves no first letter beside it */
                for (int y = by0; y < by1; y++)
                    for (int x = 0; x < bx0; x++) CHECK(fb[y * 240 + x] == bg);
            if (k->live) {
                /* the BREAK pill runs on whole behind the box (its rounded end is the page's), and
                 * its range line is not left half drawn: only the pill's face is in that rect */
                uint16_t face = fb[(band1 + 11) * 240 + 75];
                for (int y = band1 + 8; y < band1 + 14; y++)
                    for (int x = 8; x < 70; x++) CHECK(fb[y * 240 + x] == face);
                for (int y = band1; y < band1 + 19; y++)
                    for (int x = 3; x < 8; x++) CHECK(fb[y * 240 + x] == pagefb[y * 240 + x]);
                CHECK(fb[(band1 + 19) * 240 + 4] == bg);
                CHECK(fb[(band1 - 3) * 240 + 120] == pagefb[(band1 - 3) * 240 + 120]);   /* the BREAK pill's top border row stays */
            }
            if (yb) {
                /* the panel above the box closes like the page's own: a bottom row, rounded
                 * corners, then the background; its rows stay whole above (checked above) */
                CHECK(fb[yb * 240 + 120] != bg && fb[yb * 240 + 119] != bg);
                CHECK(fb[yb * 240 + xl] == bg && fb[yb * 240 + xr] == bg);               /* round, not square */
                CHECK(fb[(yb - 8) * 240 + xl] != bg && fb[(yb - 8) * 240 + xr] != bg);   /* the sides run down to it */
                CHECK(fb[(yb + 1) * 240 + xl + 1] == bg && fb[(yb + 1) * 240 + xr - 1] == bg);
                if (!k->adjacent) CHECK(fb[(yb + 1) * 240 + 120] == bg);
                int first = 0;
                while (first < 20 && fb[yb * 240 + xl + first] == bg) first++;
                if (!(first >= 4 && first <= 12)) printf("  %s %s: first %d\n", k->name, light ? "light" : "dark", first);
                CHECK(first >= 4 && first <= 12);                                   /* the page's own corner is r8 */
                for (int x = 0; x < 240; x++)                                       /* nothing between it and the box */
                    for (int y = yb + 1; y < by0; y++) CHECK(fb[y * 240 + x] == bg);
            }
            if (k->adjacent && k->w) {
                /* the selected strip's highlight (and the unselected face) follow
                 * the foot's arc: fully inside the curve, the page's pixels stay */
                for (int j = 0; j < UI_PANEL_RADIUS; j++)
                    for (int i = 0; i < UI_PANEL_RADIUS; i++) {
                        uint32_t a = corner_coverage(CORNER_OFF[UI_PANEL_RADIUS]
                                                     + (uint32_t)(j * UI_PANEL_RADIUS + i));
                        int y = yb - j, xL = xl + i, xR = xr - i;
                        if (a == 16u) {
                            CHECK(fb[y * 240 + xL] == pagefb[y * 240 + xL]);
                            CHECK(fb[y * 240 + xR] == pagefb[y * 240 + xR]);
                        } else if (a == 0) {
                            CHECK(fb[y * 240 + xL] == bg && fb[y * 240 + xR] == bg);
                        }
                    }
            }
            if (k->margin) {
                /* the page's 2 px face margin round the 16th 808 cell's last corner stays */
                for (int y = 76; y <= 89; y++)
                    for (int x = 225; x <= 235; x++) {
                        if (fb[y * 240 + x] != pagefb[y * 240 + x]) printf("  %s %s: margin px %d,%d %04x vs page %04x\n", k->name, light ? "light" : "dark", x, y, fb[y * 240 + x], pagefb[y * 240 + x]);
                        CHECK(fb[y * 240 + x] == pagefb[y * 240 + x]);
                    }
            }
        }
    /* drum MIX, last voice selected: the right corner keeps the highlight along the arc */
    {
        const int yb = MAIN_Y + BAND_H + 13, xl = 4, xr = 4 + 232 - 1;
        for (int light = 0; light < 2; light++)
            for (int page = 1; page <= 2; page++) {
                uint16_t pagefb2[240 * 240];
                paint(V_MIX, PART_909, page, -1, light, 0, NDRUM - 1);
                memcpy(pagefb2, fb, sizeof pagefb2);
                paint(V_MIX, PART_909, page, 2, light, 0, NDRUM - 1);
                for (int j = 0; j < UI_PANEL_RADIUS; j++)
                    for (int i = 0; i < UI_PANEL_RADIUS; i++) {
                        uint32_t a = corner_coverage(CORNER_OFF[UI_PANEL_RADIUS]
                                                     + (uint32_t)(j * UI_PANEL_RADIUS + i));
                        int y = yb - j, xR = xr - i;
                        if (a == 16u) CHECK(fb[y * 240 + xR] == pagefb2[y * 240 + xR]);
                        else if (a == 0) CHECK(fb[y * 240 + xR] == fb[(MAIN_Y + 2 * BAND_H - 1) * 240 + 1]);
                    }
            }
    }
    /* HOME FILTER "OFF" is the big value, as PUMP's number is, and as the page draws it */
    for (int light = 0; light < 2; light++) {
        int top_pump, top_filter;
        paint(V_HOME, PART_909, 0, 3, light, 0, -1);
        top_pump = white_top(100, 226);
        paint(V_HOME, PART_909, 0, 2, light, 0, -1);
        top_filter = white_top(100, 226);
        CHECK(top_pump > 0 && top_filter > 0);
        CHECK(top_filter == top_pump);
        paint(V_HOME, PART_909, 0, 2, light, 1, -1);
        CHECK(white_top(100, 226) == top_pump);
    }
    printf("readout clear: %u checks PASS\n", checks);
    return 0;
}
