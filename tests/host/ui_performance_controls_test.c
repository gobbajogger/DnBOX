/* SPDX-License-Identifier: GPL-3.0-only */
/* Actual engine edits, wheel scanner, MIDI ingress, native pixels and LED map. */
#define CHICAGO_PRESENTATION_NO_MAIN
#include "chicago_presentation_test.c"

static volatile uint32_t smk_div_owner;
static volatile uint8_t smk_div_pending;
#include "smk_division_poll.inc"
int plat_division_pad(unsigned owner) { return smk__division_poll(owner); }

static void pad(int p)
{
    division_pad_input();
    smk_div_pending=(uint8_t)(p+1);
    division_pad_input();
    audio();
}
static uint64_t frame_hash(void)
{
    uint64_t hash=UINT64_C(14695981039346656037);
    for(unsigned i=0;i<sizeof fb/sizeof *fb;i++)hash=(hash^fb[i])*UINT64_C(1099511628211);
    return hash;
}
static uint64_t draw_checked(const char *out,const char *name,int keep_toast)
{
    if(!keep_toast)ui.msg_until=0;
    draw_header();draw_main();draw_knobs();
    uint64_t warm=frame_hash();
    memset(blit_hash,0,sizeof blit_hash);
    draw_header();draw_main();draw_knobs();
    CHECK(warm==frame_hash());
    CHECK(cv_tape_rejects==0);
    char path[512];snprintf(path,sizeof path,"%s/%s.png",out,name);png_write(path);
    return warm;
}
static uint32_t bits(float f) { uint32_t v;memcpy(&v,&f,sizeof v);return v; }
static void pad_maps(const char *out)
{
    static const uint8_t rates[4][8]={{0,42,85,113,28,71,99,127},{0,18,36,54,73,91,109,127},
                                     {4,5,7,9,6,8,10,11},{0,3,6,8,2,5,7,9}};
    static const int shape[4][4]={{64,0,127,-1},{0,42,85,127},{0,1,2,3},{0,1,2,3}};
    static const char *names[]={"chicago","miami","synth-one","superj6"};
    for(int voice=0;voice<2;voice++)for(int kind=0;kind<4;kind++) {
        fixture(voice,kind);ui.freeplay[voice]=0;proj.set.keyled=1;
        CHECK(division_pad_owner());
        if(kind!=ORIGINAL_SOUND_MIAMI) { pref_set(division_pad_ref(12),0);audio(); }
        for(int p=0;p<16;p++) {
            int assigned=p<8 || (p<12 && shape[kind][p-8]>=0) || (p==12 && kind!=1);
            sound_t before=proj.sound;
            pad(p);
            if(!assigned) { CHECK(!memcmp(&before,&proj.sound,sizeof before));continue; }
            pref_t ref=division_pad_ref(p);
            CHECK(ref.b==voice);
            int expect=p<8?rates[kind][p]:p<12?shape[kind][p-8]:kind==0?127:1;
            CHECK(pref_get(ref)==expect);
            if(kind<2) {
                CHECK(ref.kind==R_ENG && ref.a==T_303);
                CHECK(ref.c==(kind==1?(p<8?13:11):(p<8?16:p<12?14:13)));
                CHECK(engine_original_value_bits(voice,ref.c)==bits((float)expect/127.f));
            } else {
                engine_arp_settings arp;CHECK(engine_arp_settings_read(voice,&arp));
                CHECK(!engine_arp_pending());
                if(p<8)CHECK(kind==2?arp.s1_rate==expect+1:arp.speed==expect);
                else if(p<12)CHECK(arp.mode==expect);
                CHECK(arp.on==(p==12)); /* Rates and modes never enable it implicitly. */
            }
            if(p<8)CHECK(division_pad_index()==p);
            else if(p<12)CHECK(division_shape_index()==p-8);
            CHECK(!memcmp(before.v[T_303][voice^1],proj.sound.v[T_303][voice^1],NPARAMS_MAX));
        }
        leds();
        CHECK(!!(lit_keys&(1u<<WHITE_KEY[12]))==(kind!=1));
        if(!voice)for(int light=0;light<2;light++) {
            pref_set(PR(R_PALETTE,0,0,0),light?5:0);
            if(kind==2) { s1_panel_group[voice]=S1_UI_ARP;build_pages();*page_of(V_PART)=0; }
            else *page_of(V_PART)=kind==1?3:kind==0?5:4;
            char name[80];
            snprintf(name,sizeof name,"%s-%s",names[kind],light?"light":"dark");draw_checked(out,name,0);
            pad(5);snprintf(name,sizeof name,"%s-rate-%s",names[kind],light?"light":"dark");draw_checked(out,name,1);
            pad(9);snprintf(name,sizeof name,"%s-mode-%s",names[kind],light?"light":"dark");draw_checked(out,name,1);
        }
    }
}
static void wheel_readback(const char *out)
{
    fixture(0,ORIGINAL_SOUND_MIAMI);ui.freeplay[0]=0;
    const pref_t wobble=PR(R_ENG,T_303,0,ORIGINAL_MIAMI_WOBBLE_DEPTH);
    *page_of(V_PART)=row(R_ENG,ORIGINAL_MIAMI_WOBBLE_DEPTH);
    pref_set(wobble,32);audio();
    fm1_in.frames=400;fm1_in.wheel[0]=550;fm1_in.wheel[1]=615;smk_wheels();audio();
    for(int light=0;light<2;light++) {
        pref_set(PR(R_PALETTE,0,0,0),light?5:0);
        engine_bass_mod(0,32);audio();
        char name[80];snprintf(name,sizeof name,"miami-wheel-before-%s",light?"light":"dark");
        uint64_t before=draw_checked(out,name,0);
        engine_bass_mod(0,77);audio();
        CHECK(pref_get(wobble)==77 && original_display_value(wobble)==77 && matrix_value(wobble)==77);
        CHECK(proj.sound.v[T_303][0][ORIGINAL_MIAMI_WOBBLE_DEPTH]==32);
        snprintf(name,sizeof name,"miami-wheel-after-%s",light?"light":"dark");
        CHECK(before!=draw_checked(out,name,0));
    }
    fm1_in.wheel[1]=550;smk_wheels();audio();CHECK(pref_get(wobble)==57);
    /* The ordinary physical knob starts at the visible live value. */
    now_ms+=1000;enc_acc[EN_K3]=1;ui_input_only();
    CHECK(proj.sound.v[T_303][0][12]==58);
    now_ms+=1000;enc_acc[EN_K3]=1;ui_input_only();
    CHECK(proj.sound.v[T_303][0][12]==59); /* both detents precede one audio block */
    audio();CHECK(pref_get(wobble)==59);
    CHECK(engine_bass_mod_value(0,12)==-1);
    smk_wheels();audio();CHECK(pref_get(wobble)==59); /* stationary wheel yields */
    fm1_in.wheel[1]=615;smk_wheels();audio();CHECK(pref_get(wobble)==0);
    CHECK(proj.sound.v[T_303][0][12]==59);
    /* Real external CC1 ingress takes exactly the same display path. */
    host_midi_put(0xbu|((uint32_t)(0xb0u|seq.ch[PART_303A])<<8)|(1u<<16)|(77u<<24));
    audio();smk_wheels();audio();CHECK(pref_get(wobble)==77);
    CHECK(proj.sound.v[T_303][0][12]==59);
    char num[16],unit[8];pref_value(wobble,num,unit);
    CHECK(!strcmp(num,"61") && !strcmp(unit,"%"));
    open_list_of_pages();
    for(int i=0;i<ui.list_n;i++)if(list_rows[i].kind==R_ENG && list_rows[i].c==12)ui.list_sel=(uint8_t)i;
    ui.list_top=ui.list_sel>3?ui.list_sel-3:0;
    draw_checked(out,"miami-midi-list",0);close_overlay();
    /* Held-step editing has priority over a different live wheel value. */
    int lane=motion_alloc(proj.arr.lane,seq.ppat[PART_303A],PART_303A,T_303,0,12);CHECK(lane>=0);
    proj.arr.lane[lane].val[3]=91;ui.held_step=3;
    CHECK(original_display_value(wobble)==91 && matrix_value(wobble)==91 && pref_get(wobble)==77);
    CHECK(!division_pad_owner());draw_checked(out,"miami-wheel-held-lock",0);ui.held_step=-1;
    for(int step=0;step<NSTEPS;step++)proj.arr.lane[lane].val[step]=22;
    engine_motion_reset();seq_start(&seq);audio();
    CHECK(motion_now(wobble)==22 && original_display_value(wobble)==22 && matrix_value(wobble)==22);
    seq_stop(&seq);audio();
}
static void coupled_wheel_preview(void)
{
    fixture(0, ORIGINAL_SOUND_CHICAGO);
    const pref_t cutoff = PR(R_ENG, T_303, 0, ORIGINAL_CHICAGO_CUTOFF);
    const pref_t peak = PR(R_ENG, T_303, 0, 3);
    const uint32_t cutoff_bit = 1u << cutoff.c;
    uint8_t preview[22] = {0};

    pref_set(cutoff, 19);
    audio();
    CHECK(!(original_preview_values(peak, pref_get(peak), ORIGINAL_SOUND_CHICAGO,
                                    UI_ORIGINAL_CHICAGO_WAVE_MASK, preview) & cutoff_bit));

    /* A response drawn for PEAK still depends on the audible cutoff. */
    engine_bass_mod(0, 102);
    audio();
    CHECK(pref_get(cutoff) == 102);
    CHECK(original_preview_values(peak, pref_get(peak), ORIGINAL_SOUND_CHICAGO,
                                   UI_ORIGINAL_CHICAGO_WAVE_MASK, preview) & cutoff_bit);
    CHECK(preview[cutoff.c] == 102);
    CHECK(proj.sound.v[T_303][0][cutoff.c] == 19);

    int lane = motion_alloc(proj.arr.lane, seq.ppat[PART_303A], PART_303A, T_303, 0, cutoff.c);
    CHECK(lane >= 0);
    proj.arr.lane[lane].val[3] = 73;
    ui.held_step = 3;
    CHECK(original_preview_values(peak, pref_get(peak), ORIGINAL_SOUND_CHICAGO,
                                   UI_ORIGINAL_CHICAGO_WAVE_MASK, preview) & cutoff_bit);
    CHECK(preview[cutoff.c] == 73);
    ui.held_step = -1;
}
int main(int argc,char **argv)
{
    CHECK(argc==2);boot();load_force=0;run_ms(50);engine_guard_enable(0);
    pad_maps(argv[1]);wheel_readback(argv[1]);coupled_wheel_preview();
    printf("PASS %u native performance-pad, DSP, wheel/MIDI, lock, LED and cache checks\n",checks);
    return 0;
}
