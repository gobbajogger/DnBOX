#define SMC_UI_MAIN smc_fixture_main
#include "/workspace/fw-ux/tests/host/smc_ui_test.c"
#include <stdarg.h>
static int L;
static void theme(void){proj.set.palette=L?5:0;palette_set(proj.set.palette);}
static void snap(const char *fmt, ...){char n[160],m[200];va_list ap;va_start(ap,fmt);vsnprintf(n,sizeof n,fmt,ap);va_end(ap);
 snprintf(m,sizeof m,"%s-%s",n,L?"light":"dark");memset(blit_hash,0,sizeof blit_hash);memset(cv_tile_valid,0,sizeof cv_tile_valid);ui_frame();shot(m);}
static void page(int view,int part,int p){setup(view,part);theme();*page_of(view)=(uint8_t)p;build_pages();ui.touched=-1;ui_frame();}
static void touch(int k){ui.touched=k;ui.touch_view=ui.view;ui.touch_part=ui.part;ui.touch_page=(uint8_t)cur_page();ui.touch_until=plat_ms()+5000;}
int main(void){
 for(L=0;L<2;L++){
  /* item 1: readouts, look2 setup (plus the same page without the readout) */
  static const struct{int v,k;const char*n;}R[]={{V_FX,0,"fx-k1"},{V_FX,1,"fx-k2"},{V_HOME,4,"home-tempo"},{V_GLO,0,"glo-k1"},{V_SONG,0,"song-k1"},{V_SEQ,0,"seq-k1"},{V_PERF,0,"perf-k1"},{V_MIX,0,"mix-k1"},{V_GEN,1,"gen-k2"},{V_GEN,0,"brkgen-k1"},{V_SEQ,1,"seq303-k2"},{V_MIX,1,"mix-k2"},{V_MIX,4,"mix-tempo"}};
  for(unsigned i=0;i<sizeof R/sizeof*R;i++){
   int part=!strcmp(R[i].n,"brkgen-k1")?PART_BRK:(R[i].v==V_GEN||!strcmp(R[i].n,"seq303-k2"))?PART_303A:PART_909;
   page(R[i].v,part,0); snap("r2i1-%s-none",R[i].n);
   page(R[i].v,part,0); ui.touched=R[i].k;ui.touch_view=ui.view;ui.touch_until=plat_ms()+5000; snap("r2i1-readout-%s",R[i].n);
  }
  /* item 3: bare V_GLO (the look2 fixture) vs the real GLOBAL route */
  page(V_GLO,PART_909,0); snap("r2i3-bare-glo-none"); printf("bare V_GLO overlay=%d list_n=%d L=%d\n",ui.overlay,ui.list_n,L);
  page(V_GLO,PART_909,0); now_ms+=250; snap("r2i3-bare-glo-none-t250");
  page(V_GLO,PART_909,0); now_ms+=500; snap("r2i3-bare-glo-none-t500");
  setup(V_HOME,PART_909);theme();button_tap(B_GLO);printf("real GLOBAL view=%d overlay=%d L=%d\n",ui.view,ui.overlay,L);
  snap("r2i3-real-global-none"); touch(0); snap("r2i3-real-global-k1"); touch(4); snap("r2i3-real-global-tempo");
  for(int pg2=0;pg2<8;pg2++){ setup(V_MIX,PART_909);theme();*page_of(V_MIX)=(uint8_t)pg2;build_pages();if(pg2>=pg.n)break;ui.touched=-1;snap("r2i1-mixp%d-none",pg2);
    setup(V_MIX,PART_909);theme();*page_of(V_MIX)=(uint8_t)pg2;build_pages();touch(2);snap("r2i1-readout-mixp%d",pg2);}
  /* item 2: BREAK SEQ list footer, every row */
  setup(V_SEQ,PART_BRK);theme();build_pages();button_tap(B_SEL);CHECK(ui.overlay==O_LIST);
  for(int r=0;r<ui.list_n;r++){ if(list_skip(r))continue; ui.list_sel=(uint8_t)r; ui.list_top=(uint8_t)(r>5?r-5:0); snap("r2i2-brk-seq-list-row%02d",r);}
  page(V_SEQ,PART_BRK,0); snap("r2i2-brk-seq-page"); page(V_SEQ,PART_BRK,0); ui.help=1; held_btn=ui.btn=1; snap("r2i2-brk-seq-help1");
  setup(V_SEQ,PART_303B);theme();build_pages();button_tap(B_SEL);snap("r2i2-miami-seq-list");
  setup(V_SEQ,PART_909);theme();build_pages();button_tap(B_SEL);snap("r2i2-909-seq-list");
 }
 puts("PASS paint2");return 0;}
