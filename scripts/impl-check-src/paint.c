#define SMC_UI_MAIN smc_fixture_main
#include "/workspace/fw-ux/tests/host/smc_ui_test.c"
#include <stdarg.h>
static int L;
static void setpal(void){ proj.set.palette = L ? 5 : 0; palette_set(proj.set.palette); }
static void snap(const char *fmt, ...)
{
    char n[160], m[200]; va_list ap; va_start(ap, fmt); vsnprintf(n, sizeof n, fmt, ap); va_end(ap);
    snprintf(m, sizeof m, "%s-%s", n, L ? "light" : "dark");
    memset(blit_hash, 0, sizeof blit_hash); memset(cv_tile_valid, 0, sizeof cv_tile_valid);
    ui.touched = -1; ui.touch_until = 0; ui.msg_until = 0;
    ui_frame(); shot(m);
}
static void sethelp(int h){ ui.help=(uint8_t)h; held_btn = ui.btn = h ? (1u << (h - 1)) : 0; }
static void bass(int view,int part,unsigned kind){
    setup(view,part); setpal();
    CHECK(engine_bass_select_preset(part-PART_303A,kind,0,&proj.sound)==0);
    for(int b=0;b<12;b++){int32_t a[512];engine_render(a,256);}
    build_pages();
}
int main(void)
{
    for (L = 0; L < 2; L++) {
        /* 1,2: synth SEQ pages, page + help1 */
        for (unsigned kind=0;kind<4;kind++) for(int part=PART_303A;part<=PART_303B;part++){
            bass(V_SEQ,part,kind); int n=pg.n;
            for(int p=0;p<n && p<3;p++){
                bass(V_SEQ,part,kind); *page_of(V_SEQ)=(uint8_t)p; build_pages();
                snap("i12-seq-k%u-part%d-p%d-page",kind,part,p);
                sethelp(1); snap("i12-seq-k%u-part%d-p%d-help1",kind,part,p);
            }
        }
        /* 3: engine pages SJ6 (3) and Chicago (0) */
        for (unsigned kind=0;kind<4;kind+=3) for(int part=PART_303A;part<=PART_303B;part++){
            bass(V_PART,part,kind); int n=pg.n;
            for(int p=0;p<n;p++){ bass(V_PART,part,kind); *page_of(V_PART)=(uint8_t)p; build_pages(); snap("i3-eng-k%u-part%d-p%d",kind,part,p); }
        }
        /* 4,5,6,7: BREAK SEQ pages and helps */
        for(int p=0;p<3;p++){
            setup(V_SEQ,PART_BRK); setpal(); *page_of(V_SEQ)=(uint8_t)p; build_pages();
            snap("i4567-brk-seq-p%d-page",p);
            for(int h=1;h<=(p?2:NB);h++){ sethelp(h); snap("i4567-brk-seq-p%d-help%d",p,h); }
        }
        /* 6: RETRIG at low value, edges */
        for(int e=0;e<3;e++){
            setup(V_SEQ,PART_BRK); setpal(); *page_of(V_SEQ)=2; build_pages();
            for(int k=0;k<4;k++){ pref_t r=pg.r[2][k]; const x0x_param_t *d=pref_desc(r); if(d) pref_set(r, e==0?0: e==1? (d->max/20>0?d->max/20:1) : d->max); }
            snap("i6-brk-retrig-e%d-page",e);
            setup(V_SEQ,PART_BRK); setpal(); *page_of(V_SEQ)=1; build_pages();
            for(int k=0;k<4;k++){ pref_t r=pg.r[1][k]; const x0x_param_t *d=pref_desc(r); if(d) pref_set(r, e==0?0: e==1? (d->max/20>0?d->max/20:1) : d->max); }
            snap("i6-brk-groove-e%d-page",e);
        }
        /* 6: BREAK PART (loops) pages + help1 */
        { setup(V_PART,PART_BRK); setpal(); int n=pg.n;
          for(int p=0;p<n;p++){ setup(V_PART,PART_BRK); setpal(); *page_of(V_PART)=(uint8_t)p; build_pages(); snap("i6-brk-part-p%d-page",p); sethelp(1); snap("i6-brk-part-p%d-help1",p);} }
        /* 8: MIX */
        for(int part=0;part<NPARTS;part++){ setup(V_MIX,part); setpal(); int n=pg.n;
          for(int p=0;p<n;p++){ setup(V_MIX,part); setpal(); *page_of(V_MIX)=(uint8_t)p; build_pages(); snap("i8-mix-part%d-p%d",part,p);} }
        /* 9: SONG */
        { setup(V_SONG,0); setpal(); int n=pg.n;
          for(int p=0;p<n;p++){ setup(V_SONG,0); setpal(); *page_of(V_SONG)=(uint8_t)p; build_pages(); snap("i9-song-p%d",p);} }
        /* 10: modals */
        setup(V_HOME,PART_909); setpal(); ask(ACT_RESET,0,"RESET PROJECT","SAMPLES KEPT; EDITS LOST"); snap("i10-modal-0");
        setup(V_HOME,PART_909); setpal(); button_tap(B_GLO); ui.list_sel=4; button_tap(B_SEL);
        { int cr=-1; for(int r=0;r<ui.list_n;r++) if(list_rows[r].kind==R_ACT && list_rows[r].a==ACT_CLEAR_PAT) cr=r;
          CHECK(cr>=0); ui.list_sel=(uint8_t)cr; button_tap(B_SEL); CHECK(ui.overlay==O_ASK); snap("i10-modal-clear"); }
    }
    puts("PASS impl-check paint");
    return 0;
}
