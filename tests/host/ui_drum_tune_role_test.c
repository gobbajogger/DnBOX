/* SPDX-License-Identifier: GPL-3.0-only */
#define SMC_UI_MAIN retained_fixture_main
#include "smc_ui_test.c"
static uint16_t actual[240*28];
/* BD Tune is the pitch drop's time constant: the shared TUNE contour of the
 * engine's own law at full depth, sampled independently of dv_glyph. */
static void expected_sweep(int raw)
{
 float tau,pm,lv[DV_TUNE_N];
 CHECK(drum909_param_si(0,0,raw,&tau)==X0X_U_MS);
 (void)drum909_param_si(0,5,pref_get(PR(R_ENG,T_909,0,5)),&pm);
 for(int i=0;i<DV_TUNE_N;i++){
  float hz=engine_bd909_hz(tau,1.f,pm,i*100.f/(DV_TUNE_N-1));
  float level=fm_log2f(hz/40.f)/3.32f;if(level<0)level=0;if(level>1)level=1;
  lv[i]=level;
 }
 dv_tune_contour(4,4,1,19.f/18.f,lv,tau/100.f,SOUND_INK);
}
static int nonkick_marker(pref_t tune)
{
    int marker = -1;
    cv_begin(240,28,C_BLACK);
    dv_glyph(tune,pref_get(tune),4,4,1,1,SOUND_INK);
    for (int y = 1; y < 26; ++y) for (int x = 4; x < 36; ++x)
        if (cv_px[y*240+x] == swap16(C_WHITE) && cv_px[y*240+x+1] == swap16(C_WHITE) &&
            cv_px[(y+1)*240+x] == swap16(C_WHITE)) {
            if (marker < 0) marker = x;
        }
    return marker;
}

static void test_nonkick_hit(int part, int voice)
{
    setup(V_PART,part);
    ui.sel[part] = (uint8_t)voice;
    build_pages();
    int slot = 0;
    while (slot < 4 && drum_strip_role(pg.r[0][slot]) != DG_TUNE) ++slot;
    CHECK(slot < 4);
    pref_t tune = pg.r[0][slot];
    pref_set(tune,64);
    run_ms(300);
    CHECK(pref_get(tune) == 64);
    CHECK(nonkick_marker(tune) < 0);
    memcpy(actual,cv_px,sizeof actual);

    now_ms |= 1u;
    engine_drum(part,voice,1.f);
    int first = -1, last = -1;
    for (int i = 0; i < 17; ++i) {
        int32_t audio[512];
        engine_render(audio,256);
        now_ms += 6;
        int marker = nonkick_marker(tune);
        if (marker >= 0) {
            if (first < 0) first = marker;
            last = marker;
        }
        CHECK(pref_get(tune) == 64);
    }
    CHECK(first >= 0);
    CHECK(last > first);
    for (int i = 0; i < 1000; ++i) {
        int32_t audio[512];
        engine_render(audio,256);
        now_ms += 6;
    }
    CHECK(nonkick_marker(tune) < 0);
    CHECK(!memcmp(actual,cv_px,sizeof actual));
}


/* TUNE lists render the same role as the editor in the bar slot. */
#define LIST_BANDS 3                    /* draw_list(2) is the strip a 9-row list runs into */
static void list_expected_shape(pref_t r,uint16_t background)
{
    const x0x_param_t *d=pref_desc(r);
    int v=pref_get(r);
    cv_begin(240,24,background);
    if(r.kind==R_ENG && r.a==T_909 && r.b==DR_BD && r.c==0)
        dv_glyph(r,v,108,4,1.4f,1.f,part_col());
    else
        dv_tune_shape(108,4,1.4f,1.f,(float)v/d->max,part_col());
}

static int list_shape_at(pref_t r,const uint16_t *band)
{
    static uint16_t a[240*24],b[240*24];
    uint16_t ink=part_col();
    list_expected_shape(r,C_BLACK);memcpy(a,cv_px,sizeof a);
    list_expected_shape(r,C_WHITE);memcpy(b,cv_px,sizeof b);
    for(int y=0;y+24<=LIST_BANDS*BAND_H;y++){
        int opaque=0,same=0,inked=0;   /* every opaque contour pixel (curve, hatch, baseline) must be on the row */
        for(int i=0;i<240*24;i++)if(a[i]==b[i]){opaque++;if(band[y*240+i]==a[i])same++;if(a[i]==swap16(ink))inked++;}
        if(opaque>=20&&inked>0&&opaque>inked&&same==opaque)return 1;
    }
    return 0;
}
static void test_list_tune(int part,int voice,int min_tune)
{
    static uint16_t band[240*LIST_BANDS*BAND_H];   /* the bands stacked: a row may straddle them */
    setup(V_PART,part);if(part<NKIT)ui.sel[part]=(uint8_t)voice;build_pages();button_tap(B_SEL);CHECK(ui.overlay==O_LIST);
    int tunes=0,bars=0;
    for(int row=0;row<ui.list_n;row++){
        pref_t r=list_rows[row];const x0x_param_t *d=pref_desc(r);
        if(r.kind==R_HDR||!d||d->names||d->max<24)continue;
        list_naming=1;int tune=!strcmp(caps_of(pref_name(r)),"TUNE");list_naming=0;
        for(int n=0;n<LIST_MAX&&ui.list_sel!=row;n++){int was=ui.list_sel;list_move(row>ui.list_sel?1:-1);if(ui.list_sel==was)break;}
        if(ui.list_sel!=row)continue;
        for(int k=0;k<LIST_BANDS;k++){cv_begin(240,BAND_H,C_BLACK);draw_list(k);memcpy(band+k*240*BAND_H,cv_px,sizeof(uint16_t)*240*BAND_H);}
        int drawn=list_shape_at(r,band);
        if(tune){if(!drawn)fprintf(stderr,"LIST_TUNE_CONTOUR_MISSING part=%d voice=%d row=%d\n",part,voice,row);CHECK(drawn);tunes++;}
        else{if(drawn)fprintf(stderr,"LIST_NON_TUNE_CONTOUR part=%d voice=%d row=%d\n",part,voice,row);CHECK(!drawn);bars++;}
    }
    CHECK(tunes>=min_tune&&bars>0);
}

