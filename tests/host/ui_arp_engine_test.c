/* SPDX-License-Identifier: GPL-3.0-only */
/* ARP SEQ / ARPEGGIATOR pages against Synths' real engine hooks (engine_arp.h,
 * X0X_ARP_HOOKS=1): pad and knob input through the UI, edits applied at the
 * audio boundary, values read back from the engine, a held key really arps. */
#define SMC_UI_MAIN retained_fixture_main
#include "smc_ui_test.c"
static unsigned failures, expectations;
#define EXPECT(x) do{expectations++;if(!(x)){failures++;fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);}}while(0)
static void render(int n){for(int i=0;i<n;i++){int32_t a[512];engine_render(a,256);}}
static void pad_down(int w){held_keys=1u<<WHITE_KEY[w];++now_ms;input();}
static void pad_up(void){held_keys=0;now_ms+=5;input();render(4);ui_frame();}
static void tap_pad(int w){pad_down(w);pad_up();}
static void turn(int k,int e){enc_acc[EN_K1+k]=e;++now_ms;input();render(4);ui_frame();}
static void tap_panel(int b){held_btn=1u<<b;++now_ms;input();held_btn=0;++now_ms;input();render(4);}
static int page_named(const char *t){for(int i=0;i<pg.n;i++)if(!strcmp(pg.title[i],t))return i;return -1;}
#if X0X_S1C
static void select_bank(int direction)
{
    enc_acc[EN_SELECT] = direction;
    now_ms += 100;
    input();
}

static int compact_arp_controls(int voice)
{
    tap_panel(B_SEL);
    EXPECT(ui.overlay == O_LIST);
    int family = -1;
    for (int i = 0; i < ui.list_n; ++i)
        if (!strcmp(pref_name(list_rows[i]), "ARPEGGIATOR")) family = i;
    EXPECT(family >= 0);
    if (family < 0) return 0;
    for (int i = 0; i < ui.list_n && ui.list_sel != family; ++i)
        select_bank(family > ui.list_sel ? 1 : -1);
    EXPECT(ui.list_sel == family);
    tap_panel(B_SEL);
    EXPECT(ui.overlay == O_NONE && pg.n == 2 && cur_page() == 0);
    if (ui.overlay != O_NONE || pg.n != 2 || cur_page() != 0) return 0;

    engine_arp_settings before, after;
    if (!engine_arp_settings_read(voice, &before)) return 0;
    const int range_step = before.range == 4 ? -1 : 1;
    turn(1, range_step); /* K6 Range */
    EXPECT(engine_arp_settings_read(voice, &after) && after.range == before.range + range_step);

    const int rate = pref_get(pg.r[0][3]);
    const int rate_step = rate == ARP_S1_RATE_COUNT - 1 ? -1 : 1;
    turn(3, rate_step); /* K8 Speed, the Synth One division rather than legacy SPEED */
    EXPECT(engine_arp_settings_read(voice, &after) && after.s1_rate == rate + rate_step + 1);

    select_bank(1);
    EXPECT(cur_page() == 1 && !strcmp(pg.title[1], "ARP STEPS"));
    if (!engine_arp_settings_read(voice, &before)) return 0;
    const int length_step = before.length == 16 ? -1 : 1;
    const int interval_step = before.interval == 12 ? -1 : 1;
    const int gate_step = before.gate == 100 ? -1 : 1;
    turn(0, length_step); /* K5 Steps */
    turn(1, interval_step); /* K6 Interval */
    turn(2, gate_step); /* K7 Gate */
    EXPECT(engine_arp_settings_read(voice, &after) &&
           after.length == before.length + length_step &&
           after.interval == before.interval + interval_step &&
           after.gate == before.gate + gate_step);
    select_bank(-1);
    EXPECT(cur_page() == 0 && !strcmp(pg.title[0], "ARPEGGIATOR"));
    return 1;
}
#endif

