/* SPDX-License-Identifier: GPL-3.0-only */
/* Actual physical label activation, stored-value adapter and production render. */
#define SMC_UI_MAIN retained_fixture_main
#include "smc_ui_test.c"
static int value(int part,int voice,int step,int kind)
{int maximum,conditional;return step_lane_value(part,voice,step,kind,&maximum,&conditional);}
static void cycle_lane(void)
{
    held_btn=1u<<B_SEQ;++now_ms;input();
    held_btn|=1u<<B_SEL;++now_ms;input();
    held_btn&=~(1u<<B_SEL);++now_ms;input();
    held_btn=0;++now_ms;input();ui_frame();
}
static void live_lane_scenarios(void)
{
    for(int part=0;part<NPARTS;part++) {
        setup(V_SEQ,part);ui_step_lane=0;++now_ms;ui_frame();
        int page=cur_page();
        project_t *saved=malloc(sizeof proj);CHECK(saved);memcpy(saved,&proj,sizeof proj);
        for(int kind=1;kind<=UI_LANE_COUNT;kind++) {
            memcpy(before_fb,fb,sizeof fb);cycle_lane();
            CHECK(ui_step_lane==kind%UI_LANE_COUNT);
            CHECK(ui.view==V_SEQ && ui.overlay==O_NONE && cur_page()==page);
            CHECK(!memcmp(saved,&proj,sizeof proj));
            CHECK(changed_rows(227,240,before_fb,fb)>0);
            CHECK(!changed_rows(20,227,before_fb,fb)); /* roll and four knobs retained */
            char name[64];snprintf(name,sizeof name,"live-part%d-lane%d",part,ui_step_lane);shot(name);
        }
        /* Persistent pattern windows: the lane follows the visible absolute steps. */
        if(part!=PART_BRK)for(int window=0;window<4;window++) {
            ui.spage=(uint8_t)window;ui_step_lane=UI_LANE_PITCH;
            if(part_is_303(part)) {
                cur_pat()->bass[part-PART_303A].len=64;
                cur_pat()->bass[part-PART_303A].step[window*16].note=(uint8_t)(40+window*10);
            } else cur_pat()->drum[part].len=64;
            ++now_ms;ui_frame();CHECK(step_of(0)==window*16);
            char name[64];snprintf(name,sizeof name,"window-part%d-page%d",part,window);shot(name);
        }
        free(saved);
        button_tap(B_SEL);CHECK(ui.overlay==O_LIST); /* ordinary SCALE/SEL still opens list */
    }
}

static void step_lanes_align_with_grid(void)
{
    for (int part = PART_909; part <= PART_303B; ++part) {
        for (int light = 0; light < 2; ++light) {
            setup(V_SEQ,part);
            palette_set(light ? 5 : 0);
            ui.spage = 1;
            int notes_y;
            uint16_t empty[240];
            if (is_drum()) {
                ui.sel[part] = 0;
                dpart_t *drum = &cur_pat()->drum[part];
                drum->len = 32;
                notes_y = MAIN_Y + DROW + 5;
                memset(drum->hit[1], 0, sizeof drum->hit[1]);
                ui_frame();
                memcpy(empty, &fb[notes_y * 240], sizeof empty);
                for (int step = 16; step < 32; ++step) {
                    sm_set(drum->hit[0],step);
                    sm_set(drum->hit[1],step);
                }
            } else {
                bpart_t *bass = &cur_pat()->bass[part - PART_303A];
                memset(bass->step,0,sizeof bass->step);
                bass->len = 32;
                /* Anchor the empty roll at the same MIDI 48 as the visible notes. */
                bass->gen.base_oct = 3;
                bass->gen.root = 0;
                /* In the centered octave, the note center is at row 59. */
                notes_y = MAIN_Y + 58;
                ui_frame();
                memcpy(empty, &fb[notes_y * 240], sizeof empty);
                for (int step = 16; step < 32; ++step)
                    bass->step[step] = (bstep_t){48,G_NOTE,96};
            }
            for (int kind = 0; kind < UI_LANE_COUNT; ++kind) {
                ui_step_lane = (uint8_t)kind;
                ui_frame();
                const uint16_t *cells = &fb[notes_y * 240];
                const uint16_t *bars = &fb[(KNOB_Y + 79)*240];
                uint16_t bar_ink = swap16(part_col());
                int cell = 0, bar = 0;
                for (int step = 0; step < 16; ++step) {
                    while (cell < 240 && cells[cell] == empty[cell]) ++cell;
                    int left = cell;
                    while (cell < 240 && cells[cell] != empty[cell]) ++cell;
                    while (bar < 240 && bars[bar] != bar_ink) ++bar;
                    int start = bar;
                    while (bar < 240 && bars[bar] == bar_ink) ++bar;
                    if (cell == left || bar == start)
                        fprintf(stderr,"SEQ_LANE_SPAN_MISSING part=%d light=%d lane=%d step=%d\n",part,light,kind,step);
                    CHECK(cell > left && bar > start);
                    if (left + cell != start + bar)
                        fprintf(stderr,"SEQ_LANE_MISALIGNED part=%d light=%d lane=%d step=%d\n",part,light,kind,step);
                    CHECK(left + cell == start + bar);
                }
            }
        }
    }
}