static void test_steady_tune_and_focus(void)
{
    setup(V_PART, PART_808);
    cv_begin(240, 28, SOUND_BASE);
    dv_tune_shape(4, 4, 1.f, 1.f, .5f, SOUND_INK);
    int pitch_rows = 0;
    for (int y = 5; y < 17; y++) {
        CHECK(cv_px[y*240+8] == cv_px[y*240+31]);
        if (cv_px[y*240+8] != swap16(SOUND_BASE)) pitch_rows++;
    }
    CHECK(pitch_rows > 0);

    cv_begin(240, 28, SOUND_BASE);
    dv_bank_focus(4, 20);
    CHECK(cv_px[8*240+6] == swap16(SOUND_AMBER));
    CHECK(cv_px[12*240+120] == swap16(SOUND_BASE));
}

int main(void)
{
 test_steady_tune_and_focus();
 setup(V_PART,PART_909);ui.sel[PART_909]=0;build_pages();
 pref_t r=PR(R_ENG,T_909,0,0);CHECK(drum_strip_role(r)==DG_BDSWEEP);
 for(int depth=0;depth<3;depth++){   /* Depth must not change the Tune picture */
  pref_set(PR(R_ENG,T_909,0,4),depth==0?0:depth==1?64:127);
  for(int v=0;v<128;v++){
   cv_begin(240,28,C_BLACK);dv_glyph(r,v,4,4,1,19.f/18.f,SOUND_INK);memcpy(actual,cv_px,sizeof actual);
   cv_begin(240,28,C_BLACK);expected_sweep(v);
   if(memcmp(actual,cv_px,sizeof actual))fprintf(stderr,"BD_TUNE_RASTER_MISMATCH raw=%d depth=%d\n",v,depth);
   CHECK(!memcmp(actual,cv_px,sizeof actual));
  }
 }
 pref_t pitched=PR(R_ENG,T_909,2,0);CHECK(drum_strip_role(pitched)==DG_TUNE);
 for(int v=0;v<128;v++){
  cv_begin(240,28,C_BLACK);dv_glyph(pitched,v,4,4,1,1,SOUND_INK);memcpy(actual,cv_px,sizeof actual);
  cv_begin(240,28,C_BLACK);dv_tune_shape(4,4,1,1,(float)v/(float)pref_desc(pitched)->max,SOUND_INK);CHECK(!memcmp(actual,cv_px,sizeof actual));
 }
 pref_set(r,64);pref_set(PR(R_ENG,T_909,0,4),80);pref_set(PR(R_ENG,T_909,0,5),64);
 for(int settle=0;settle<52;settle++){int32_t audio[512];engine_render(audio,256);}
 now_ms |= 1u;
 CHECK(!SEQ_PART_OFF(&seq,PART_909));engine_drum(PART_909,0,1);
 int seen=0;
 for(int step=0;step<3;step++){
  int32_t audio[512];engine_render(audio,256);now_ms+=6;
  uint32_t age;float env;CHECK(engine_drum_view(PART_909,DR_BD,&age,&env));
  cv_begin(240,28,C_BLACK);dv_glyph(r,pref_get(r),4,4,1,19.f/18.f,SOUND_INK);
  int white=0;for(int i=0;i<240*28;i++)if(cv_px[i]==swap16(C_WHITE))white++;
  if(age<100u){if(white<9)fprintf(stderr,"BD_TUNE_LIVE_MARKER_MISSING\n");CHECK(white>=9);seen=1;}
 }
 CHECK(seen);
 test_nonkick_hit(PART_808,D8_SD);
 test_nonkick_hit(PART_909,DR_LT);
 test_list_tune(PART_909,DR_BD,1);test_list_tune(PART_909,DR_LT,1);test_list_tune(PART_808,D8_BD,1);test_list_tune(PART_303A,0,1);
 puts("PASS BD Tune draws the shared TUNE contour of its native pitch-drop law; steady pitch Tunes and list TUNE rows render their roles");return 0;
}
