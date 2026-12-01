/* SPDX-License-Identifier: GPL-3.0-only */
/* Compile this file once beside the real engine and once as the host driver.
 * Assertions catch a missing gain command, lane cross-talk, send imbalance,
 * unsmoothed edits, incorrect Miami selection and output wrap. */
#ifdef LANE_GAIN_ENGINE_TEST
#ifndef LANE_GAIN_ENGINE_SOURCE
#define LANE_GAIN_ENGINE_SOURCE "../../firmware/src/app/engine.c"
#endif
#include LANE_GAIN_ENGINE_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
static unsigned gain_checks;
#define GAIN_CHECK(x) do { ++gain_checks; if (!(x)) { \
    fprintf(stderr,"FAIL lane gain:%d: %s\n",__LINE__,#x); exit(1); } } while(0)

static void gain_reset(int part)
{
    seq.mute=0;
    mix_level[part]=1.0f;
    mix_pl[part]=mix_pr[part]=1.0f;
    mix_rev[part]=0.25f;mix_dly[part]=0.5f;
    bfx_hold[part]=bfx_eff[part]=0;
    for(int i=0;i<GL_N;i++) mix_glide[part][i]=(glide_t){-1.0f,0};
    if(part==PART_303A || part==PART_303B)
        original_bass[part-PART_303A].kind=ORIGINAL_SOUND_CHICAGO;
}

static void gain_commands(void)
{
    while (cq_r != cq_w) drain();
}

static void gain_api_and_boundaries(void)
{
    sound_t s;
    engine_sound_defaults(&s);
    for(int part=0;part<NPARTS;part++) s.v[T_MIX][NPARTS][LANE_GAIN_VALUES_OFFSET+part]=255;
    GAIN_CHECK(engine_lane_gain_validate(&s)==0);
    engine_lane_gain_reload(&s);gain_commands();
    for(int part=0;part<NPARTS;part++) {
        GAIN_CHECK(engine_lane_gain_get(&s,part)==12);
        GAIN_CHECK(mix_gain[part]==1.0f);
    }
    GAIN_CHECK(!engine_lane_gain_set(&s,-1,24));
    GAIN_CHECK(!engine_lane_gain_set(&s,NPARTS,24));
    GAIN_CHECK(!engine_lane_gain_set(&s,0,-1));
    GAIN_CHECK(!engine_lane_gain_set(&s,0,25));
    GAIN_CHECK(!engine_lane_gain_set(NULL,0,12));
    GAIN_CHECK(!engine_lane_gain_tagged(&s));
    GAIN_CHECK(engine_lane_gain_set(&s,PART_808,24));gain_commands();
    GAIN_CHECK(engine_lane_gain_validate(&s)==0);
    for(int part=0;part<NPARTS;part++) {
        GAIN_CHECK(engine_lane_gain_get(&s,part)==(part==PART_808?24:12));
        GAIN_CHECK(fabsf(mix_gain[part]-(part==PART_808?3.9810717f:1.0f))<0.00002f);
    }
    GAIN_CHECK(engine_lane_gain_set(&s,PART_BRK,0));gain_commands();
    GAIN_CHECK(fabsf(mix_gain[PART_BRK]-0.25118864f)<0.00002f);
    /* Project adoption must replace all five cached trims, including unity. */
    for(int part=0;part<NPARTS;part++) mix_gain[part]=99.0f;
    engine_apply_sound(&s);gain_commands();
    for(int part=0;part<NPARTS;part++)
        GAIN_CHECK(fabsf(mix_gain[part]-(part==PART_808?3.9810717f:part==PART_BRK?0.25118864f:1.0f))<0.00002f);
    for(int part=0;part<NPARTS;part++) {
        float previous=0;
        for(int position=0;position<=24;position++) {
            engine_set(T_MIX,part,5,position);gain_commands();
            GAIN_CHECK(fabsf(mix_gain[part]-powf(10.0f,(position-12)/20.0f))<0.00002f);
            GAIN_CHECK(mix_gain[part]>previous);previous=mix_gain[part];
        }
        engine_set(T_MIX,part,5,4095);gain_commands();
        GAIN_CHECK(mix_gain[part]==1.0f);
    }
}

static void gain_gate_and_glide(void)
{
    for(int part=0;part<NPARTS;part++) {
        gain_reset(part);engine_set(T_MIX,part,5,24);gain_commands();
        mix_targets(part,0.0f,0);
        for(int i=0;i<GL_N;i++) GAIN_CHECK(mix_glide[part][i].tgt==0.0f);
        mix_targets(part,1.0f,(uint8_t)(1u<<((part+1)%NPARTS)));
        for(int i=0;i<GL_N;i++) GAIN_CHECK(mix_glide[part][i].tgt==0.0f);
        if(part==PART_303A || part==PART_303B) {
            seq.mute=seq_part_mask(part);mix_targets(part,1.0f,0);
            for(int i=0;i<GL_N;i++) GAIN_CHECK(mix_glide[part][i].tgt==0.0f);
        }
        gain_reset(part);engine_set(T_MIX,part,5,12);gain_commands();
        mix_targets(part,1.0f,0);
        engine_set(T_MIX,part,5,24);gain_commands();mix_targets(part,1.0f,0);
        float input=1.0f,output=0.0f;
        add_glide(&output,&input,&mix_glide[part][GL_L],1);
        GAIN_CHECK(output>1.0f && output<1.02f); /* first sample glides, never jumps to 3.98 */
    }
}

static void gain_bass_mix(void)
{
    static const float input_l[4]={0.125f,-0.25f,0.0625f,0.125f};
    static const float input_r[4]={-0.0625f,0.125f,0.25f,-0.125f};
    for(int voice=0;voice<NBASS;voice++) for(int miami=0;miami<2;miami++) {
        int part=PART_303A+voice;
        gain_reset(part);
        engine_set(T_MIX,part,5,18);gain_commands();
        original_bass[voice].kind=miami?ORIGINAL_SOUND_MIAMI:ORIGINAL_SOUND_CHICAGO;
        mix_level[part]=0.25f;mix_rev[part]=mix_dly[part]=0;
        mix_pl[part]=0.5f;mix_pr[part]=1.0f;
        mix_targets(part,mix_level[part],0);
        memset(dry_l,0,sizeof dry_l);memset(dry_r,0,sizeof dry_r);part_peak[part]=0;
        GAIN_CHECK(mix_settled_bass(part,input_l,input_r,4));
        float expected=miami?0.9976312f:0.4988156f;
        for(int i=0;i<4;i++) {
            GAIN_CHECK(fabsf(dry_l[i]-input_l[i]*expected*0.5f)<0.000002f);
            GAIN_CHECK(fabsf(dry_r[i]-input_r[i]*expected)<0.000002f);
        }
        GAIN_CHECK(fabsf(part_peak[part]-0.25f*expected)<0.000002f);
        engine_set(T_MIX,part,5,0);gain_commands();mix_targets(part,mix_level[part],0);
        GAIN_CHECK(!mix_settled_bass(part,input_l,input_r,4)); /* changed gains use smoothing */
    }
}

static void gain_808_mix(void)
{
    float left[4]={0.02f,0.02f,0.02f,0.02f},right[4]={0.04f,0.04f,0.04f,0.04f};
    gain_reset(PART_808);engine_set(T_MIX,PART_808,5,24);gain_commands();
    mix_level[PART_808]=0.1f;d808_was_active=1;part_peak[PART_808]=0;
    memset(dry_l,0,sizeof dry_l);memset(dry_r,0,sizeof dry_r);
    memset(rev,0,sizeof rev);memset(dly,0,sizeof dly);
    for(int i=0;i<4;i++){t1[i]=0.02f;t2[i]=0.01f;}
    mix_808(left,right,4,0);
    for(int i=0;i<4;i++) {
        GAIN_CHECK(fabsf(dry_l[i]-0.0079621434f)<0.000002f);
        GAIN_CHECK(fabsf(dry_r[i]-0.0159242868f)<0.000002f);
        GAIN_CHECK(fabsf(rev[i]-0.0109479472f)<0.000002f); /* voice + kit sends */
        GAIN_CHECK(fabsf(dly[i]-0.0099526793f)<0.000002f);
    }
    GAIN_CHECK(fabsf(part_peak[PART_808]-0.0119432151f)<0.000002f);
}

static void gain_output_bounds(void)
{
    const float left[4]={1000.0f,-1000.0f,0.1f,-0.1f};
    const float right[4]={-1000.0f,1000.0f,-0.1f,0.1f};
    int32_t out[8];
    for(int loud=0;loud<2;loud++) {
        engine_out_loud(loud);engine_render_output(out,4,left,right);
        GAIN_CHECK(out[0]>0 && out[0]<=8388607);
        GAIN_CHECK(out[1]<0 && out[1]>=-8388607);
        GAIN_CHECK(out[2]<0 && out[2]>=-8388607);
        GAIN_CHECK(out[3]>0 && out[3]<=8388607);
    }
    engine_out_loud(0);
}

void lane_gain_audio_checks(void)
{
    while (cq_r != cq_w) drain(); /* fully apply the boot sound before the edit */
    /* A queued +6 dB edit must reach every real mix target. No API mock. */
    for(int part=0;part<NPARTS;part++) {
        gain_reset(part);
        engine_set(T_MIX,part,5,18);drain();
        mix_targets(part,mix_level[part],0);
        GAIN_CHECK(fabsf(mix_glide[part][GL_L].tgt-1.9952623f)<0.00002f);
        GAIN_CHECK(fabsf(mix_glide[part][GL_R].tgt-1.9952623f)<0.00002f);
        GAIN_CHECK(fabsf(mix_glide[part][GL_REV].tgt-0.4988156f)<0.00002f);
        GAIN_CHECK(fabsf(mix_glide[part][GL_DLY].tgt-0.9976312f)<0.00002f);
        GAIN_CHECK(fabsf(mix_glide[part][GL_VREV].tgt-1.9952623f)<0.00002f);
    }
    gain_api_and_boundaries();
    gain_gate_and_glide();
    gain_bass_mix();
    gain_808_mix();
    gain_output_bounds();
    printf("lane gain audio: %u checks\n",gain_checks);
}
#else
#define SMC_UI_MAIN gain_unused_smc_main
#include "smc_ui_test.c"
extern void lane_gain_audio_checks(void);
static void gain_cutoff_preset_coexistence(void)
{
    static const int first[NPARTS]={10,22,37,50,63};
    static const int second[NPARTS]={73,63,47,47,91};
    /* These legal cutoffs encode L,G,0,1 in the old preset bytes. They must
     * never turn an older project's opaque gain bytes into active trims. */
    static const int legacy[NPARTS]={75,70,47,48,110};
    setup(V_FX,PART_909);
    for(int p=0;p<NPARTS;p++) pref_set(PR(R_ENG,T_MIX,p,MX_CUT),first[p]);
    smc_fx_save_preset();
    CHECK(engine_lane_gain_set(&proj.sound,PART_303A,24));
    for(int p=0;p<NPARTS;p++) {
        CHECK(proj.sound.v[T_MIX][NPARTS][p]==first[p]+1);
        pref_set(PR(R_ENG,T_MIX,p,MX_CUT),0);
    }
    smc_fx_reset_cuts();
    for(int p=0;p<NPARTS;p++) CHECK(pref_get(PR(R_ENG,T_MIX,p,MX_CUT))==first[p]);
    for(int p=0;p<NPARTS;p++) {
        CHECK(engine_lane_gain_set(&proj.sound,p,p*6));
        pref_set(PR(R_ENG,T_MIX,p,MX_CUT),second[p]);
    }
    smc_fx_save_preset();
    for(int p=0;p<NPARTS;p++) {
        CHECK(engine_lane_gain_get(&proj.sound,p)==p*6);
        pref_set(PR(R_ENG,T_MIX,p,MX_CUT),127);
    }
    smc_fx_reset_cuts();
    for(int p=0;p<NPARTS;p++) CHECK(pref_get(PR(R_ENG,T_MIX,p,MX_CUT))==second[p]);
    setup(V_FX,PART_909);
    for(int p=0;p<NPARTS;p++) {
        pref_set(PR(R_ENG,T_MIX,p,MX_CUT),legacy[p]);
        proj.sound.v[T_MIX][NPARTS][LANE_GAIN_VALUES_OFFSET+p]=(uint8_t)p;
    }
    smc_fx_save_preset();
    CHECK(!engine_lane_gain_tagged(&proj.sound));
    CHECK(engine_lane_gain_validate(&proj.sound)==0);
    for(int p=0;p<NPARTS;p++) CHECK(engine_lane_gain_get(&proj.sound,p)==12);
    puts("lane gain/cutoff preset coexistence: PASS");
}
int main(void)
{
    gain_cutoff_preset_coexistence();
    setup(V_HOME,PART_303A);
    lane_gain_audio_checks();
    return 0;
}
#endif
