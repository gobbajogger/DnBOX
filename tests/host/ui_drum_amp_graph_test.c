/* Real BD/SD main-amp graphs; other drum roles remain explicitly unqualified. */
#define SMC_UI_MAIN unused_smc_ui_main
#include "smc_ui_test.c"
static void tick_ms(unsigned ms){int32_t a[512];unsigned n=ms*44100/1000;while(n){unsigned z=n>256?256:n;engine_render(a,z);n-=z;}}
static uint32_t graph_hash(int p){
 cv_begin(240,82,C_BLACK);if(!getenv("DRUM_GRAPH_MISSING"))draw_adsr_inline(p,1,4,69,0);
 uint32_t h=2166136261u;for(int y=26;y<68;y++)for(int x=13;x<=227;x++)h=(h^cv_px[y*240+x])*16777619u;
 return h;
}
static uint32_t screen_curve(int ep,int voice)
{
    *page_of(V_PART)=ep;
    draw_main();draw_knobs();
    /* BD now draws a full LEVEL/TIME graph in the lower panel; SD keeps
     * the inline AMP bank. Both regions contain real curve ink, not labels. */
    int first_y=voice==DR_BD?159:92,last_y=voice==DR_BD?200:119;
    int first_x=voice==DR_BD?33:13,last_x=voice==DR_BD?226:227;
    uint32_t hash=2166136261u;
    int ink=0;
    for(int y=first_y;y<last_y;y++)for(int x=first_x;x<=last_x;x++) {
        uint16_t pixel=fb[y*240+x];
        hash=(hash^pixel)*16777619u;
        ink+=pixel==swap16(matrix_col());
    }
    CHECK(ink>0);
    return hash;
}
static void kick_amp_focus(int page)
{
    *page_of(V_PART) = page;
    for (int theme = 0; theme < 2; theme++) {
        palette_set(theme ? 5 : 0);
        draw_main();
        draw_knobs();
        uint16_t focus = swap16(SOUND_AMBER);
        for (int y=71; y<79; y++) {
            CHECK(fb[y * 240 + 6] == focus);
            CHECK(fb[y * 240 + 7] == focus);
            CHECK(fb[y * 240 + 100] == swap16(SOUND_BASE));
        }
        CHECK(fb[70 * 240 + 6] != focus);
        CHECK(fb[79 * 240 + 6] != focus);
        CHECK(fb[95 * 240 + 220] != focus);
    }
    palette_set(0);
}
static void physical_amp_caption(int ep)
{
 static const int raw[3]={0,64,127};
 /* 909 SD on screen (level_time==0): leftover "D nn%" is not drawn.
  * DECAY and the committed time stay, as on the kick of the same AMP. */
 uint16_t slot[120*12], decay[80*16];
 for(int theme=0;theme<2;theme++)for(int i=0;i<3;i++){
  proj.set.palette=theme?5:0;palette_set(proj.set.palette);CHECK(ui_theme_light==(unsigned)theme);ui.touched=-1;pref_set(pg.r[ep][0],raw[i]);
  char label[32]; dv_readout(label,pg.r[ep][0],raw[i]);
  int vx=232-tw(&FONT_T,label);
  cv_begin(240,82,C_BLACK);draw_adsr_inline(ep,1,4,69,0);
  for(int y=0;y<12;y++)memcpy(slot+y*120,cv_px+(y+12)*240,120*sizeof(uint16_t));
  for(int y=0;y<16;y++)memcpy(decay+y*80,cv_px+(y+4)*240+vx-40,80*sizeof(uint16_t));
  char dlab[32];
  physical_stage_label(dlab,0,'D',raw[i]);
  cv_begin(240,82,C_BLACK);text_c(75,12,&FONT_T,dlab,SOUND_GRAY);
  /* cv_px stores swap16(C_BLACK), which is not 0. Background is not the D letter. */
  uint16_t bg=cv_px[0];
  int d_present=0;
  for(int y=0;y<12;y++)for(int x=0;x<120;x++){
   uint16_t want=cv_px[(y+12)*240+x];
   if(want!=bg && slot[y*120+x]==want) d_present=1;
  }
  if(d_present) fprintf(stderr,"AMP_LEFTOVER_D_CAPTION_PRESENT\n");
  CHECK(!d_present);
  cv_begin(240,82,C_BLACK);
  cv_text(vx,4,&FONT_T,label,SOUND_GRAY);
  text_r(vx-5,4,&FONT_T,"DECAY",SOUND_GRAY);
  int decay_ok=1;
  for(int y=0;y<16;y++)for(int x=0;x<80;x++){
   uint16_t want=cv_px[(y+4)*240+vx-40+x];
   if(want!=bg && want!=decay[y*80+x]) decay_ok=0;
  }
  if(!decay_ok) fprintf(stderr,"AMP_DECAY_CAPTION_MISSING\n");
  CHECK(decay_ok);
 }
 proj.set.palette=0;palette_set(0);
}
int main(void){
 drum909_amp_snapshot v;CHECK(!engine_drum909_amp_view(-1,&v));CHECK(!engine_drum909_amp_view(DR_LT,&v));CHECK(!engine_drum909_amp_view(DR_BD,0));
 for(int voice=DR_BD;voice<=DR_SD;voice++){
  setup(V_PART,PART_909);ui.sel[PART_909]=voice;build_pages();
  int ep=-1,seen[NPARAMS_MAX]={0};
  for(int p=0;p<pg.n;p++)for(int k=0;k<4;k++){
   pref_t r=pg.r[p][k];if(r.kind!=R_ENG||r.a!=T_909||r.b!=voice)continue;
   CHECK(r.c<NPARAMS_MAX);seen[r.c]++;
   if(drum_amp_ref(r)){CHECK(ep<0);ep=p;CHECK(adsr_row(p));for(int j=1;j<4;j++)CHECK(pg.r[p][j].kind==R_NONE);}
   else CHECK(!adsr_row(p));
  }
  CHECK(ep>=0);physical_amp_caption(ep);
  if (voice == DR_BD) kick_amp_focus(ep);
  for(int i=0;i<engine_nparams(T_909,voice);i++){
   const x0x_param_t *d=engine_param(T_909,voice,i);
   if(name_is(d,"Drive")||name_is(d,"Dist")||name_is(d,"Level")||name_is(d,"Pan")||name_is(d,"Rev")||name_is(d,"Dly"))continue;
   CHECK(seen[i]==1); /* no lost Tune/Attack/Pitch/Snappy controls */
  }
  pref_t r=pg.r[ep][0];pref_set(r,0);tick_ms(12);uint32_t lo=graph_hash(ep);
  if(!getenv("DRUM_GRAPH_STATIC"))pref_set(r,127);tick_ms(12);CHECK(graph_hash(ep)!=lo);
  CHECK(engine_drum909_amp_view(voice,&v));CHECK(v.target_decay_ms>0);
  uint32_t idle=graph_hash(ep);engine_drum(PART_909,voice,1);tick_ms(8);
  CHECK(engine_drum909_amp_view(voice,&v));CHECK(v.active);CHECK(v.target_hold_ms==(voice==DR_BD?40.0f:0.0f));CHECK(v.hold_active||v.ramp_valid);CHECK(graph_hash(ep)!=idle);
  uint32_t first=graph_hash(ep);tick_ms(8);CHECK(graph_hash(ep)!=first);
  tick_ms(74);
  CHECK(engine_drum909_amp_view(voice,&v));CHECK(v.ramp_valid);float latched=v.ramp_samples;
  pref_set(r,0);tick_ms(8);CHECK(engine_drum909_amp_view(voice,&v));CHECK(v.ramp_valid);CHECK(v.ramp_samples==latched);CHECK(v.target_decay_ms<v.ramp_samples/44.1f);
  /* A target edit must not jump the sounding ramp cursor onto the next-note
   * preview. Check the actual last-returned sample's native counter position. */
  float maximum=0;CHECK(drum909_param_si(voice,r.c,127,&maximum)==X0X_U_MS);
  float elapsed=(voice==DR_BD?40.0f:0.0f)+(v.ramp_ticks-v.ramp_left-1)/44.1f;
  int px=13+(int)(214*elapsed/(maximum+v.target_hold_ms)+.5f);
  int py=68-(int)(v.raw_level*42+.5f);
  (void)graph_hash(ep);CHECK(cv_px[(py-1)*240+px-1]==swap16(SOUND_INK));

  pref_set(r,0);tick_ms(8);uint32_t screen_lo=screen_curve(ep,voice);
  pref_set(r,127);tick_ms(8);CHECK(screen_curve(ep,voice)!=screen_lo);
  pref_set(r,64);tick_ms(8);engine_drum(PART_909,voice,1);tick_ms(8);
  *page_of(V_PART)=ep;draw_header();draw_main();draw_knobs();draw_footer();shot(voice==DR_BD?"drum-bd-envelope":"drum-sd-envelope");
 }
 printf("BD/SD true amp graph and partition: %u checks PASS; other roles NOT QUALIFIED\n",checks);
}