int main(void)
{
    step_lanes_align_with_grid();
    live_lane_scenarios();
    /* The lane cannot steal plain page navigation, lists, or HELP. */
    setup(V_SEQ,PART_909);ui_step_lane=0;
    int page=cur_page();button_tap(B_SEQ);CHECK(cur_page()==(page+1)%pg.n);CHECK(!ui_step_lane);
    set_view(V_FX);build_pages();page=cur_page();cycle_lane();
    CHECK(!ui_step_lane); /* chord is contextual: ordinary FX/list roles remain */
    setup(V_SEQ,PART_909);ui_step_lane=0;
    held_btn=1u<<B_SEQ;++now_ms;input();now_ms+=HELP_HOLD+1;input();
    CHECK(ui.help==B_SEQ+1);
    held_btn|=1u<<B_SEL;++now_ms;input();held_btn&=~(1u<<B_SEL);++now_ms;input();
    CHECK(!ui_step_lane);held_btn=0;++now_ms;input();CHECK(!ui.help);
    setup(V_SEQ,PART_909);
    CHECK(value(PART_909,0,0,UI_LANE_VELOCITY)==seq.accent_q7);
    sm_set(cur_pat()->drum[PART_909].accent,0);
    CHECK(value(PART_909,0,0,UI_LANE_VELOCITY)==127);
    drum_vel_set_step(PART_909,0,0,33);
    CHECK(value(PART_909,0,0,UI_LANE_VELOCITY)==33);
    CHECK(value(PART_909,1,0,UI_LANE_VELOCITY)==127);
    int k=motion_alloc(proj.arr.lane,seq.ppat[PART_909],PART_909,T_PROB,0,0);CHECK(k>=0);
    proj.arr.lane[k].val[4]=25;proj.arr.lane[k].val[5]=PROB_COND;
    CHECK(value(PART_909,0,4,UI_LANE_CHANCE)==25);
    CHECK(value(PART_909,0,6,UI_LANE_CHANCE)==100);
    int maximum,conditional;
    CHECK(step_lane_value(PART_909,0,5,UI_LANE_CHANCE,&maximum,&conditional)==PROB_COND);
    CHECK(conditional && maximum==100);
    cur_pat()->drum[PART_909].len=8;
    step_lane_snapshot_t shorter;
    step_lane_snapshot(&shorter,UI_LANE_CHANCE);
    CHECK(shorter.value[7]==100 && shorter.value[8]==-1);
    pat_of(PART_303A)->bass[0].step[32].note=71;
    pat_of(PART_303A)->bass[0].step[32].velocity=93;
    CHECK(value(PART_303A,0,32,UI_LANE_PITCH)==71);
    CHECK(value(PART_303A,0,32,UI_LANE_VELOCITY)==93);
    bpart_t *bass=&pat_of(PART_303A)->bass[0];
    bass->len=16;
    bass->step[0].flags=G_NOTE;
    bass->step[0].note=48;
    bass->step[1].flags=G_TIE;
    bass->step[1].note=71;
    CHECK(value(PART_303A,0,1,UI_LANE_PITCH)==48);
    bass->step[0].flags=G_REST;
    CHECK(value(PART_303A,0,1,UI_LANE_PITCH)==-1);
    CHECK(value(PART_BRK,0,0,UI_LANE_VELOCITY)==127); /* original strike gain */
    CHECK(value(-1,0,0,UI_LANE_PAN)==-1);
    CHECK(value(PART_909,NDRUM,0,UI_LANE_PAN)==-1);
    project_t *before=malloc(sizeof proj);CHECK(before);memcpy(before,&proj,sizeof proj);
    for(int part=0;part<NPARTS;part++)for(int kind=0;kind<UI_LANE_COUNT;kind++)for(int step=0;step<NSTEPS;step++) {
        (void)value(part,0,step,kind);CHECK(!memcmp(before,&proj,sizeof proj));
    }
    free(before);
    for(int part=0;part<NPARTS;part++)for(int kind=0;kind<UI_LANE_COUNT;kind++) {
        setup(V_SEQ,part);ui_step_lane=(uint8_t)kind;
        blit_hash[3]=0;draw_knobs();draw_step_lane();cv_commit_knobs(3);
        char name[64];snprintf(name,sizeof name,"preview-part%d-lane%d",part,kind);shot(name);
    }
    printf("PASS physical SEQ+SCALE(FM-1 SEL) lane cycle, stored adapter and production/preview renders: %u checks; literal touchscreen NOT_RUN\n",checks);
    return 0;
}
