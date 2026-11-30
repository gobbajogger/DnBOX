/* Independent direct Synth One + production tape integration regression.
 * Counts raster rows and exposes a deliberate stale-command negative control
 * in a temporary replay-header copy; production source remains unchanged. */
static unsigned review_raster_rows;
static int review_stale_commands;
/* SPDX-License-Identifier: GPL-3.0-only */
/* Native UI input and DSP readback, with an independent expected control map. */
#define CHICAGO_PRESENTATION_NO_MAIN
#include "chicago_presentation_test.c"

static void turn(int role, int d)
{ now_ms += 1000; enc_acc[role] = d; ui_input_only(); }
static void tap(int button)
{ edges(1u << button, held_keys); edges(0, held_keys); }

static const struct {
    const char *name;
    unsigned banks;
    uint8_t ids[4][4];
} families[] = {
    {"OSCILLATORS",3,{{0,3,5,255},{1,4,6,30},{2,31,146,255}}},
    {"SUB FM NOISE",2,{{7,8,9,255},{10,11,12,255}}},
    {"VOICING",2,{{20,120,21,148},{143,141,142,144}}},
    {"FILTER",2,{{16,17,19,115},{18,149,255,255}}},
    {"ENVELOPES",2,{{22,23,24,25},{26,27,28,29}}},
    {"MODULATION",3,{{13,14,15,255},{45,46,47,255},{150,255,255,255}}},
    {"LFO ROUTING",3,{{48,49,56,52},{50,55,57,54},{51,53,58,59}}},
    {"OUTPUT",2,{{32,34,255,255},{35,36,121,255}}},
    {"ROOM",1,{{37,38,39,40}}},
    {"DELAY",2,{{41,42,43,44},{137,139,64,255}}},
    {"PHASER",1,{{116,117,118,119}}},
    {"MAIN COMP",2,{{122,125,128,131},{134,255,255,255}}},
    {"ROOM IN COMP",2,{{123,126,129,132},{135,255,255,255}}},
    {"ROOM WET COMP",2,{{124,127,130,133},{136,255,255,255}}}
};

static void jump(const char *name)
{
    CHECK(ui.overlay == O_NONE);
    tap(B_SEL);
    CHECK(ui.overlay == O_LIST && ui.list_n == 16);
    int target = -1;
    for (int i = 0; i < ui.list_n; ++i)
        if (!strcmp(pref_name(list_rows[i]), name)) target = i;
    CHECK(target >= 0);
    while (ui.list_sel != target) turn(EN_SELECT, target > ui.list_sel ? 1 : -1);
    tap(B_SEL);
    CHECK(ui.overlay == O_NONE); /* A section lands on knobs, never another menu. */
    CHECK(cur_page() == 0);
}

static unsigned identity(pref_t r)
{
    if (r.kind == R_S1PATCH) return s1_ref_id(r);
    if (r.kind == R_ENG && r.a == T_303 && r.c == ORIGINAL_SYNTHONE_CRUSH) return 34;
    return 255;
}

static void set_test_theme(int light)
{
    const pref_t theme = PR(R_PALETTE, 0, 0, 0);
    int palette = light ? 5 : 0;
    pref_set(theme, palette);
    CHECK(pref_get(theme) == palette && ui_theme_light == light);
}

static uint64_t review_frame_hash(void)
{
    uint64_t hash = UINT64_C(14695981039346656037);
    for (unsigned p=0; p<sizeof fb/sizeof fb[0]; ++p)
        hash=(hash ^ fb[p])*UINT64_C(1099511628211);
    return hash;
}

int main(int argc, char **argv)
{
    CHECK(argc==2);
    int force=!strcmp(argv[1], "force");
    review_stale_commands=!strcmp(argv[1], "stale");
    CHECK(force || review_stale_commands || !strcmp(argv[1], "warm"));
    CHECK(CV_TAPE_THIN && CV_TAPE_DMA_OVERLAY);
    boot(); load_force=0; run_ms(50); engine_guard_enable(0);
    unsigned panels=0, frames=0, edits=0;
    pref_t expected[32]; unsigned total=0;
    for (unsigned f=0; f<sizeof families/sizeof families[0]; ++f)
        for (unsigned b=0; b<families[f].banks; ++b)
            expected[total++]=PR(R_S1PATCH,0,0,families[f].ids[b][0]);
    expected[total++]=PR(R_ARP, ARP_F_ON,0,0);
    expected[total++]=PR(R_ARP, ARP_F_LENGTH,0,0);
    expected[total++]=PR(R_BENGINE,0,0,0);
    CHECK(total==32);
    for (unsigned owner=0; owner<2; ++owner) {
        fixture(owner, ORIGINAL_SOUND_SYNTHONE);
        seq_start(&seq);
        for (int light=0; light<2; ++light) {
            set_test_theme(light); jump("OSCILLATORS");
            for (unsigned bank=0; bank<total; ++bank) {
                pref_t want=expected[bank], got=pg.r[cur_page()][0];
                if(want.kind==R_S1PATCH) CHECK(identity(got)==want.c);
                else CHECK(got.kind==want.kind && got.a==want.a);
                CHECK(ui.part==PART_303A+owner && ui.overlay==O_NONE);
                for (unsigned frame=0; frame<12; ++frame) {
                    if (bank+1<total && frame>=2 && frame<=8 && !(frame&1)) {
                        unsigned knob=(frame-2)/2;
                        pref_t ref=pg.r[cur_page()][knob];
                        if(ref.kind!=R_NONE) {
                            int before=pref_get(ref), max=pref_desc(ref)->max;
                            int d=before==max?-1:1;
                            turn(EN_K1+knob,d); audio();
                            CHECK(pref_get(ref)==before+d);
                            ++edits;
                        }
                    }
                    /* The shared fixture applies button/encoder edges directly;
                     * start the next deterministic audio/UI slice at that edge. */
                    audio_due_ms=now_ms; ui_due=now_ms;
                    if(force) memset(blit_hash,0,sizeof blit_hash);
                    unsigned before_frame=ui.frame, rejects=cv_tape_rejects;
                    run_ms(16);
                    CHECK(ui.frame==before_frame+1 && seq.playing);
                    CHECK(cv_tape_rejects==rejects);
                    printf("%u %d %u %u %016llx\n",owner,light,bank,frame,
                           (unsigned long long)review_frame_hash());
                    ++frames;
                }
                ++panels; turn(EN_SELECT,1);
            }
            CHECK(identity(pg.r[cur_page()][0])==0);
        }
    }
    CHECK(panels==128 && frames==1536 && edits>=364);
    fprintf(stderr,"PASS %u direct Synth One tape panels; %u frames; %u live edits; %u checks; %u raster rows; %llu LCD pixels; %u tape rejects\n",panels,frames,edits,checks,review_raster_rows,(unsigned long long)blit_px,cv_tape_rejects);
    return 0;
}
