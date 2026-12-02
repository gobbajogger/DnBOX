/* Real production CP/MA 240x240 section/page association. */
#define SMC_UI_MAIN retained_fixture_main
#include "smc_ui_test.c"
static unsigned failures,states;
static void text_region(const char *text,int x,int y,int w,uint16_t ink,const char *reason)
{
 cv_begin(240,FONT_T.h,SOUND_FACE);cv_text(x,0,&FONT_T,text,ink);
 for(int yy=y;yy<y+FONT_T.h;yy++)for(int xx=x;xx<x+w;xx++)
  if(fb[yy*240+xx]!=cv_px[(yy-y)*240+xx]){
   fprintf(stderr,"%s theme=%u page=%d choice=%d state=%u pixel=%d,%d\n",reason,ui_theme_light,cur_page(),pref_get(pg.r[0][2]),states,xx,yy);failures++;return;
  }
}
static void render_check(int choice,int state)
{
 ui.touched=-1;ui.msg_until=0;draw_header();draw_main();draw_knobs();
 int page=cur_page();CHECK(pg.n==2);CHECK(pg.group[page]==(page?GR_KIT:GR_TRACK));
 CHECK(pg.r[1][0].kind==R_ENG&&pg.r[1][0].a==T_808&&pg.r[1][0].b==NDRUM&&pg.r[1][0].c==1);
 CHECK(pg.r[0][0].b==D8_CP&&pg.r[0][1].b==D8_CP&&pg.r[0][2].b==D8_CP&&pg.r[0][3].b==D8_CP);
 states++;
 char name[80];snprintf(name,sizeof name,"cpma-theme%u-choice%d-page%d-state%d",ui_theme_light,choice,page,state);shot(name);
 if(page){
  cv_begin(240,FONT_B.h,SOUND_FACE);cv_text(10,0,&FONT_B,"KIT",part_col());
  for(int y=0;y<FONT_B.h;y++)for(int x=10;x<10+tw(&FONT_B,"KIT");x++)
   if(fb[(25+y)*240+x]!=cv_px[y*240+x]){fprintf(stderr,"KIT_SECTION_PAGE_ASSOCIATION_WRONG\n");failures++;break;}
  const char *label="ACCENT";
  text_region(label,120-tw(&FONT_T,label)/2,48,tw(&FONT_T,label),SOUND_GRAY,"KIT_ACCENT_CONTROL_LOST");
 }else{
  text_region("SOUND",11,28,40,SOUND_INK,"KIT_SECTION_PAGE_ASSOCIATION_WRONG");
  text_region("TUNE",83-tw(&FONT_T,"TUNE")/2,40,tw(&FONT_T,"TUNE"),SOUND_GRAY,"KIT_TUNE_CONTROL_LOST");
  text_region("TYPE",155-tw(&FONT_T,"TYPE")/2,40,tw(&FONT_T,"TYPE"),SOUND_GRAY,"KIT_SOUND_CONTROL_LOST");
 }
 text_region("KEY SOUND OFF",231-tw(&FONT_T,"KEY SOUND OFF"),28,tw(&FONT_T,"KEY SOUND OFF"),SOUND_GRAY,"KIT_KEY_SOUND_CUE_LOST");
 /* Independently composed complete sixteen-step lane, including absolute labels. */
 cv_begin(240,16,SOUND_BASE);cv_rect(3,0,234,16,SOUND_FACE);
 for(int s=0;s<16;s++){cv_rect(9+s*14,0,11,4,s==0?C_WHITE:(s&1)?part_col():SOUND_LINE);char n[4];put_i(n,s+1);text_c(14+s*14,6,&FONT_T,n,SOUND_GRAY);}
 CHECK(!memcmp(fb+212*240,cv_px,240*16*sizeof(uint16_t)));
}
/* Sample the glyph coverage inside a known caption slot, including soft edges. */
static void check_list_text(const felucca_font_t *font, const char *text, int x, int y,
                            uint16_t ink, uint16_t face)
{
    int width = tw(font, text), height = font_live(font)->h, pixels = 0;
    CHECK(x >= 8 && x + width <= 226);
    cv_begin(240, height, face);
    cv_text(0, 0, font, text, ink);
    for (int dy = 0; dy < height; ++dy)
        for (int dx = 0; dx < width; ++dx) {
            uint16_t expected = cv_px[dy * 240 + dx];
            if (expected == swap16(face)) continue;
            if (fb[(y + dy) * 240 + x + dx] != expected)
                fprintf(stderr, "Missing list caption %s at (%d,%d)\n", text, x, y);
            CHECK(fb[(y + dy) * 240 + x + dx] == expected);
            ++pixels;
        }
    CHECK(pixels > 0);
}

