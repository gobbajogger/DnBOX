/* Real thin HOME Patterns scene with explicit native-like arranger RAM seed. */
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
static uint64_t home_pixels(void)
{
    uint64_t h=UINT64_C(14695981039346656037);
    for(unsigned n=0;n<sizeof fb/sizeof *fb;n++)
        h=(h^fb[n])*UINT64_C(1099511628211);
    return h;
}
static void seed_home(unsigned light)
{
    setup(V_HOME,PART_909);load_force=0;
    engine_guard_enable(0);
    pref_t palette=PR(R_PALETTE,0,0,0);
    pref_set(palette,light?5:0);
    CHECK(pref_get(palette)==(light?5:0)&&ui_theme_light==(int)light);
    ui.home_live=0;ui.pbank=1;ui.help=0;ui.overlay=O_NONE;ui.dirty=0;
    ui.touched=-1;ui.msg_until=ui.touch_until=0;
    for(unsigned n=16;n<32;n++){
        pattern_t *p=&proj.pat[n];
        for(unsigned k=0;k<NKIT;k++){
            p->drum[k].len=16;
            memset(p->drum[k].hit,0,sizeof p->drum[k].hit);
            memset(p->drum[k].accent,0,sizeof p->drum[k].accent);
            for(unsigned j=0;j<16;j++) {
                sm_set(p->drum[k].hit[0],j);
                sm_set(p->drum[k].accent,j);
            }
        }
        for(unsigned k=0;k<2;k++){
            p->bass[k].len=16;
            for(unsigned j=0;j<16;j++)
                p->bass[k].step[j]=(bstep_t){48,G_NOTE|BS_ACCENT,96};
        }
        p->brk.steps=0xffff;
        for(unsigned part=0;part<NPARTS;part++)CHECK(part_used(p,part));
    }
    for(unsigned part=0;part<NPARTS;part++){
        seq.ppat[part]=16+part;seq.pcue[part]=24+part;
    }
    seq.chain_a=16;seq.chain_b=31;
}
static void observe_home(unsigned light,unsigned phase,int force)
{
    const unsigned frame=phase<2?16u:phase==2?32u:48u;
    if(phase==2)for(unsigned part=0;part<NPARTS;part++)seq.pcue[part]=31-part;
    const uint64_t before=home_pixels();
    ui.frame=frame;
    const unsigned rejects=cv_tape_rejects;
    dense_used=dense_joint=dense_bulk=transfers=main_transfers=band_mask=0;
    proof_old=proof_new=proof_n=proof_bound=proof_bytes=proof_captures=proof_tiles=0;
    order=UINT64_C(14695981039346656037);
    if(force||!phase){
        memset(blit_hash,0,sizeof blit_hash);
        memset(cv_tile_valid,0,sizeof cv_tile_valid);
    }
    collect=1;ui_frame();collect=0;
    const uint64_t after=home_pixels();
    printf("HOME %u %u %d %u %u %u %u %u %u %u %u %016llx %016llx\n",
           light,phase,force,frame,cv_tape_rejects-rejects,dense_used,dense_joint,
           dense_bulk,transfers,main_transfers,band_mask,
           (unsigned long long)order,(unsigned long long)after);
    fflush(stdout);
    CHECK(ui.frame==frame+1 && ui.view==V_HOME && !ui.home_live && ui.pbank==1);
    CHECK(cv_tape_rejects==rejects && dense_used && dense_joint<=DENSE_SEQ_CAP);
    CHECK(seq.chain_a==16 && seq.chain_b==31);
    if(force||!phase)CHECK(band_mask==3 && dense_bulk==576);
    if(!force&&phase==1)CHECK(!main_transfers && after==before);
    if(phase>=2)CHECK(main_transfers && after!=before);
    for(unsigned pos=0;pos<NPARTS;pos++){
        unsigned part=part_at(pos),y=MAIN_Y+38+pos*18;
        unsigned cue=phase<2?24+part:31-part, current=16+part;
        CHECK(seq.ppat[part]==current && seq_cue_of(&seq,part)==(int)cue);
        const unsigned x=HOME_X0+5+(cue-16)*12;
        CHECK(fb[y*240+x]==swap16(frame&16u?C_WHITE:UI_N_SIDE));
        CHECK(fb[y*240+HOME_X0+5+(current-16)*12]==swap16(PART_COL[part]));
        CHECK(fb[(y+14)*240+HOME_X0+5+15*12]==swap16(C_AMB));
    }
}
int main(int argc,char **argv)
{
    CHECK(argc==2);
    const int force=!strcmp(argv[1],"force");
    CHECK(force||!strcmp(argv[1],"warm"));
    _Static_assert(CV_TAPE_THIN && CV_TAPE_DMA_OVERLAY && NPAT>=32 && NSTEPS>=16,
                   "pinned thin home profile");
    for(unsigned light=0;light<2;light++){
        seed_home(light);
        for(unsigned phase=0;phase<4;phase++)observe_home(light,phase,force);
    }
    fprintf(stderr,"HOME_SUMMARY checks=%u rejects=%u\n",checks,cv_tape_rejects);
    CHECK(!cv_tape_rejects);
    return 0;
}
