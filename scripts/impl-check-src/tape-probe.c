/* Device-path probe: one readout frame through the production small-canvas / tape /
 * thin / DMA path (TAPE=1) or the plain host canvas (TAPE=0); raw fb dumped.
 * usage: test CASE OUTFILE   (CASE indexes S[] below, *2 + touched) */
#define CHICAGO_PRESENTATION_NO_MAIN
#include "chicago_presentation_test.c"
static void tp_frame(void){ audio_due_ms=now_ms; ui_due=now_ms; memset(blit_hash,0,sizeof blit_hash); run_ms(16); }
int main(int argc,char **argv)
{
    static const struct{int view,part,page,live;}S[]={
        {V_GEN,PART_BRK,0,0},{V_MIX,PART_909,1,0},{V_MIX,PART_909,2,0},{V_HOME,PART_909,0,0},{V_HOME,PART_909,0,1},
        {V_FX,PART_909,0,0},{V_SEQ,PART_909,0,0},{V_SEQ,PART_303A,0,0},{V_GEN,PART_303A,0,0},{V_MIX,PART_909,0,0},
        {V_SONG,PART_909,0,0},{V_GEN,PART_BRK,1,0}};
    CHECK(argc==3);
    int c=atoi(argv[1]), s=c/2, t=c%2;
    if(s>=(int)(sizeof S/sizeof*S)) return 2;
    boot(); load_force=0; run_ms(50); engine_guard_enable(0);
    ui.overlay=O_NONE; ui.help=0; ui.part=S[s].part; set_view(S[s].view); build_pages();
    *page_of(S[s].view)=(uint8_t)S[s].page; ui.home_live=(uint8_t)S[s].live; build_pages();
    ui.touched=-1; tp_frame();
    if(t){ ui.touched=0; ui.touch_view=ui.view; ui.touch_part=ui.part; ui.touch_page=(uint8_t)cur_page(); ui.touch_until=plat_ms()+5000; }
    tp_frame(); tp_frame();
    FILE *f=fopen(argv[2],"wb"); fwrite(fb,2,240*240,f); fclose(f);
    fprintf(stderr,"case %d view %d part %d page %d touched %d\n",c,ui.view,ui.part,cur_page(),ui.touched);
    return 0;
}
