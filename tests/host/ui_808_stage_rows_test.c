/* 808 HANDCLAP uses the standard 808 SOUND/KIT/AMP page (same layout language as
 * HIGH TOM / SNARE): captions TUNE ATTACK TYPE DECAY, KIT ACCENT, the voice's
 * own lower envelope and 16-step lane. No bespoke MARACAS/CLAP stage rows. */
#define SMC_UI_MAIN retained_fixture_main
#include "smc_ui_test.c"
/* Locate text ink anywhere in a band: every ink pixel of the rendered string
 * must be one colour in fb, and that colour must differ from the bbox background. */
static int find_text(const felucca_font_t *f,const char *text,int y0,int y1,int *fx,int *fy){
 static uint16_t mask[240*24];int w=tw(f,text),h=f->h;if(w<=0||w>240||h>24)return 0;
 cv_begin(240,24,0);cv_text(0,0,f,text,0xFFFF);memcpy(mask,cv_px,sizeof mask);
 for(int y=y0;y<=y1-h && y+h<=240;y++)for(int x=0;x+w<=240;x++){
  int ok=1;uint16_t c=0;
  for(int yy=0;yy<h&&!c;yy++)for(int xx=0;xx<w;xx++)if(mask[yy*240+xx]==0xFFFF){c=fb[(y+yy)*240+x+xx];if(!c)c=1;break;}
  for(int yy=0;yy<h&&ok;yy++)for(int xx=0;xx<w;xx++){uint16_t p=fb[(y+yy)*240+x+xx];
   if((mask[yy*240+xx]==0xFFFF)!=(p==c)){ok=0;break;}}   /* exact glyph: ink where the mask is, nowhere else */
  if(ok){if(fx)*fx=x;if(fy)*fy=y;return 1;}
 }
 return 0;
}
static void need(const felucca_font_t *f,const char *text,int y0,int y1,int *fx,int *fy){
 if(!find_text(f,text,y0,y1,fx,fy))fprintf(stderr,"CLAP_STANDARD_TEXT_MISSING %s\n",text);
 CHECK(find_text(f,text,y0,y1,fx,fy));
}
static void absent(const char *text){
 if(find_text(&FONT_T,text,0,240,0,0))fprintf(stderr,"CLAP_FOREIGN_STAGE_TEXT %s\n",text);
 CHECK(!find_text(&FONT_T,text,0,240,0,0));
}
static void draw_screen(void){draw_header();draw_main();draw_knobs();draw_footer();}
static void settle_stage(void){int32_t audio[512];for(int i=0;i<12;i++)engine_render(audio,256);}
static void select_voice(int v){ui.sel[PART_808]=v;build_pages();settle_stage();}
static int step_row(void){
 for(int y=120;y<236;y++){int ok=1;for(int yy=0;yy<4&&ok;yy++)for(int x=23;x<34;x++)if(fb[(y+yy)*240+x]!=swap16(SOUND_LINE)){ok=0;break;}
  if(ok&&fb[(y-1)*240+28]!=swap16(SOUND_LINE)&&fb[(y+4)*240+28]!=swap16(SOUND_LINE))return y;}
 return -1;
}
static void test_steps(void){
 dpart_t *dp=&cur_pat()->drum[PART_808];dp->len=17;ui.spage=1;memset(dp->hit[D8_CP],0,sizeof dp->hit[D8_CP]);sm_set(dp->hit[D8_CP],16);
 for(int playing=0;playing<2;playing++){seq.playing=playing;eng_step[TRK_DRUM+PART_808]=16;draw_screen();
  int sy=step_row();if(sy<0)fprintf(stderr,"STEP_LANE_MISMATCH row\n");CHECK(sy>0);
  for(int c=0;c<16;c++){uint16_t expected=c?SOUND_LINE:playing?C_WHITE:part_col();for(int y=sy;y<sy+4;y++)for(int x=9+c*14;x<20+c*14;x++){if(fb[y*240+x]!=swap16(expected))fprintf(stderr,"STEP_LANE_MISMATCH\n");CHECK(fb[y*240+x]==swap16(expected));}}
 }
 seq.playing=0;ui.spage=0;dp->len=16;
}
int main(void){
 setup(V_PART,PART_808);seq.playing=0;engine_guard_enable(0);settle_stage();
 pref_set(PR(R_ENG,T_808,D8_CP,4),0);pref_set(PR(R_ENG,T_808,D8_CP,3),32);pref_set(PR(R_ENG,T_808,D8_CP,2),64);settle_stage();
 select_voice(D8_CP);
 /* knobs keep their meaning: TUNE ATTACK TYPE DECAY */
 CHECK(pg.r[0][0].c==1 && pg.r[0][1].c==3 && pg.r[0][2].c==4 && pg.r[0][3].c==2);
 for(int light=0;light<2;light++){
  pref_set(PR(R_PALETTE,0,0,0),light?5:0);
  int tx[2],ty[2],kx[2],ky[2];
  /* reference: 808 HIGH TOM's standard page */
  select_voice(D8_HT);draw_screen();need(&FONT_T,"SOUND",20,80,&tx[0],&ty[0]);need(&FONT_T,"KIT",60,160,&kx[0],&ky[0]);
  select_voice(D8_CP);draw_screen();
  need(&FONT_T,"SOUND",20,80,&tx[1],&ty[1]);need(&FONT_T,"KIT",60,160,&kx[1],&ky[1]);
  if(tx[0]!=tx[1]||ty[0]!=ty[1]||kx[0]!=kx[1]||ky[0]!=ky[1])fprintf(stderr,"CLAP_LAYOUT_DIFFERS_FROM_808_TOM\n");
  CHECK(tx[0]==tx[1]&&ty[0]==ty[1]&&kx[0]==kx[1]&&ky[0]==ky[1]);
  static const char *const caps[]={"TUNE","ATTACK","TYPE","DECAY"};
  int prev=-1;
  for(int k=0;k<4;k++){int x,y;need(&FONT_T,caps[k],30,80,&x,&y);CHECK(x>prev);prev=x;}  /* left to right, one bank */
  need(&FONT_T,"ACCENT",60,170,0,0);
  need(&FONT_T,"TAIL ENV",100,200,0,0);
  need(&FONT_T,"HANDCLAP 808/7",100,200,0,0);
  /* one value per control, the same string as the list/SMC readout */
  {char page[24],num[16],unit[8];pref_t r=pg.r[0][1];dv_readout(page,r,matrix_value(r));pref_value(r,num,unit);
   char joined[24];snprintf(joined,sizeof joined,"%s%s",num,unit);CHECK(!strcmp(page,joined));need(&FONT_S,page,40,120,0,0);}
  need(&FONT_S,"CLAP",40,120,0,0);
  absent("MARACAS AD");absent("CLAP DECAY");absent("MARACAS ATTACK");
  char name[64];snprintf(name,sizeof name,"clap-standard-808-page-theme%d",light);shot(name);
 }
 /* drawing never mutates the engine's curve */
 {drum_curve_t before,after;engine_drum808_param_curve(D8_CP,3,&before);draw_screen();engine_drum808_param_curve(D8_CP,3,&after);CHECK(!memcmp(&before,&after,sizeof before));}
 test_steps();
 puts("PASS 808 HANDCLAP uses the standard 808 SOUND/KIT/AMP page");return 0;
}
