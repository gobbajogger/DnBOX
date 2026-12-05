/* Real production BREAK outline, controls and step locks. */
static unsigned raster_rows;
static int key_during_lower_band;
static void dense_xfer(unsigned x,unsigned y,unsigned w,unsigned h);
#define cv_commit_rect(region,x,y) cv_tape_commit_whole_main()
#define SMC_UI_MAIN retained_fixture_main
#include "smc_ui_test.c"
#undef cv_commit_rect

static unsigned collect, transfers, main_transfers, band_mask;
static uint64_t order;
static void dense_xfer(unsigned x,unsigned y,unsigned w,unsigned h)
{
    if(!collect)return;
    CHECK(w&&h&&x+w<=240&&y+h<=240);
    if(y>=MAIN_Y&&y<KNOB_Y){
        CHECK(y+h<=KNOB_Y);
        main_transfers++;
        band_mask|=y<MAIN_Y+BAND_H?1u:2u;
    }
    order=(order^(x|((uint64_t)y<<8)|((uint64_t)w<<16)|((uint64_t)h<<24)))*
          UINT64_C(1099511628211);
    ++transfers;
}
static uint64_t break_pixels(void)
{
    uint64_t h=UINT64_C(14695981039346656037);
    for(unsigned n=0;n<sizeof fb/sizeof *fb;n++)
        h=(h^fb[n])*UINT64_C(1099511628211);
    return h;
}
static int chosen_slot, chosen_page, lit;
static void seed_break(unsigned light)
{
    int32_t pcm[512];
    uint8_t peaks[232];
    setup(V_PART,PART_BRK);
    load_force=0;
    engine_guard_enable(0);
    pref_t palette=PR(R_PALETTE,0,0,0);
    pref_set(palette,light?5:0);
    CHECK(ui_theme_light==(int)light);
    ui.help=0;ui.overlay=O_NONE;ui.dirty=0;
    ui.touched=-1;ui.msg_until=ui.touch_until=0;
    brkpart_t *bp=&cur_pat()->brk;
    bp->slice_mode=15; /* 32 in A and B */
    bp->rate=RATE_16;
    bp->steps=0xffff;
    for(unsigned j=0;j<16;j++)bp->slice[j]=(uint8_t)(17+j);
    const int nslots=engine_brk_nslots();
    CHECK(nslots==2); /* exact factory header is asserted in the runner */
    chosen_slot=-1;chosen_page=-1;lit=0;
    for(int slot=0;slot<nslots;slot++){
        bp->slot_a=bp->slot_b=(uint8_t)slot;
        engine_brk_loops();
        engine_brk_flush();
        CHECK(engine_brk_count(0)==32);
        CHECK(engine_brk_outline_snapshot(0,peaks,232,0));
        for(int page=0;page<4;page++){
            int count=0;
            for(int x=0;x<222;x++)
                count+=peaks[(page*8*232+x*8*232/222)/32]*21/255!=0;
            if(count>lit){lit=count;chosen_slot=slot;chosen_page=page;}
        }
    }
    CHECK(chosen_slot>=0 && chosen_page>=0 && lit>=100);
    bp->slot_a=bp->slot_b=(uint8_t)chosen_slot;
    engine_brk_loops();
    engine_brk_flush();
    ui.brk_page=(uint8_t)chosen_page;
    ui.outline_ok=0;
    /* Complete project boot/queued control updates before the live hit. */
    for(unsigned i=0;i<8;i++)engine_render(pcm,256);
    CHECK(!SEQ_PART_OFF(&seq,TRK_BRK));
    engine_brk_live(32+chosen_page*8+4,1);
    engine_render(pcm,256); /* Consume the real input queue without an intervening UI draw. */
    CHECK(engine_brk_held()&(1u<<(chosen_page*8+4)));
}
static void observe_break(unsigned light,unsigned phase,int force)
{
    if(phase==2){
        set_view(V_SEQ);build_pages();ui.brk_page=(uint8_t)chosen_page;
        int lane=motion_alloc(proj.arr.lane,seq.ppat[PART_BRK],PART_BRK,T_MIX,PART_BRK,MX_PAN);
        CHECK(lane>=0);
        for(unsigned step=0;step<16;step++)proj.arr.lane[lane].val[step]=64;
        CHECK(lock_marks(-1,-1,0)==0xffffu);
    }
    if(phase==3){
        int32_t pcm[512];
        engine_brk_live(32+chosen_page*8+4,0);
        engine_brk_live(32+chosen_page*8+6,1);
        engine_render(pcm,256);
    }
    int slice,bank,div,running;
    engine_brk_state(&slice,&bank,&div,&running);
    CHECK(engine_brk_count(0)==32 && bank==0 && slice==chosen_page*8+(phase==3?6:4));
    CHECK(engine_brk_held()&(1u<<slice));
    const unsigned rejects=cv_tape_rejects;
    const uint64_t before=break_pixels();
    dense_used=dense_joint=dense_bulk=transfers=main_transfers=band_mask=0;
    order=UINT64_C(14695981039346656037);
    if(force||!phase){
        memset(blit_hash,0,sizeof blit_hash);
        memset(cv_tile_valid,0,sizeof cv_tile_valid);
    }
    collect=1;ui_frame();collect=0;
    const uint64_t after=break_pixels();
    printf("BREAK %u %u %d %d %d %d %d %u %u %u %u %016llx %016llx\n",
           light,phase,force,chosen_slot,chosen_page,lit,slice,cv_tape_rejects-rejects,
           dense_used,dense_joint,dense_bulk,(unsigned long long)order,(unsigned long long)after);
    fflush(stdout);
    CHECK(cv_tape_rejects==rejects && dense_used && dense_joint<=DENSE_SEQ_CAP);
    CHECK(ui.outline_ok && ui.outline_slot==chosen_slot && ui.brk_page==chosen_page);
    int actual=0;
    for(int x=0;x<222;x++)
        actual+=ui.outline[(chosen_page*8*232+x*8*232/222)/32]*21/255!=0;
    CHECK(actual==lit && ui.part==PART_BRK && (ui.view==(phase<2?V_PART:V_SEQ)));
    if(force||!phase)CHECK(band_mask==3 && dense_bulk==576);
    if(!force&&phase==1)CHECK(!main_transfers && after==before);
    if(phase>=2)CHECK(transfers && after!=before);
}
int main(int argc,char **argv)
{
    CHECK(argc==2);
    const int force=!strcmp(argv[1],"force");
    CHECK(force||!strcmp(argv[1],"warm"));
    _Static_assert(CV_TAPE_THIN && CV_TAPE_DMA_OVERLAY,"pinned thin BREAK profile");
    for(unsigned light=0;light<2;light++){
        seed_break(light);
        for(unsigned phase=0;phase<4;phase++)observe_break(light,phase,force);
    }
    fprintf(stderr,"BREAK_SUMMARY checks=%u rejects=%u\n",checks,cv_tape_rejects);
    CHECK(!cv_tape_rejects);
    return 0;
}