static void engine_case(int voice,int kind,const char *tag)
{
    engine_arp_settings s; engine_arp_steps st; char name[64];
    setup(V_SEQ,PART_303A + voice);
    EXPECT(!engine_bass_select_preset(voice,kind,0,&proj.sound));
    for(int n=0;n<1024&&engine_bass_preset_pending(voice);n++)render(1);
    EXPECT(engine_bass_bank(voice)==kind);render(8);
    ui.held_step=-1;build_pages();
    EXPECT(page_named("ARP SEQ")==3);
    *page_of(V_SEQ)=3;build_pages();ui_frame();EXPECT(arp_seq_page());
    EXPECT(engine_arp_steps_read(voice,&st));unsigned on0=st.on_mask;
    tap_pad(4);EXPECT(engine_arp_steps_read(voice,&st)&&((st.on_mask^on0)&1u<<4));
    pad_down(5);turn(0,3);
    EXPECT(engine_arp_steps_read(voice,&st)&&st.offset[5]==3);
    tap_panel(B_OCTUP);
    EXPECT(engine_arp_steps_read(voice,&st)&&st.offset[5]==(kind==ORIGINAL_SOUND_JUNO?15:12));   /* engine clamps S1 at +12 */
    turn(2,1);EXPECT(engine_arp_steps_read(voice,&st)&&(st.oct_mask&1u<<5));
    pad_up();

    pad_down(5);
    tap_panel(B_SEQ);
    EXPECT(!arp_seq_page() && arp_held < 0);
    pad_up();
    for (int page = 0; page < 3; ++page) tap_panel(B_SEQ);
    EXPECT(arp_seq_page());
    pad_down(5);
    enc_acc[EN_SELECT] = -1;
    ++now_ms;
    input();
    EXPECT(!arp_seq_page() && arp_held < 0);
    pad_up();
    enc_acc[EN_SELECT] = 1;
    ++now_ms;
    input();
    EXPECT(arp_seq_page());

    if (kind == ORIGINAL_SOUND_SYNTHONE) {
        for (int step = 0; step < ARP_STEPS; ++step) {
            engine_arp_steps before, after;
            EXPECT(engine_arp_steps_read(voice, &before));
            const int delta = before.offset[step] == 12 ? -1 : 1;
            pad_down(step);
            turn(0, delta);
            turn(1, 1);
            turn(2, 1);
            EXPECT(engine_arp_steps_read(voice, &after));
            EXPECT(after.offset[step] == before.offset[step] + delta);
            EXPECT(after.on_mask == (before.on_mask ^ (1u << step)));
            EXPECT(after.oct_mask == (before.oct_mask ^ (1u << step)));
            turn(0, -delta);
            turn(1, 1);
            turn(2, 1);
            pad_up();
        }
    }
    for(int n=0;n<4;n++){turn(0,-1);}
    EXPECT(engine_arp_settings_read(voice,&s)&&s.length==12);
    set_view(V_PART);build_pages();
#if X0X_S1C
    if (kind == ORIGINAL_SOUND_SYNTHONE) {
        int reached = compact_arp_controls(voice);
        EXPECT(reached);
        if (!reached) return;
    }
#endif
    int a=page_named("ARPEGGIATOR");EXPECT(a>=0);
    *page_of(V_PART)=(uint8_t)(a<0?0:a);build_pages();ui_frame();
    turn(0,1);for(int n=0;n<3;n++){turn(2,1);}
    EXPECT(engine_arp_settings_read(voice,&s)&&s.on==1&&s.mode==ARP_SEQ);
    snprintf(name,sizeof name,"real-arpeggiator-%s",tag);shot(name);
    tap_panel(B_SEQ);*page_of(V_SEQ)=3;build_pages();ui_frame();
    EXPECT(ui.touched<0);                                    /* no K7 readout carried onto ARP SEQ's empty K7 */
    seq.playing=1;engine_bass_on(voice,48,0,0);
    unsigned step=99,first=99,moved=0;uint32_t age=0;
    for(int n=0;n<400;n++){render(4);if(engine_arp_view(voice,&step,&age)){if(first==99)first=step;else if(step!=first)moved=1;}}
    EXPECT(first!=99);EXPECT(moved);
    ui_frame();snprintf(name,sizeof name,"real-arp-seq-%s-running",tag);shot(name);
    engine_bass_off(voice);seq.playing=0;render(64);
}
int main(void)
{
    engine_case(0,ORIGINAL_SOUND_SYNTHONE,"s1");
    engine_case(1,ORIGINAL_SOUND_SYNTHONE,"s1-b");
    engine_case(0,ORIGINAL_SOUND_JUNO,"sj6");
    if(failures){fprintf(stderr,"FAIL %u/%u\n",failures,expectations);return 1;}
    printf("PASS ui-arp-engine %u checks\n",expectations);return 0;
}