static void check_list_slab(int displayed, int y)
{
    pref_t r = list_rows[displayed];
    if (r.kind == R_HDR) return;
    int selected = displayed == ui.list_sel;
    uint16_t face = selected ? dim(part_col(),6) : SOUND_FACE;
    CHECK(fb[(y + 2) * 240 + 3] == swap16(face));
    CHECK(fb[(y + 3) * 240 + 3] == swap16(selected ? part_col() : face));
    CHECK(fb[(y + 20) * 240 + 3] == swap16(face));
    CHECK(fb[(y + 21) * 240 + 3] == swap16(SOUND_EDGE));

    const x0x_param_t *d = pref_desc(r);
    int has_bar = d && !d->names && d->max >= 24;
    int height = has_bar ? 16 : 21;
    const felucca_font_t *font = selected ? &FONT_B : &FONT_S;
    list_naming = 1;
    const char *label = caps_of(pref_name(r));
    list_naming = 0;
    int label_end = 8 + tw(font, label);
    check_list_text(font, label, 8, vc(font, y + 1, height), selected ? C_WHITE : C_GRAY, face);
    if (r.kind == R_ACT || r.kind == R_SECTION) return;

    char value[36], unit[8];
    pref_value(r, value, unit);
    if (r.kind == R_ENG && d && d->names) put_s(value, caps_of(value));
    if (r.kind == R_BPRESET) {
        const char *name = original_sound_name((unsigned)engine_bass_requested_bank(r.b),
                                               (unsigned)engine_bass_requested_preset(r.b));
        put_s(value, caps_of(name ? name : "USER"));
    }
    /* Literal witness for the descriptor's mixed-case "Diode". */
    if (ui.part == PART_909 && selected && d && d->names && !strcmp(d->names[pref_get(r)], "Diode"))
        CHECK(!strcmp(value, "DIODE"));
    int right = 226 - tw(&FONT_XS, unit) - (unit[0] ? 2 : 0);
    int room = right - label_end - 8;
    if (tw(font, value) > room) font = tw(&FONT_XS, value) <= room ? &FONT_XS : &FONT_T;
    int value_y = vc(font, y + 1, height);
    check_list_text(font, value, right - tw(font, value), value_y, selected ? C_WHITE : C_HI, face);
    if (unit[0])
        check_list_text(&FONT_XS, unit, right + 2, base_y(font, value_y, &FONT_XS),
                        selected ? C_WHITE : C_GRAY, face);
    if (has_bar) {
        int value_i = pref_get(r);
        int fill = value_i ? 3 + value_i * 67 / d->max : 0;
        for (int x = 0; x < 70; ++x)
            CHECK(fb[(y + 19) * 240 + 108 + x] == swap16(x < fill ? (selected ? part_col() : C_DIM) : C_LINE));
    }
}

/* Replay every selectable row of the ordinary drum and bass parts through SCALE and K2.
 * A seven- or eight-row list formerly stopped before the lower LCD strip. */
static void check_list_spacing(int light)
{
    unsigned captured = 0;
    for (int part = PART_909; part <= PART_303B; ++part) {
        int voices = part < NKIT ? NDRUM : 1;
        for (int voice = 0; voice < voices; ++voice) {
            setup(V_PART, part);
            pref_set(PR(R_PALETTE, 0, 0, 0), light ? 5 : 0);
            if (part < NKIT) ui.sel[part] = (uint8_t)voice;
            build_pages();
            button_tap(B_SEL);
            CHECK(ui.overlay == O_LIST);
            if (part == PART_909 && voice == DR_BD) {
                int diode = 0;
                for (int i = 0; i < ui.list_n; ++i) {
                    const x0x_param_t *d = pref_desc(list_rows[i]);
                    if (d && d->names && !strcmp(d->names[0], "Diode")) {
                        pref_set(list_rows[i], 0);
                        ++diode;
                    }
                }
                CHECK(diode == 1);
            }
            for (;;) {
                unsigned row = ui.list_sel;
                ui_frame();
                unsigned gap = 0, longest = 0;
                for (unsigned y = 0; y < 240; ++y) {
                    const uint16_t *pixels = fb + 240 * y;
                    unsigned x = 1;
                    while (x < 240 && pixels[x] == pixels[0]) ++x;
                    gap = x == 240 ? gap + 1 : 0;
                    if (gap > longest) longest = gap;
                }
                if (100 * longest > 12 * 240)
                    fprintf(stderr, "List contains %u empty scanlines: kit %d voice %d row %u\n",
                            longest, part, voice, row);
                CHECK(100 * longest <= 12 * 240);
                int count = ui.list_n < 9 ? ui.list_n : 9;
                int pitch = 207 / count;
                for (int i = 0; i < count; ++i)
                    check_list_slab(ui.list_top + i, 20 + (pitch - 23) / 2 + i * pitch);
                ++captured;
                now_ms += 128;
                enc_acc[EN_SELECT] = 1;
                ui_input_only();
                if (ui.list_sel == row) break;
                CHECK(ui.list_sel > row);
            }
            button_tap(B_HOME);
            CHECK(ui.overlay == O_NONE);
        }
    }
    printf("Drum and bass lists, palette %d: %u complete selection frames passed captions, focus and empty bands\n", light, captured);
}
int main(void)
{
 for(int theme=0;theme<2;theme++)for(int choice=0;choice<2;choice++){
  setup(V_PART,PART_808);ui.sel[PART_808]=D8_CP;build_pages();proj.set.keysound=0;
  proj.set.palette=theme?5:0;palette_set(proj.set.palette);CHECK(ui_theme_light==(unsigned)theme);
  pref_set(pg.r[0][2],choice);seq.playing=1;eng_step[TRK_DRUM+PART_808]=0;dpart_t *dp=&cur_pat()->drum[PART_808];dp->len=16;memset(dp->hit,0,sizeof dp->hit);
  for(int s=1;s<16;s+=2)sm_set(dp->hit[D8_CP],s);
  *page_of(V_PART)=0;
  for(int turn=0;turn<4;turn++){
   CHECK(cur_page()==turn%2);render_check(choice,0);
   held_keys=1u<<BLACK_KEY[D8_CP];input();render_check(choice,1);
   held_keys=0;input();render_check(choice,2);
   enc_acc[EN_SELECT]=1;ui_input_only();
  }
 }
 for(int light=0;light<2;light++)check_list_spacing(light);
 fprintf(stderr,"KIT_SECTION_STATES=%u failures=%u checks=%u\n",states,failures,checks);
 CHECK(!failures);puts("PASS CP/MA real framebuffer SOUND/KIT page association, both palettes, physical navigation/held/released and full step lane");return 0;
}
