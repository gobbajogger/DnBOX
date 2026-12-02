/* MIX p1 (909) / p2 (808): selected strip first, middle, last; none and k0; dark and light.
 * Extends paint-readout.c for the used last-strip state. Does not live in the repo.
 *   cd /workspace/fw-ux
 *   export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
 *   RO_SHOTS=<outdir> SMC_UI_TEST_FILE=<this file> SMC_UI_OUT=<scratch, executable fs> sh tests/host/smc_ui_test.sh
 * Names: ro-mix-p{1,2}-sel{0,mid,last}-{none,k0}-{dark,light}.png
 */
#define SMC_UI_MAIN smc_fixture_main
#include "/workspace/fw-ux/tests/host/smc_ui_test.c"
static int L;
static void theme(void){proj.set.palette=L?5:0;palette_set(proj.set.palette);}
static void snap(const char *n){
  char m[200];
  snprintf(m,sizeof m,"%s-%s",n,L?"light":"dark");
  memset(blit_hash,0,sizeof blit_hash);
  memset(cv_tile_valid,0,sizeof cv_tile_valid);
  ui_frame();
  shot(m);
}
static void touch_k0(void){
  ui.touched=0;ui.touch_view=ui.view;ui.touch_part=ui.part;
  ui.touch_page=(uint8_t)cur_page();ui.touch_until=plat_ms()+5000;
}
static void open_mix(int p){
  setup(V_MIX,PART_909); /* same as paint-readout.c's mix shots */
  theme();
  *page_of(V_MIX)=(uint8_t)p;
  build_pages();
  ui.touched=-1;
  ui_frame();
}
int main(void){
  int shots=0;
  if(getenv("RO_SHOTS"))setenv("SMC_UI_SHOTS",getenv("RO_SHOTS"),1);
  const int SIDX[3]={0, NDRUM/2, NDRUM-1}; /* 0, mid (5 of 0..10), last (10) */
  const char *SNAME[3]={"0","mid","last"};
  for(int p=1;p<=2;p++){
    open_mix(p);
    int dm=drum_mix_page();
    int defsel=dm>=0?(int)ui.sel[dm]:-1;
    printf("EXISTING ro-mix-p%d: after setup(V_MIX,PART_909)+page %d, drum_mix_page=%d NDRUM=%d default ui.sel[dm]=%d title=%s knobs k0.kind=%d\n",
           p,p,dm,NDRUM,defsel,pg.title[cur_page()]?pg.title[cur_page()]:"",
           (dm>=0 && pg.n>0)?pg.r[cur_page()][0].kind:-1);
    if(dm<0){puts("FAIL not a drum mix page");return 1;}
    if(dm!=(p-1)){printf("FAIL expected kit %d\n",p-1);return 1;}
  }
  for(L=0;L<2;L++)
    for(int p=1;p<=2;p++)
      for(int si=0;si<3;si++){
        int sel=SIDX[si];
        const char *sn=SNAME[si];
        char base[80];
        int dm;
        open_mix(p);
        dm=drum_mix_page();
        ui.sel[dm]=(uint8_t)sel;
        build_pages();
        ui.touched=-1;
        snprintf(base,sizeof base,"ro-mix-p%d-sel%s-none",p,sn);
        snap(base); shots++;
        printf("SHOT %s-%s sel_index=%d dm=%d n=%d k0.kind=%d\n",base,L?"light":"dark",sel,dm,NDRUM,pg.r[cur_page()][0].kind);
        open_mix(p);
        dm=drum_mix_page();
        ui.sel[dm]=(uint8_t)sel;
        build_pages();
        if(pg.n<=0||pg.r[cur_page()][0].kind==R_NONE){puts("FAIL no k0");return 1;}
        touch_k0();
        snprintf(base,sizeof base,"ro-mix-p%d-sel%s-k0",p,sn);
        snap(base); shots++;
        printf("SHOT %s-%s sel_index=%d dm=%d n=%d\n",base,L?"light":"dark",sel,dm,NDRUM);
      }
  printf("painted %d frames mid=%d last=%d NDRUM=%d\n",shots,NDRUM/2,NDRUM-1,NDRUM);
  puts("PASS paint-mixsel");
  return 0;
}
