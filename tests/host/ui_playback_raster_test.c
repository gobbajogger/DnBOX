/* SPDX-License-Identifier: GPL-3.0-only */
/* Counts the rows submitted to the six-row production rasterizer. DMA and
 * panel pixels come from the existing full-app SMK host. */
static unsigned raster_rows;
static int key_during_lower_band;
#define SMC_UI_MAIN unused_smc_fixture
/* The shared fixture's legacy drum-title check also compiles in this TU. */
#define cv_commit_rect(region, x, y) cv_tape_commit_whole_main()
#include "smc_ui_test.c"
#undef cv_commit_rect

static void unchanged_frame(void)
{
    setup(V_PART, PART_909);
    ui_frame();
    raster_rows = 0;
    uint32_t old_blits = blits;
    ui_frame();
    printf("stable 909 panel: %u raster rows, %u LCD writes\n", raster_rows, blits-old_blits);
    CHECK(blits == old_blits);
    CHECK(raster_rows == 0);
}


static void start_panel(int view, int part)
{
    load_force = 0; /* Keep host execution speed out of the simulated DSP guard. */
    setup(view, part);
    audio_due_ms = now_ms;
    ui_due = now_ms;
    seq_start(&seq);
    run_ms(650);
    CHECK(seq.playing);
    CHECK(!smc_ui_active());
}

static void playback_panel(int view, int part)
{
    start_panel(view, part);
    const unsigned start_frame = ui.frame;
    const uint64_t old_pixels = blit_px;
    const unsigned old_rejects = cv_tape_rejects;
    raster_rows = 0;
    run_ms(1600);
    const unsigned frames = ui.frame - start_frame;
    printf("playing view %d part %d: %u frames, %u raster rows, %llu LCD pixels\n",
           view, part, frames, raster_rows, (unsigned long long)(blit_px - old_pixels));
    CHECK(frames == 100);
    CHECK(cv_tape_rejects == old_rejects);
    CHECK(blit_px > old_pixels);
    /* Allow half the screen per frame. The original playback renderer
     * rebuilt 176–278 rows/frame on these routes, including unchanged areas. */
    CHECK(raster_rows < frames * 120);
}

static uint16_t obscured_ink;

static void header_scene(const char *label, unsigned marker, uint16_t bg, uint8_t scratch)
{
    /* The tape shares storage with pixel DMA. Its empty bytes can contain
     * anything, including immediately after a zero-terminated label. */
    lcd_sync();
    memset(cv_tape_words, scratch, sizeof cv_tape_words);
    cv_begin(240, HDR_H, bg);
    /* Both the fallback font and FONT_S extend past this clip edge.
     * Changing fonts changes the pixels with identical text record bounds. */
    cv_text(26, 10, &FONT_S, label, 0xeffe);
    cv_rect(220, 5, 3, 3, obscured_ink);
    cv_rect(220, 5, 3, 3, 0x326a);
    arc(12, 9, 8, .5f, 0x4a69, 0x7c37, 0);
    cv_rect(marker, 18, 1, 1, 0x7bef);
    cv_commit_header();
}

static void header_changes(void)
{
    const uint16_t bg = 0x1042;
    palette_set(0);
    gfx_xdata_ok = 1;
    blit_hash[0] = 0;
    header_scene("BD", 200, bg, 0x39);
    uint64_t old_pixels = blit_px;
    raster_rows = 0;
    header_scene("BD", 200, bg, 0xc5);
    CHECK(blit_px == old_pixels);
    CHECK(raster_rows == 0);

    obscured_ink ^= 0xabcd;
    header_scene("BD", 200, bg, 0xc5);
    CHECK(blit_px == old_pixels); /* Different commands with identical final pixels. */

    header_scene("BD", 201, bg, 0x17);
    CHECK(fb[18*240+200] == swap16(bg));
    CHECK(fb[18*240+201] == swap16(0x7bef));
    /* A single 16x4 edge tile contains the moving pixel. Its neighbors and
     * the remainder of the strip must still be suppressed by the pixel hashes. */
    CHECK(blit_px - old_pixels == 16u * 4u);

    memcpy(before_fb, fb, sizeof fb);
    header_scene("BASS DRUM", 201, bg, 0x17);
    CHECK(memcmp(before_fb, fb, HDR_H*240*sizeof *fb));
    memcpy(before_fb, fb, sizeof fb);
    palette_set(5);
    header_scene("BASS DRUM", 201, bg, 0x17);
    CHECK(memcmp(before_fb, fb, HDR_H*240*sizeof *fb));
#ifdef FONT_XDATA_LEN
    memcpy(before_fb, fb, sizeof fb);
    gfx_xdata_ok = 0;
    header_scene("BASS DRUM", 201, bg, 0x17);
    CHECK(memcmp(before_fb, fb, HDR_H*240*sizeof *fb));
#endif
    memcpy(before_fb, fb, sizeof fb);
    memset(fb, 0, HDR_H*240*sizeof *fb);
    cv_tile_valid[0] = 0;
    old_pixels = blit_px;
    header_scene("BASS DRUM", 201, bg, 0x22);
    CHECK(!memcmp(before_fb, fb, HDR_H*240*sizeof *fb));
    CHECK(blit_px - old_pixels == HDR_H * 240u);
    header_scene("BASS DRUM", 201, 0x3186, 0x22);
    CHECK(fb[19*240+239] == swap16(0x3186)); /* Only the clear color changed. */
    gfx_xdata_ok = 1;
    palette_set(0);
}

