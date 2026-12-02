/* SPDX-License-Identifier: GPL-3.0-only */
/* Native selected ADSR values: actual bound engine readouts, no device I/O. */
#define SMC_UI_MAIN retained_smc_main
#include "smc_ui_test.c"

/* Compare the native text band with independent label/value/unit placement.
 * The context preview has its own curve but no editable stage captions. */
static unsigned witnessed;

static void audio(unsigned count)
{
    int32_t a[512];
    for(unsigned i=0;i<count;i++) engine_render(a,256);
}
static int owner_page(int kind,int first)
{
    for(int p=0;p<pg.n;p++){
        int ok=1;
        for(int i=0;i<4;i++)
            ok &= pg.r[p][i].kind==kind && pg.r[p][i].c==first+i;
        if(ok) return p;
    }
    return -1;
}
static void prime(unsigned engine, int light)
{
    setup(V_PART,PART_303A);
    CHECK(engine_bass_select_preset(0,engine,0,&proj.sound)==0);
    for(int i=0;i<1024&&engine_bass_preset_pending(0);i++) audio(1);
    CHECK(!engine_bass_preset_pending(0));
    CHECK(engine_bass_sound_bank(&proj.sound,bidx())==(int)engine);
    proj.set.palette=light?5:0;
    palette_set(proj.set.palette);
    build_pages();
}
static void captured(const char *owner,int light,int p,int endpoint,int synth)
{
    char name[96];
    *page_of(V_PART)=p; build_pages(); CHECK(cur_page()==p);
    const int values[4]={40,40,80,100};
    for(int k=0;k<4;k++){
        int wanted=endpoint ? ((k&1)?127:0) : values[k];
        pref_t pstage=pg.r[p][k];
        pref_set(pstage,wanted);
        audio(12); /* consume each queued S1 stage edit before sending the next */
        CHECK(pref_get(pstage)==wanted);
    }
    if(synth){
        s1_patch_snapshot s;
        CHECK(engine_s1_patch_snapshot(0,&s));
    } else {
        ui_adsr_t v; CHECK(adsr_row(p)); adsr_values(&v,p); CHECK(v.enabled==3&&v.present==15);
    }
    ui.msg_until=0; ui.touch_until=0; ui.touched=-1; memset(blit_hash,0,sizeof blit_hash); memset(cv_tile_valid,0,sizeof cv_tile_valid); ui_frame();
    snprintf(name,sizeof name,"%s-%s-%d",owner,light?"light":"dark",endpoint);
    cv_begin(240,15,SOUND_FACE);
    for(int k=0;k<4;k++){
        char number[24],unit[8],letter[3]={"ADSR"[k],' ',0};
        pref_value(pg.r[p][k],number,unit);
        if(!strcmp(unit,"%")){strcat(number,unit);unit[0]=0;}
        int width=tw(&FONT_T,letter)+tw(&FONT_XS,number)+(unit[0]?1+tw(&FONT_XS,unit):0);
        int x=31+59*k-width/2;
        x=cv_text(x,2,&FONT_T,letter,SOUND_GRAY);
        int baseline=2+FONT_T.cap.bot-FONT_XS.cap.bot;
        x=cv_text(x,baseline,&FONT_XS,number,SOUND_GRAY);
        if(unit[0])cv_text(x+1,baseline,&FONT_XS,unit,C_GRAY);
    }
    for(int y=0;y<15;y++)for(int x=4;x<236;x++)
        CHECK(fb[(54+y)*240+x]==cv_px[y*240+x]);
    shot(name);witnessed++;
}
static void inactive(int engine,int light)
{
    prime(engine,light);
    *page_of(V_PART)=0; build_pages(); CHECK(cur_page()==0);
    memset(blit_hash,0,sizeof blit_hash); memset(cv_tile_valid,0,sizeof cv_tile_valid); ui_frame();
    char name[72]; snprintf(name,sizeof name,"%s-%s-inactive",engine==ORIGINAL_SOUND_SYNTHONE?"s1":"sj6",light?"light":"dark");
    unsigned curve=0;
    for(int y=154;y<=188;y++)for(int x=13;x<=227;x++)
        curve+=fb[y*240+x]==swap16(SOUND_WHITE);
    CHECK(curve>20);
    shot(name);witnessed++;
}
int main(void)
{
    for(int light=0;light<2;light++){
        for(int t=0;t<2;t++){
            prime(ORIGINAL_SOUND_SYNTHONE,light);
            int filter=owner_page(R_S1PATCH,5); CHECK(filter>=0);
            captured("s1-filter",light,filter,t,1);
            prime(ORIGINAL_SOUND_SYNTHONE,light);
            int amp=owner_page(R_S1PATCH,9); CHECK(amp>=0);
            captured("s1-amp",light,amp,t,1);
            prime(ORIGINAL_SOUND_JUNO,light);
            int juno=owner_page(R_ENG,5); CHECK(juno>=0);
            captured("sj6-amp",light,juno,t,0);
        }
        inactive(ORIGINAL_SOUND_SYNTHONE,light);
        inactive(ORIGINAL_SOUND_JUNO,light);
    }
    CHECK(witnessed==16);
    puts("Selected ADSR RGB565: 12 matched active value bands and 4 native context plots");
    return 0;
}
