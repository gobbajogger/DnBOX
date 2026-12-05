/* SPDX-License-Identifier: GPL-3.0-only */
#define SMC_UI_MAIN retained_fixture_main
#include "smc_ui_test.c"
static uint16_t context[240*240];
static uint32_t project_hash(void) {const uint8_t *p=(const uint8_t*)&proj;uint32_t h=2166136261u;for(unsigned i=0;i<sizeof proj;i++)h=(h^p[i])*16777619u;return h;}

static unsigned frame_delta(const uint16_t *before,int x0,int x1,int y0,int y1)
{
    unsigned delta=0;
    for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++)
        delta+=before[y*240+x]!=fb[y*240+x];
    return delta;
}

static void mix_master_wave_status(void)
{
    setup(V_MIX, PART_303B);
    engine_set(T_MST, 0, MST_COMP1, 127);
    for (int hit = 0; hit < 24; hit++) {
        engine_drum(PART_909, hit % 2, 1);
        audio_block();
    }
    CHECK(engine_gr_db() > 0.5f);
    cpu_pct = 90;
    for (int theme = 0; theme < 2; theme++) {
        palette_set(theme ? 5 : 0);
        *page_of(V_MIX) = MIX_FIRST_KIT_PAGE + NKIT;
        cv_begin(240, BAND_H, C_BLACK);
        draw_mix(1);
        memcpy(context, cv_px, BAND_H * 240 * sizeof *context);
        ++*page_of(V_MIX);
        cv_begin(240, BAND_H, C_BLACK);
        draw_mix(1);
        /* The read-only status line occupies one baseline and no card. */
        CHECK(cv_px[22 * 240 + 7] == swap16(C_BLACK));
        CHECK(!memcmp(context + 46 * 240, cv_px + 46 * 240,
                      (BAND_H - 46) * 240 * sizeof *context));
        unsigned gr_ink = 0, load_ink = 0;
        for (int y = 46; y < 64; y++)
            for (int x = 8; x < 190; x++)
                if (cv_px[y * 240 + x] == swap16(UI_N_AMBER)) {
                    if (x < 96) gr_ink++;
                    else load_ink++;
                }
        CHECK(gr_ink > 0 && load_ink > 0);
    }
    cpu_pct = 0;
    palette_set(0);
}

static void wave_guard_and_control_focus(void)
{
    setup(V_MIX,PART_303B);
    *page_of(V_MIX)=MIX_FIRST_KIT_PAGE+NKIT+1;
    build_pages();
    engine_guard_enable(1);
    engine_load(1000,256);
    CHECK(engine_guard_active());
    cpu_pct=100;
    ui_frame();
    unsigned guard_ink=0;
    for (int y=138;y<152;y++)
        for (int x=198;x<232;x++)
            guard_ink+=fb[y*240+x]==swap16(UI_N_AMBER);
    CHECK(guard_ink>0);
    engine_guard_enable(0);
    engine_load(0,256);
    engine_guard_enable(1);
    cpu_pct=0;
    for (int slot=0;slot<4;slot++) {
        now_ms+=128;
        enc_acc[EN_K1+slot]=1;
        ui_input_only();
        ui_frame();
        CHECK(ui.touched==slot && !readout_box);
        CHECK(fb[(KNOB_Y+27)*240+30+60*slot]==swap16(UI_N_AMBER));
    }
    shot("mix-wave-focused");
}

static void touch_in_own_strip(int fx)
{
    setup(V_HOME,PART_909);
    if(fx){button_tap(B_FX);ui_input_only();button_tap(B_FX);ui_input_only();}
    else {button_tap(B_LFO);ui_input_only();}
    int slot=fx?1:0;
    CHECK(ui.view==(fx?V_FX:V_MIX)&&cur_page()==(fx?1:0));
    pref_t control=pg.r[cur_page()][slot];
    CHECK(control.kind==R_ENG&&control.a==(fx?T_FX:T_MIX)&&control.c==(fx?FX_DL_FDBK:MX_LEVEL));
    const char *name=fx?"FEEDBACK":"LEVEL";char n[36],u[8];
    CHECK(!strcmp(pref_name(control),name));
    ui.msg_until=0;ui.touched=-1;ui_frame();shot(fx?"fx-01-idle":"mix-01-idle");
    for(int i=0;i<8;i++){now_ms+=128;enc_acc[EN_K1+slot]=1;ui_input_only();audio_block();}
    CHECK(ui.touched==slot&&ui.touch_until>now_ms);
    pref_value(control,n,u);
    CHECK(!strcmp(n,fx?"40":"-3.2")&&!strcmp(u,fx?"%":"dB"));
    ui_frame();shot(fx?"fx-02-touched":"mix-02-touched");memcpy(context,fb,sizeof context);
    uint16_t label[20*60];
    for(int y=0;y<20;y++)memcpy(label+y*60,fb+(KNOB_Y+5+y)*240+slot*60,60*sizeof(uint16_t));
    cv_begin(240,KNOB_H,C_BLACK);
    text_c(slot*60+30,vc(&FONT_XS,13,10),&FONT_XS,name,C_WHITE);
    unsigned white=0;
    for(int y=5;y<25;y++)for(int x=0;x<60;x++)if(cv_px[y*240+x+slot*60]==swap16(C_WHITE)){
        CHECK(label[(y-5)*60+x]==swap16(C_WHITE)); white++;
    }
    CHECK(white>0);
    now_ms+=1200;ui_frame();shot(fx?"fx-03-settled":"mix-03-settled");
    unsigned center=frame_delta(context,8,232,103,154);
    unsigned footer=frame_delta(context,slot*60,(slot+1)*60,KNOB_Y,240);
    printf("TOUCH owner=%s center_changes=%u bound_footer_changes=%u\n",name,center,footer);
    CHECK(!center&&footer>0&&ui.touched<0);
}

