/* Paints every used knob-readout state, with and without the readout, dark and light.
 * Reusable by a recapture worker:
 *   cd /workspace/fw-ux
 *   export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
 *   RO_SHOTS=<outdir> SMC_UI_TEST_FILE=<this file> SMC_UI_OUT=<scratch, executable fs> sh tests/host/smc_ui_test.sh
 * (smc_ui_test.sh points SMC_UI_SHOTS at SMC_UI_OUT; RO_SHOTS wins here, so /dev/shm can hold the frames)
 * Names: ro-<view>-<part>-p<page>[-live]-<none|k0..k3|tempo>-<dark|light>.png
 * Page 0 gets all four knobs and the tempo knob (4); other pages get knob 0 (the first non-empty one). */
#define SMC_UI_MAIN smc_fixture_main
#include "/workspace/fw-ux/tests/host/smc_ui_test.c"
#include <stdarg.h>
static int L;
static void theme(void){proj.set.palette=L?5:0;palette_set(proj.set.palette);}
static void snap(const char *fmt, ...){char n[160],m[200];va_list ap;va_start(ap,fmt);vsnprintf(n,sizeof n,fmt,ap);va_end(ap);
 snprintf(m,sizeof m,"%s-%s",n,L?"light":"dark");memset(blit_hash,0,sizeof blit_hash);memset(cv_tile_valid,0,sizeof cv_tile_valid);ui_frame();shot(m);}
static void touch(int k){ui.touched=k;ui.touch_view=ui.view;ui.touch_part=ui.part;ui.touch_page=(uint8_t)cur_page();ui.touch_until=plat_ms()+5000;}
static void open_page(int view,int part,int p,int live){setup(view,part);theme();*page_of(view)=(uint8_t)p;ui.home_live=(uint8_t)live;build_pages();ui.touched=-1;ui_frame();}
int main(void){
 static const struct{int view,part;const char*n;}S[]={
  {V_HOME,PART_909,"home"},{V_FX,PART_909,"fx"},{V_MIX,PART_909,"mix"},{V_SONG,PART_909,"song"},
#if X0X_UI_PERF
  {V_PERF,PART_909,"perf"},
#endif
  {V_SEQ,PART_909,"909seq"},{V_SEQ,PART_808,"808seq"},{V_SEQ,PART_303A,"303seq"},{V_SEQ,PART_303B,"303Bseq"},
  {V_GEN,PART_303A,"303gen"},{V_GEN,PART_303B,"303Bgen"},{V_GEN,PART_BRK,"brkgen"},{V_SEQ,PART_BRK,"brkseq"},
  {V_PART,PART_909,"909part"},{V_PART,PART_303A,"303part"},{V_PART,PART_BRK,"brkpart"}};
 int shots=0;
 if(getenv("RO_SHOTS"))setenv("SMC_UI_SHOTS",getenv("RO_SHOTS"),1);
 for(L=0;L<2;L++)
  for(unsigned s=0;s<sizeof S/sizeof*S;s++)
   for(int live=0;live<=(S[s].view==V_HOME);live++){
    open_page(S[s].view,S[s].part,0,live);
    int np=pg.n>0?pg.n:1;
    for(int p=0;p<np;p++){
     open_page(S[s].view,S[s].part,p,live);
     snap("ro-%s-p%d%s-none",S[s].n,p,live?"-live":"");shots++;
     for(int k=0;k<5;k++){
      if(k==4&&!(S[s].view==V_HOME&&p==0))continue;
      if(k>0&&k<4&&p>0)continue;
      open_page(S[s].view,S[s].part,p,live);
      if(k<4&&(pg.n<=0||pg.r[cur_page()][k].kind==R_NONE))continue;
      touch(k);
      snap("ro-%s-p%d%s-%s",S[s].n,p,live?"-live":"",k==4?"tempo":(char[3]){'k','0'+k,0});shots++;
     }
    }
   }
 printf("painted %d frames\n",shots);
 puts("PASS paint-readout");return 0;}
