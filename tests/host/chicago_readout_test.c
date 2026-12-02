/* SPDX-License-Identifier: GPL-3.0-only */
/* Current Chicago/Miami renderer and engine: read-only STATUS is a real cell. */
#define CHICAGO_PRESENTATION_NO_MAIN
#include "chicago_presentation_test.c"
#include "ui_sound_footer_oracle.h"
static const char *output_dir;
static void check_readout(const char *status,int selected,const char *name)
{
    int snd=row(R_BENGINE,0),v=bidx();
    *page_of(V_PART)=selected?snd:snd-1;
    sound_t before=proj.sound;int page=cur_page(),sw=save_wait;
    uint32_t dirty=ui.dirty,serial=engine_bass_choice_serial(),rev=song_structure_revision;
    pref_t refs[4];memcpy(refs,pg.r[snd],sizeof refs);
    shot(output_dir,name);
    CHECK(!memcmp(&before,&proj.sound,sizeof before));
    CHECK(!memcmp(refs,pg.r[snd],sizeof refs));
    CHECK(cur_page()==page && ui.dirty==dirty && save_wait==sw);
    CHECK(engine_bass_choice_serial()==serial && song_structure_revision==rev);
    CHECK(refs[0].kind==R_BENGINE && refs[1].kind==R_BPRESET);
    CHECK(refs[2].kind==R_BSTATUS && refs[2].b==v && refs[3].kind==R_NONE);
    CHECK(pref_read_only(refs[2]));
    char num[16],unit[8];pref_value_of(refs[2],pref_get(refs[2]),num,unit);
    CHECK(!strcmp(num,status) && !unit[0]);
    if(selected){
        int cx=197;
        cv_begin(240,FONT_B.h,SOUND_FACE);text_c(cx,0,&FONT_B,status,SOUND_INK);
        for(int y=0;y<FONT_B.h;y++)for(int x=163;x<233;x++)
            CHECK(fb[(171+y)*240+x]==cv_px[y*240+x]);
        cv_begin(240,FONT_T.h,SOUND_FACE);text_c(cx,0,&FONT_T,"STATUS",SOUND_INK);
        for(int y=0;y<FONT_T.h;y++)for(int x=163;x<233;x++)
            CHECK(fb[(65+y)*240+x]==cv_px[y*240+x]);
    }else{
        cv_begin(240,FONT_T.h,SOUND_FACE);text_r(223,0,&FONT_T,"SOUND",SOUND_GRAY);
        for(int y=0;y<FONT_T.h;y++)for(int x=194;x<224;x++)
            CHECK(fb[(199+y)*240+x]==cv_px[y*240+x]);
    }
    expect_sound_step_footer();
}
static void inert_status_knobs(int v)
{
    *page_of(V_PART)=row(R_BENGINE,0);
    for(int k=2;k<4;k++)for(int d=-1;d<=1;d+=2) {
        sound_t before=proj.sound;uint32_t serial=engine_bass_choice_serial(),dirty=ui.dirty;
        int pending=engine_bass_preset_pending(v),sw=save_wait,page=cur_page();
        enc_acc[EN_K1+k]=d;now_ms+=1000;ui_input_only();
        CHECK(!memcmp(&before,&proj.sound,sizeof before));
        CHECK(engine_bass_choice_serial()==serial && engine_bass_preset_pending(v)==pending);
        CHECK(ui.dirty==dirty && save_wait==sw && cur_page()==page);
    }
}
static void cases(int v,int bank)
{
    static const char *const names[]={"READY","WAIT","HELD","BEND","WAIT","INPUT","WAIT"};
    fixture(v,bank);for(int i=0;i<3;i++)audio();check_readout("READY",1,"ready");check_readout("READY",0,"unselected-ready");
    int p=bank?1:ORIGINAL_CHICAGO_CUTOFF;
    pref_t ref=PR(R_ENG,T_303,v,p);int value=pref_get(ref);
    pref_set(ref,value==127?126:value+1);audio();
    CHECK(engine_bass_preset_edited(v));check_readout("READY",1,"edited-ready");
    inert_status_knobs(v);
    /* An unsupported retained tag is quarantined; rendering cannot adopt or
     * repair it silently. It does not invent a legacy standalone USER cell. */
    bass_sound_tag_t known=proj.sound.bass[v];memset(proj.sound.bass[v].bytes,0,sizeof known);
    CHECK(engine_bass_sound_validate(&proj.sound)==-9);build_pages();
    check_readout("READY",1,"invalid-tag-runtime-ready");inert_status_knobs(v);
    proj.sound.bass[v]=known;CHECK(!engine_bass_sound_validate(&proj.sound));build_pages();
    for(int cause=1;cause<=6;cause++) {
        fixture(v,bank);for(int i=0;i<3;i++)audio();
        if(cause==2) {engine_bass_on(v,48,100,0);audio();}
        if(cause==3)engine_bass_wheel_owners(1u<<v);
        if(cause==5)engine_bass_on(v,48,100,0); /* queued input precedes publication */
        request(v,bank^1);
        if(cause==4) {proj.arr.lane[0].used=1;proj.arr.lane[0].t=T_303;proj.arr.lane[0].v=v;}
        if(cause==6)unstable=1; /* Existing fixture injects a torn query into the real UI. */
        /* Stored automation leaves an otherwise ready factory request eligible. */
        int pending=cause==4?1:cause;
        CHECK((cause==6?cancel_test_pending(v):engine_bass_preset_pending(v))==pending);
        check_readout(names[cause],1,"pending");check_readout(names[cause],0,"unselected-pending");
        if(cause!=6)inert_status_knobs(v);
        if(cause==2) {
            engine_bass_off(v);audio();CHECK(engine_bass_preset_pending(v)==2);
            check_readout("HELD",1,"release-tail");
        }
        unstable=0;*page_of(V_PART)=row(R_BENGINE,0);patch();
        CHECK(!engine_bass_preset_pending(v) && ui.view==V_PART);
        if(cause==2) {engine_bass_off(v);audio();}
    }
}
int main(int argc,char **argv)
{
    CHECK(argc==2);output_dir=argv[1];boot();run_ms(50);engine_guard_enable(0);
    for(int v=0;v<2;v++)for(int bank=0;bank<2;bank++)cases(v,bank);
    printf("PASS %u current STATUS checks: native pixels, real wait reasons, actions and read-only knob/state invariants\n",checks);
    return 0;
}
