/* SPDX-License-Identifier: GPL-3.0-only */
/* Pixel regression for the real F7 matrix, native fonts and per-part voice observer. */
#define SMC_UI_MAIN retained_smc_fixture
#include "smc_ui_test.c"

enum { CELL_W = 59, CELL_H = 49, PIXELS = 240*240 };
static uint16_t baseline[2][PIXELS];
#if !X0X_S1C
static uint16_t label_pixels[CELL_W*CELL_H];
#endif

static void blocks(unsigned count)
{
    int32_t samples[512];
    while (count--)
        engine_render(samples, 256);
}

static void choose_patch(unsigned part)
{
    CHECK(!engine_bass_select_preset(part, ORIGINAL_SOUND_SYNTHONE, 0, &proj.sound));
    for (unsigned i = 0; i < 1000 && engine_bass_preset_pending(part); ++i)
        blocks(1);
    CHECK(engine_bass_bank(part) == ORIGINAL_SOUND_SYNTHONE);
}

static void edit(unsigned part, unsigned id, unsigned position)
{
    s1_patch_value value;
    CHECK(engine_s1_patch_read(part,id,&value));
    CHECK(engine_s1_patch_set(part,value.revision,id,position) == S1_EDIT_QUEUED);
    blocks(1);
    CHECK(engine_s1_patch_read(part,id,&value) && value.position == position);
}

static void show(unsigned part)
{
    ui.part = PART_303A + part;
    set_view(V_PART);
    ui_input_only();
#if !X0X_S1C
    *page_of(V_PART) = 0;
#endif
    ui.touched = -1;
    ui.msg_until = 0;
    draw_header(); draw_main(); draw_knobs();
}