static void popup_restores_panel(void)
{
    setup(V_PART, PART_909);
    memcpy(before_fb, fb, sizeof fb);
    fader(0, 0);
    ui_frame();
    CHECK(smc_ui_active());
    CHECK(memcmp(before_fb+KNOB_Y*240, fb+KNOB_Y*240, KNOB_H*240*sizeof *fb));
    ui_frame();
    raster_rows = 0;
    const uint32_t old_blits = blits;
    ui_frame();
    printf("stable SMC popup: %u raster rows, %u LCD writes\n", raster_rows, blits-old_blits);
    CHECK(smc_ui_active());
    CHECK(blits == old_blits);
    CHECK(raster_rows == 0);
    expire();
    memcpy(active_fb, fb, sizeof fb);
    memset(fb, 0, sizeof fb);
    memset(blit_hash, 0, sizeof blit_hash);
    ui_frame();
    CHECK(!memcmp(active_fb, fb, sizeof fb));
}

/* A keyboard edge can dismiss the controller popup partway through its
 * lower band. The remaining LCD sends must preserve that invalidation. */
static void input_during_repaint(void)
{
    setup(V_PART, PART_909);
    fader(0, 0);
    CHECK(smc_ui_active());
    key_during_lower_band = 1;
    ui_frame();
    CHECK(!key_during_lower_band);
    CHECK(!smc_ui_active());
    CHECK(!blit_hash[1]);
    const uint64_t old_pixels = blit_px;
    ui_frame();
    CHECK(blit_px - old_pixels >= 240u * MAIN_ROWS);
    memcpy(active_fb, fb, sizeof fb);
    memset(fb, 0, sizeof fb);
    memset(blit_hash, 0, sizeof blit_hash);
    ui_frame();
    CHECK(!memcmp(active_fb, fb, sizeof fb));
    held_btn = 0;
    ui_input_only();
}

/* Separate fresh processes execute the same audio and UI schedule. Hash every
 * complete panel so a stale playhead or control fails on its first bad frame. */
static void frame_hashes(int force)
{
    static const int routes[][2] = {{V_PART, PART_909}, {V_PART, PART_303A}, {V_SEQ, PART_909}};
    for (unsigned route = 0; route < sizeof routes / sizeof routes[0]; ++route) {
        start_panel(routes[route][0], routes[route][1]);
        for (unsigned frame = 0; frame < 100; ++frame) {
            if (force) memset(blit_hash, 0, sizeof blit_hash);
            run_ms(16);
            uint64_t hash = UINT64_C(14695981039346656037);
            for (unsigned px = 0; px < sizeof fb / sizeof fb[0]; ++px)
                hash = (hash ^ fb[px]) * UINT64_C(1099511628211);
            printf("%u %u %016llx\n", route, frame, (unsigned long long)hash);
        }
    }
}

static void wave_band_replay(void)
{
    setup(V_MIX, PART_303B);
    *page_of(V_MIX)=MIX_FIRST_KIT_PAGE+NKIT+1;
    build_pages();
    now_ms+=1000;
    for (unsigned i=0;i<SCOPE_N;i++)
        eng_scope[i]=i&16 ? 29000 : -29000;
    eng_scope_w+=SCOPE_N;
    unsigned rejects=cv_tape_rejects;
    ui_frame();
    CHECK(cv_tape_rejects==rejects);
    unsigned lower=0;
    for (int y=MAIN_Y+BAND_H; y<125; y++)
        for (int x=8; x<=208; x++)
            lower+=fb[y*240+x]==swap16(part_col());
    CHECK(lower>100);
    shot("mix-wave-active");
    for (int band=1;band>=0;band--)
        for (unsigned row=0;row<BAND_H;row+=CV_ROWS) {
            cv_window(240,BAND_H,row,CV_ROWS,C_BLACK);
            cv_band(0,BAND_H);
            draw_mix(band);
            CHECK(!memcmp(cv_px,fb+(MAIN_Y+band*BAND_H+row)*240,cv_h*240*sizeof *fb));
        }
}

int main(int argc, char **argv)
{
    if (argc == 2) {
        CHECK(!strcmp(argv[1], "warm") || !strcmp(argv[1], "force"));
        frame_hashes(!strcmp(argv[1], "force"));
        return 0;
    }
    wave_band_replay();
    unchanged_frame();
    playback_panel(V_PART, PART_909);
    playback_panel(V_PART, PART_303A);
    playback_panel(V_SEQ, PART_909);
    header_changes();
    popup_restores_panel();
    input_during_repaint();
    printf("PASS playback raster: %u checks\n", checks);
    return 0;
}