static void unrelated_fx_touch_keeps_feedback_card(void)
{
    setup(V_HOME,PART_909);button_tap(B_FX);ui_input_only();button_tap(B_FX);ui_input_only();
    CHECK(ui.view==V_FX&&cur_page()==1);
    CHECK(pg.r[1][2].a==T_FX&&pg.r[1][2].c==FX_DL_TONE);
    now_ms+=128;enc_acc[EN_K3]=1;ui_input_only();audio_block();
    CHECK(ui.touched==2);
    ui_frame();shot("fx-tone-unrelated-02-touched");memcpy(context,fb,sizeof context);
    now_ms+=1200;ui_frame();shot("fx-tone-unrelated-03-settled");
    CHECK(frame_delta(context,8,232,103,154)>1000);
}

static void fx_list_tone_names(void)
{
    setup(V_FX,PART_909);
    button_tap(B_SEL);
    CHECK(ui.overlay == O_LIST);
    const int controls[] = {FX_RV_TONE, FX_DL_TONE};
    const char *const labels[] = {"REVERB TONE", "DELAY TONE"};
    for (unsigned i = 0; i < sizeof controls / sizeof controls[0]; ++i) {
        int row = 0;
        pref_t ref = PR(R_ENG,T_FX,0,controls[i]);
        while (row < ui.list_n && !smc_same(ref,list_rows[row])) ++row;
        CHECK(row < ui.list_n);
        ui.list_sel = ui.list_top = (uint8_t)row;
        ui_frame();
        shot(i == 0 ? "fx-list-reverb-tone" : "fx-list-delay-tone");
        memcpy(context,fb,sizeof context);

        int y0 = vc(&FONT_B,1,18);
        cv_begin(240,BAND_H,C_BLACK);
        cv_text(8,y0,&FONT_B,labels[i],C_WHITE);
        unsigned ink = 0;
        for (int y = y0; y < y0 + FONT_B.h; ++y)
            for (int x = 8; x < 8 + tw(&FONT_B,labels[i]); ++x)
                if (cv_px[y*240+x] == swap16(C_WHITE)) {
                    CHECK(context[(MAIN_Y+y)*240+x] == swap16(C_WHITE));
                    ++ink;
                }
        CHECK(ink > 0);
    }
}

int main(void)
{
    mix_master_wave_status();
    wave_guard_and_control_focus();
    static const int raw[]={0,1,52,126,127};
    static const char *const value[]={"0","1","35","84","85"};
    for(int mode=0;mode<2;mode++)for(unsigned k=0;k<sizeof raw/sizeof raw[0];k++) {
        setup(V_FX,PART_909);*page_of(V_FX)=0;build_pages();
        pref_t r=PR(R_ENG,T_FX,0,FX_DL_FDBK);
        pref_set(PR(R_ENG,T_FX,0,FX_DL_TYPE),mode);pref_set(r,raw[k]);
        char num[16],unit[8],want[20];pref_value(r,num,unit);
        CHECK(!strcmp(num,value[k]));CHECK(!strcmp(unit,"%"));
        put_s(put_s(want,value[k]),"%");
        uint32_t before=project_hash();
        draw_main();memcpy(context,fb,sizeof context);
        CHECK(before==project_hash());
        int width=tw(&FONT_T,want),x0=231-width,y0=141;
        cv_begin(240,138,0);cv_text(0,0,&FONT_T,want,C_WHITE);
        int ink=0;
        for(int y=0;y<FONT_T.h;y++)for(int x=0;x<width;x++)
            if(cv_px[y*240+x]==swap16(C_WHITE)) {
                if(context[(y0+y)*240+x0+x]!=cv_px[y*240+x]) {
                    fprintf(stderr,"feedback-context-mismatch mode=%d raw=%d expected=%s\n",mode,raw[k],want);CHECK(0);
                }
                ink++;
            }
        CHECK(ink>0);
    }
    fx_list_tone_names();
    touch_in_own_strip(1);touch_in_own_strip(0);unrelated_fx_touch_keeps_feedback_card();
    printf("PASS FX configured feedback context/knob boundaries: %u checks\n",checks);
    return 0;
}