#if X0X_S1C
static void choose_family(unsigned owner, const char *name)
{
    show(owner);
    button_tap(B_SEL);
    CHECK(ui.overlay == O_LIST && ui.list_n == 16);
    int target = -1;
    for (int row = 0; row < ui.list_n; ++row)
        if (!strcmp(pref_name(list_rows[row]), name)) target = row;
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

static void step_bank(int direction)
{
    enc_acc[EN_SELECT] = direction;
    now_ms += 100;
    ui_frame();
}

/* Find the pixels of the expected native font within the control's own area. */
static int contains_ink(const char *text, const felucca_font_t *font, uint16_t ink,
                        uint16_t background, int left, int top, int right, int bottom)
{
    enum { MASK_H = 20 };
    int width = tw(font, text);
    CHECK(width > 0 && width <= right - left);
    uint16_t clear = swap16(background);
    cv_begin(width, MASK_H, background);
    cv_text(0, 0, font, text, ink);
    int height = 0;
    for (int y = 0; y < MASK_H; ++y)
        for (int x = 0; x < width; ++x)
            if (cv_px[y * width + x] != clear) height = y + 1;
    CHECK(height > 0 && height < MASK_H);
    for (int y = top; y + height <= bottom; ++y)
        for (int x = left; x + width <= right; ++x) {
            int match = 1;
            for (int j = 0; j < height && match; ++j)
                for (int i = 0; i < width; ++i) {
                    uint16_t expected = cv_px[j * width + i];
                    if (expected != clear && fb[(y + j) * 240 + x + i] != expected) {
                        match = 0;
                        break;
                    }
                }
            if (match) return 1;
        }
    return 0;
}

static void selector_window(unsigned owner)
{
    choose_family(owner, "ARPEGGIATOR");
    step_bank(1);
    CHECK(cur_page() == 1 && pg.r[1][0].kind == R_ARP);
    step_bank(1);
    CHECK(cur_page() == 0 && pg.n == 1);
    CHECK(pg.r[0][0].kind == R_BENGINE && pg.r[0][0].b == owner);
    CHECK(pg.r[0][1].kind == R_BPRESET && pref_read_only(pg.r[0][1]));
    CHECK(pg.r[0][2].kind == R_BSTATUS && pref_read_only(pg.r[0][2]));
    CHECK(pg.r[0][3].kind == R_NONE);
    CHECK(contains_ink("1  SOUND", &FONT_T, SOUND_INK, SOUND_SELECT, 8, 24, 140, 38));
    CHECK(contains_ink("1", &FONT_T, SOUND_GRAY, SOUND_BASE, 8, 224, 20, 237));
    CHECK(contains_ink("16", &FONT_T, SOUND_DIM, SOUND_BASE, 218, 224, 232, 237) ||
          contains_ink("16", &FONT_T, SOUND_GRAY, SOUND_BASE, 218, 224, 232, 237));
    memcpy(baseline[owner], fb, sizeof fb);
    memset(blit_hash, 0, sizeof blit_hash);
    memset(cv_tile_valid, 0, sizeof cv_tile_valid);
    draw_header(); draw_main(); draw_knobs();
    CHECK(!memcmp(baseline[owner], fb, sizeof fb));
    step_bank(-1);
    CHECK(cur_page() == 1 && pg.n == 2 && pg.r[1][0].kind == R_ARP);
    CHECK(contains_ink("2  ARP STEPS", &FONT_T, SOUND_INK, SOUND_SELECT, 8, 124, 140, 138));
}

static void filter_labels(void)
{
    static const unsigned ids[] = {16, 17, 19, 115};
    choose_family(0, "FILTER");
    for (unsigned type = 0; type < 3; ++type) {
        edit(0, 115, type);
        for (unsigned position = 0; position <= S1_PATCH_STEPS; position += S1_PATCH_STEPS) {
            edit(0, 16, position);
            edit(0, 17, S1_PATCH_STEPS - position);
            edit(0, 19, position);
            show(0);
            for (int knob = 0; knob < 4; ++knob) {
                const pref_t ref = pg.r[0][knob];
                CHECK(ref.kind == R_S1PATCH && s1_ref_id(ref) == ids[knob]);
                int left = 4 + knob * CELL_W;
                CHECK(contains_ink(matrix_name(ref), &FONT_T, SOUND_INK, SOUND_SELECT,
                                  left, 38, left + CELL_W, 56));
                char number[24], unit[12], text[40];
                pref_value(ref, number, unit);
                snprintf(text, sizeof text, "%s%s%s", number, *unit ? " " : "", unit);
                CHECK(contains_ink(text, &FONT_B, SOUND_INK, SOUND_SELECT,
                                  left, 85, left + CELL_W, 124));
            }
        }
    }
}
#else
/* A turn from EFFECT to SOUND must paint four numbered rows, keep
 * the selected part's knob assignments, and refresh the step footer. */
static void selector_window(unsigned owner)
{
    static const char *const titles[] = {
        "4  AMP ENVELOPE", "5  ARPEGGIATOR", "6  EFFECT", "7  SOUND"
    };
    show(owner);
    *page_of(V_PART) = 5;
    draw_main(); draw_knobs();
    for (int direction = 1; direction >= -1; direction -= 2) {
        enc_acc[EN_SELECT] = direction;
        now_ms += 100;
        ui_frame();
        CHECK(cur_page() == (direction == 1 ? 6 : 5));
        memcpy(baseline[owner], fb, sizeof fb);
        memset(blit_hash, 0, sizeof blit_hash);
        memset(cv_tile_valid, 0, sizeof cv_tile_valid);
        draw_header(); draw_main(); draw_knobs();
        CHECK(!memcmp(baseline[owner], fb, sizeof fb));
        if (direction < 0) continue;
        CHECK(pg.r[6][0].kind == R_BENGINE && pg.r[6][0].b == owner);
        CHECK(pg.r[6][1].kind == R_BPRESET && pref_read_only(pg.r[6][1]));
        CHECK(pg.r[6][2].kind == R_BSTATUS && pref_read_only(pg.r[6][2]));
        CHECK(pg.r[6][3].kind == R_NONE);
        for (int row = 0; row < 4; ++row) {
            uint16_t ink = swap16(row == 3 ? SOUND_INK : SOUND_GRAY);
            cv_begin(240, 14, C_BLACK);
            cv_text(8, 0, &FONT_T, titles[row], C_WHITE);
            int marked = 0;
            for (int i = 0; i < 240*14; ++i) {
                if (cv_px[i] != swap16(C_WHITE)) continue;
                CHECK(fb[(24 + row*50)*240 + i] == ink);
                ++marked;
            }
            CHECK(marked > 5);
        }
    }
}

static void filter_labels(void)
{
    s1_patch_snapshot snapshot;
    CHECK(engine_s1_patch_snapshot(0,&snapshot));
    s1_draw_patch = &snapshot;
    /* Depth zero admits every cutoff at idle. Change only the matrix snapshot
     * to sweep its complete display domain independently of audio scheduling. */
    snapshot.physical[4] = 0;
    unsigned collisions = 0, damaged_settings = 0;
    for (unsigned slot = 2; slot <= 4; ++slot) {
        pref_t ref = PR(R_S1PATCH,0,0,slot);
        cv_begin(CELL_W,CELL_H,C_BLACK);
        text_c(CELL_W/2,11,&FONT_T,matrix_name(ref),SOUND_INK);
        memcpy(label_pixels,cv_px,sizeof label_pixels);
        for (unsigned cutoff = 0; cutoff <= S1_PATCH_STEPS; ++cutoff) {
            snapshot.physical[2] = s1_patch_physical(s1_patch_at(2),cutoff);
            for (unsigned resonance = 0; resonance <= S1_PATCH_STEPS; ++resonance) {
                snapshot.physical[3] = s1_patch_physical(s1_patch_at(3),resonance);
                cv_begin(CELL_W,CELL_H,C_BLACK);
                draw_param_widget(ref,0,0,CELL_W,1,matrix_col(),CELL_H,1);
                unsigned damaged = 0;
                for (unsigned i = 0; i < sizeof label_pixels/sizeof label_pixels[0]; ++i)
                    if (label_pixels[i] != swap16(C_BLACK) && cv_px[i] != label_pixels[i])
                        ++damaged;
                collisions += damaged;
                damaged_settings += damaged != 0;
            }
        }
    }
    s1_draw_patch = 0;
    printf("Filter caption mask: %u damaged pixels over %u of 49152 widget states\n",
           collisions,damaged_settings);
    CHECK(!collisions);
}

static void value_bounds(void)
{
    /* Exercise the same formatter and exact mixed-font drawing as the matrix;
     * include all editable values, including rounding across the 1s/1kHz boundary. */
    for (unsigned slot = 0; slot < S1_PATCH_COUNT; ++slot) {
        const s1_patch_descriptor *d = s1_patch_at(slot);
        unsigned column = slot < 2 ? slot : slot < 5 ? slot-2 : (slot-5)%4;
        int envelope = slot >= 5;
        int width = slot < 2 ? 118 : slot < 5 ? 78 : CELL_W;
        int center = (envelope ? 31 : 4 + width/2) + width*(int)column;
        int xmin=240,xmax=-1,ymin=CELL_H,ymax=-1;
        for (unsigned q = 0; q <= S1_PATCH_STEPS; ++q) {
            char number[24]={0}, unit[12]={0}, label[40];
            unit_value(d->unit,s1_patch_display(d,s1_patch_physical(d,q)),number,unit);
            if (envelope)
                snprintf(label,sizeof label,"K%u %c %s",UI_FIRST_KNOB+column,"ADSR"[column],number);
            else
                put_s(label,number);
            cv_begin(240,CELL_H,C_BLACK);
            strip_value(center,envelope ? 11 : 36,label,unit,C_WHITE,0);
            for (int y=0; y<CELL_H; ++y) for (int x=0; x<240; ++x)
                if (cv_px[y*240+x] != swap16(C_BLACK)) {
                    if (x<xmin) xmin=x;
                    if (x>xmax) xmax=x;
                    if (y<ymin) ymin=y;
                    if (y>ymax) ymax=y;
                }
        }
        CHECK(xmin >= 4 + width*(int)column && xmax < 4 + width*((int)column+1));
        CHECK(envelope ? (ymin>9 && ymax<24) : (ymin>35 && ymax<CELL_H));
    }
    puts("All 1664 formatted values fit their physical controls");
}

#endif

static void busy_frame(void)
{
    now_ms += 1000;
    enc_acc[EN_K1] = pref_get(pg.r[cur_page()][0]) == S1_PATCH_STEPS ? -1 : 1;
    enc_acc[EN_K1+1] = pref_get(pg.r[cur_page()][1]) == S1_PATCH_STEPS ? -1 : 1;
    ui_input_only();
    CHECK(!strcmp(ui.msg,"EDIT BUSY - RETRY"));
    draw_header(); draw_main(); draw_knobs();
    shot("simultaneous-editor-busy");
    blocks(1);
}

static unsigned compare(unsigned owner, const char *name, int all_rows_must_move)
{
    show(owner);
#if X0X_S1C
    enum { ROWS = 2, ROW_H = 100 };
#else
    enum { ROWS = 4, ROW_H = 50 };
#endif
    unsigned count = 0, rows[ROWS] = {0};
    for (int i=0; i<PIXELS; ++i) if (fb[i] != baseline[owner][i]) {
        ++count;
        int y=i/240;
        if (y>=24 && y<224) ++rows[(y-24)/ROW_H];
    }
    float amplitude,filter; unsigned stage,held;
    CHECK(engine_bass_voice_view(owner,&amplitude,&filter,&stage,&held));
    printf("%s: amp %.8f, filter %.8f, stage %u, held %u, %u changed pixels\n",
           name,amplitude,filter,stage,held,count);
    if (all_rows_must_move) {
        CHECK(amplitude>0 && filter>0 && stage!=6 && held);
        for (unsigned i = 0; i < ROWS; ++i) CHECK(rows[i]);
    } else CHECK(!count && stage==6 && !held);
    shot(name);
    return count;
}

int main(void)
{
    setup(V_PART,PART_303A);
    choose_patch(0); choose_patch(1);
    selector_window(0); selector_window(1);
    show(0);
    filter_labels();
#if !X0X_S1C
    value_bounds();
#endif
    busy_frame();
    for (unsigned v=0; v<2; ++v) {
        edit(v,2,0); edit(v,5,127); edit(v,16,125); edit(v,17,127); edit(v,19,106);
        edit(v,22,7); edit(v,26,7);
#if X0X_S1C
        choose_family(v, "ENVELOPES");
        CHECK(pg.n == 2 && adsr_row(0) && adsr_row(1));
#endif
        show(v); memcpy(baseline[v],fb,sizeof baseline[v]);
    }
    engine_bass_on_velocity(0,60,0,0,127);
    blocks(3);
    unsigned early=compare(0,"bass-a-attack",1);
    compare(1,"bass-b-idle-control",0);
    blocks(32);
    CHECK(compare(0,"bass-a-held",1) != early);
    compare(1,"bass-b-held-control",0);
    engine_bass_off_note(0,60); blocks(42);
    compare(0,"bass-a-released",0);
    puts("PASS Synth One F7 frame ownership and geometry");
    return 0;
}
