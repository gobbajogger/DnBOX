/* SPDX-License-Identifier: GPL-3.0-only */
#define SMC_UI_MAIN unused_smc_ui_main
#include "smc_ui_test.c"
static void snap(const char *name){project_t *b=malloc(sizeof proj);CHECK(b);memcpy(b,&proj,sizeof proj);ui_frame();CHECK(!memcmp(b,&proj,sizeof proj));free(b);shot(name);}
static void drum_rows_use_r22_pictograms(void)
{
    for (int kit = 0; kit < NKIT; ++kit) {
        for (int light = 0; light < 2; ++light) {
            setup(V_SEQ,kit);
            palette_set(light ? 5 : 0);
            ui.sel[kit] = 0;
            dpart_t *drum = &cur_pat()->drum[kit];
            drum->len = 16;
            for (int v = 0; v < NDRUM; ++v)
                for (int step = v % 4; step < 16; step += 4)
                    sm_set(drum->hit[v],step);
            sm_set(drum->accent,0);
            ui_frame();

            for (int v = 0; v <= NDRUM; ++v) {
                cv_begin(240,11,C_BLACK);
                if (v == 0) {
                    uint16_t col = PART_COL[kit];
                    surface_panel(0,0,32,11,col,C_BLACK);
                }
                if (v == NDRUM)
                    ui_pictogram(11,1,UI_G_UP,1,C_WHITE);
                else
                    dv_body_pictogram(kit ? T_808 : T_909,v,-18,-11,.23f,0,v ? C_GRAY : C_BLACK);
                for (int y = 0; y < 11; ++y) {
                    int row = MAIN_Y + v * 11 + y;
                    if (memcmp(&cv_px[y*240],&fb[row*240],32 * sizeof(uint16_t)))
                        fprintf(stderr,"DRUM_SEQ_PICTOGRAM_MISMATCH kit=%d light=%d voice=%d row=%d\n",kit,light,v,y);
                    CHECK(!memcmp(&cv_px[y*240],&fb[row*240],32 * sizeof(uint16_t)));
                }
            }
            char name[48];
            snprintf(name,sizeof name,"seq-%s-%s",kit ? "808" : "909",light ? "light" : "dark");
            shot(name);
        }
    }
}

static void mute_marks_are_visible(void)
{
    const unsigned themes[] = {0, 5};
    for (unsigned i = 0; i < sizeof themes / sizeof themes[0]; ++i) {
        for (int part = PART_909; part <= PART_808; ++part) {
            setup(V_SEQ,part);
            palette_set(themes[i]);
            memset(cur_pat()->drum[part].hit,0,sizeof cur_pat()->drum[part].hit);
            ui.sel[part] = 0;
            seq.vmute = 3u << (part * NDRUM);
            ui_frame();
            CHECK(fb[(MAIN_Y+4)*240+2] == swap16(C_BLACK));
            CHECK(fb[(MAIN_Y+DROW+4)*240+2] == swap16(C_GRAY));
            shot(themes[i] ? (part == PART_909 ? "mute-909-light" : "mute-808-light") :
                             (part == PART_909 ? "mute-909-dark" : "mute-808-dark"));
            seq.vmute = 0;
            ui_frame();
            CHECK(fb[(MAIN_Y+DROW+4)*240+2] != swap16(C_GRAY));
        }
        setup(V_MIX,PART_909);
        palette_set(themes[i]);
        seq.mute = MUTE_MASK[PART_808];
        ui_frame();
        CHECK(fb[(MAIN_Y+33)*240+45] == swap16(C_GRAY));
        shot(themes[i] ? "mute-mix-light" : "mute-mix-dark");
        seq.mute = 0;
        ui_frame();
        CHECK(fb[(MAIN_Y+33)*240+45] != swap16(C_GRAY));
    }
}

static void master_readouts_share_a_layout(void)
{
    static uint16_t master[240 * BAND_H];
    for (int light = 0; light < 2; ++light) {
        setup(V_MIX, PART_909);
        pref_set(PR(R_PALETTE, 0, 0, 0), light ? 5 : 0);
        *page_of(V_MIX) = 3;
        build_pages();
        draw_main();
        memcpy(master, fb + 240 * (MAIN_Y + BAND_H), sizeof master);
        *page_of(V_MIX) = 4;
        build_pages();
        draw_main();
        CHECK(!memcmp(master, fb + 240 * (MAIN_Y + BAND_H), sizeof master));
    }
}

int main(void){
 drum_rows_use_r22_pictograms();
 /* Each sequencer cell is a crisp rectangle with its hit/empty color. */
 setup(V_SEQ,PART_909);
 ui.sel[0]=0;
 dpart_t *drum=&cur_pat()->drum[0];
 drum->len=16;
 memset(drum->hit[0],0,sizeof drum->hit[0]);
 sm_set(drum->hit[0],0);
 seq.playing=0;
 const uint16_t bg=RGB(3,7,11);
 cv_begin(240,BAND_H,bg);
 draw_drum(0);
 for(int c=0;c<2;c++)
  for(int y=0;y<DROW-2;y++)
   for(int x=0;x<SEQ_CELL_W;x++)
    CHECK(cv_px[(1+y)*240+seq_col_x(c)+x]==swap16(c==0?part_col():C_LINE));
 setup(V_HOME,PART_909);open_global();snap("main-global-selected");
 ui.list_sel=ui.list_n-1;ui.list_top=ui.list_sel>5?ui.list_sel-5:0;snap("main-global-last-row");
 ask(ACT_RESET,0,"RESET PROJECT?","SAMPLES ARE KEPT");snap("main-reset-confirmation-no-action");
 setup(V_MIX,PART_909);*page_of(V_MIX)=3;build_pages();snap("main-master-wells");
 setup(V_SEQ,PART_303B);bpart_t *edge=&proj.pat[0].bass[1];edge->len=32;
 edge->step[15].note=60;edge->step[15].flags=G_NOTE;edge->step[16].flags=G_TIE;
 ui.spage=1;CHECK(note_start_of(edge,16)==15);snap("main-synth-page-tie");

 setup(V_SEQ,PART_909);for(int v=0;v<NDRUM;v++)for(int s=v%4;s<16;s+=4)sm_set(proj.pat[0].drum[0].hit[v],s);sm_set(proj.pat[0].drum[0].accent,0);sm_set(proj.pat[0].drum[0].accent,8);seq.playing=1;eng_step[TRK_DRUM]=5;snap("populated-drum-playing");
 setup(V_SEQ,PART_303B);bpart_t *b=&proj.pat[0].bass[1];b->len=32;for(int i=0;i<16;i++){b->step[i].note=48+(i%7);b->step[i].flags=i%4==3?G_TIE:G_NOTE;b->step[i].velocity=60+i*4;if(i%4==0)b->step[i].flags|=BS_ACCENT;if(i%5==0)b->step[i].flags|=BS_SLIDE;}seq.playing=1;eng_step[TRK_BASS0+1]=6;snap("populated-synth-playing");
 setup(V_SONG,PART_909);song_fill(15);for(int i=0;i<16;i++){for(int p=0;p<NPARTS;p++)song()->bar[i].pat[p]=(i+p)%16;song()->bar[i].mute=(i%3==0?(1u<<PART_BRK):0)|((i%4)<<5);}ui.song_sel=10;seq.song_on=seq.playing=1;seq.song_pos=8;snap("populated-song-scroll");
 setup(V_MIX,PART_909);for(int p=0;p<NPARTS;p++)eng_peak[p]=5000+p*5000;seq.mute=MUTE_MASK[PART_808];CHECK(part_muted(PART_808));CHECK(!part_muted(PART_909));snap("active-mix-muted");
 setup(V_MIX,PART_909);*page_of(V_MIX)=1;build_pages();for(int v=0;v<NDRUM;v++)eng_hit[0][v]=20+20*v;snap("active-mix909");
 setup(V_MIX,PART_303B);*page_of(V_MIX)=4;build_pages();now_ms=5000;for(int i=0;i<SCOPE_N;i++)eng_scope[i]=(int16_t)(20000*sinf(i*.12f));eng_scope_w+=SCOPE_N;snap("active-wave-fixture");
 mute_marks_are_visible();
 master_readouts_share_a_layout();
 printf("main_material PASS %u checks; synthetic engine telemetry, no hardware\n",checks);return 0;
}
