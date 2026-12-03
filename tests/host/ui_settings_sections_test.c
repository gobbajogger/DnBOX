/* SPDX-License-Identifier: GPL-3.0-only */
static char bt_name_fixture[21];
#define X0X_HOST_BLE_NAME bt_name_fixture
#define SMC_UI_MAIN unused_smc_ui_main
#include "smc_ui_test.c"
static void enter_group(int g){ui.msg_until=0;global_index();ui.list_sel=(uint8_t)g;list_enter();CHECK(ui.glo_section==g);}
static void check_list_row_alignment(const char *label, int top)
{
    uint16_t row[23 * 240];
    cv_begin(240, BAND_H, C_BLACK);
    draw_list(0);
    memcpy(row, cv_px + top * 240, sizeof row);
    cv_begin(240, 23, C_BLACK);
    cv_text(8, vc(&FONT_B, 1, 21), &FONT_B, label, C_WHITE);
    unsigned ink = 0;
    for (int y = 1; y < 22; y++)
        for (int x = 8; x < 8 + tw(&FONT_B, label); x++)
            if (cv_px[y * 240 + x] == swap16(C_WHITE)) {
                CHECK(row[y * 240 + x] == swap16(C_WHITE));
                ink++;
            }
    CHECK(ink > 0);
}
static unsigned gain_meter(void)
{
 int32_t out[512];unsigned peak=0;
 for(int k=0;k<96;k++)engine_render(out,256); /* drain the prior hit and settle the gain glide */
 eng_peak[PART_909]=0;engine_drum(0,DR_BD,.15f);
 for(int k=0;k<48;k++) {
  engine_render(out,256);
  if(eng_peak[PART_909]>peak)peak=eng_peak[PART_909];
 }
 return peak;
}
int main(void){
 setup(V_HOME,PART_909);pref_set(PR(R_ENG,T_MST,0,MST_PUMP),0);audio_due_ms=now_ms;run_ms(20);button_tap(B_GLO);CHECK(ui.glo_section==-1&&ui.list_n==6);ui_frame();shot("01-global-sections");
 for (int theme = 0; theme < 2; theme++) {
  palette_set(theme ? 5 : 0);
  check_list_row_alignment("MIDI + CLOCK", 0);
 }
 palette_set(proj.set.palette);
 project_t *keep=malloc(sizeof proj);CHECK(keep);memcpy(keep,&proj,sizeof proj);turn_ref(list_rows[0],1,EN_ALGO);CHECK(!memcmp(keep,&proj,sizeof proj));
 pref_t seen[48];int count=0;const int counts[]={9,5,15,3,5,2+X0X_UI_PERF};   /* AUDIO also exposes five independent lane gains. */
 for(int g=0;g<6;g++){
  enter_group(g);CHECK(ui.list_n==counts[g]);for(int i=0;i<ui.list_n;i++){pref_t r=list_rows[i];CHECK(r.kind!=R_HDR&&r.kind!=R_SECTION);for(int j=0;j<count;j++)CHECK(memcmp(&r,&seen[j],sizeof r));seen[count++]=r;}
  ui_frame();char name[40];snprintf(name,sizeof name,"group-%d",g);shot(name);
  button_tap(B_HOME);CHECK(ui.glo_section==-1&&ui.list_sel==g);
 }
 CHECK(count==39+X0X_UI_PERF);CHECK(!memcmp(keep,&proj,sizeof proj));
 enter_group(0);for(int i=0;i<5;i++)CHECK(list_rows[3+i].a==part_at(i));list_move(8);CHECK(ui.list_sel==8&&ui.list_top==3);ui_frame();shot("midi-scroll");button_tap(B_HOME);list_enter();CHECK(ui.list_sel==8&&ui.list_top==3);
 button_tap(B_GLO);CHECK(ui.view!=V_GLO);button_tap(B_GLO);CHECK(ui.glo_section==-1&&ui.list_sel==0);
 /* Physical > entry consumes the held repeat until release, including clip mode. */
 clip_grid_mode=clip_on=1;memset(&host_arw,0,sizeof host_arw);arrows_held=2;host_arrows();CHECK(ui.glo_section==0);int value=pref_get(list_rows[0]);
 /* A foreground settings page still claims the physical action key. */
 CHECK(!strcmp(action_key_cue(),"SCALE"));
 for(int t=0;t<20;t++){now_ms+=80;host_arrows();CHECK(pref_get(list_rows[0])==value);}arrows_held=0;host_arrows();arrows_held=2;host_arrows();CHECK(pref_get(list_rows[0])==value+1);arrows_held=0;host_arrows();
 /* Physical < leaves a section like HOME; the held repeat never edits a row. */
 enter_group(3);ui.list_sel=1;int v3=pref_get(list_rows[1]);memset(&host_arw,0,sizeof host_arw);arrows_held=1;host_arrows();CHECK(ui.glo_section==-1&&ui.list_sel==3);
 for(int t=0;t<20;t++){now_ms+=80;host_arrows();CHECK(ui.glo_section==-1&&ui.list_sel==3);}arrows_held=0;host_arrows();ui_frame();shot("back-arrow");
 list_enter();CHECK(ui.glo_section==3&&ui.list_sel==1&&pref_get(list_rows[1])==v3);
 enter_group(5);CHECK(ui.list_n==2+X0X_UI_PERF);
 CHECK(list_rows[X0X_UI_PERF].kind==R_ACT&&list_rows[X0X_UI_PERF].a==ACT_ABOUT);
 CHECK(list_rows[1+X0X_UI_PERF].kind==R_BATT);clip_grid_mode=clip_on=0;
 enter_group(1);
 CHECK(list_rows[4].kind==R_BTNAME&&!strcmp(pref_name(list_rows[4]),"PEERS"));
 enter_group(4);ui.list_sel=4;list_enter();CHECK(ui.overlay==O_ASK&&ui.ask_act==ACT_RESET);ui_frame();shot("reset-confirmation");button_tap(B_HOME);CHECK(ui.overlay==O_LIST&&ui.glo_section==4&&ui.list_sel==4);
 /* Connected-name bounds and marquee are covered by ui_peer_names_test.c. */
 enter_group(2);ui.list_sel=1;pref_set(PR(R_USBFULL,0,0,0),0);ui_frame();shot("audio-long-enum");
 CHECK(list_rows[2].kind==R_FINETUNE);
 CHECK(pref_get(PR(R_FINETUNE,0,0,0))==64 && proj.set.rsv_bright==0);
 pref_set(PR(R_FINETUNE,0,0,0),64);
 CHECK(proj.set.rsv_bright==0 && pref_get(PR(R_FINETUNE,0,0,0))==64);
 pref_set(PR(R_FINETUNE,0,0,0),80);
 CHECK((int8_t)proj.set.rsv_bright==16 && pref_get(PR(R_FINETUNE,0,0,0))==80);
 pref_set(PR(R_FINETUNE,0,0,0),64);
 CHECK(proj.set.rsv_bright==0);
 /* Tune and QUEUE MUTES share the old brightness byte: each keeps the other */
 CHECK(pref_get(PR(R_QUEUEMUTE,0,0,0))==0 && !seq.queued_mutes);           /* default off */
 pref_set(PR(R_FINETUNE,0,0,0),0);  CHECK(PROJ_TUNE_OF(&proj.set)==-64 && !PROJ_QMUTE_OF(&proj.set));
 pref_set(PR(R_QUEUEMUTE,0,0,0),1); CHECK(PROJ_TUNE_OF(&proj.set)==-64 && PROJ_QMUTE_OF(&proj.set) && seq.queued_mutes);
 CHECK(pref_get(PR(R_FINETUNE,0,0,0))==0 && pref_get(PR(R_QUEUEMUTE,0,0,0))==1);
 pref_set(PR(R_FINETUNE,0,0,0),127); CHECK(PROJ_TUNE_OF(&proj.set)==63 && PROJ_QMUTE_OF(&proj.set));
 pref_set(PR(R_FINETUNE,0,0,0),44);  CHECK(PROJ_TUNE_OF(&proj.set)==-20 && pref_get(PR(R_FINETUNE,0,0,0))==44);
 pref_set(PR(R_QUEUEMUTE,0,0,0),0); CHECK(PROJ_TUNE_OF(&proj.set)==-20 && !PROJ_QMUTE_OF(&proj.set) && !seq.queued_mutes);
 pref_set(PR(R_FINETUNE,0,0,0),64);  CHECK(proj.set.rsv_bright==0);
 /* Every physical lane has an independently editable gain, without moving its fader. */
 enter_group(2);
 static const char *const gain_names[]={"909 GAIN","808 GAIN","BREAK GAIN","BASS B GAIN","BASS A GAIN"};
 uint8_t faders[NPARTS];
 for(int p=0;p<NPARTS;p++)faders[p]=proj.sound.v[T_MIX][p][MX_LEVEL];
 for(int pos=0;pos<NPARTS;pos++) {
  pref_t r=list_rows[10+pos];char num[36],unit[8];
  CHECK(r.a==part_at(pos));CHECK(!strcmp(pref_name(r),gain_names[pos]));
  CHECK(pref_desc(r)->max==24 && pref_get(r)==12);
  pref_value(r,num,unit);CHECK(!strcmp(num,"0")&&!strcmp(unit,"dB"));
  /* The real panel encoder follows the selected scrolled row. */
  list_move(10+pos-ui.list_sel);CHECK(ui.list_sel==10+pos&&ui.list_top<=ui.list_sel);
  CHECK(ui.list_sel<ui.list_top+visible_list_rows());
  ui.dirty=0;now_ms+=500;enc_acc[EN_ALGO]=1;input();
  CHECK(pref_get(r)==13&&ui_dirty());
  for(int other=0;other<NPARTS;other++) {
   CHECK(pref_get(list_rows[10+other])==(other==pos?13:12));
   CHECK(proj.sound.v[T_MIX][other][MX_LEVEL]==faders[other]);
  }
  pref_value(r,num,unit);CHECK(!strcmp(num,"+1")&&!strcmp(unit,"dB"));
  pref_set(r,-100);CHECK(pref_get(r)==0);pref_value(r,num,unit);CHECK(!strcmp(num,"-12")&&!strcmp(unit,"dB"));
  pref_set(r,100);CHECK(pref_get(r)==24);pref_value(r,num,unit);CHECK(!strcmp(num,"+12")&&!strcmp(unit,"dB"));
  CHECK(tw(&FONT_B,gain_names[pos])+tw(&FONT_B,num)+tw(&FONT_XS,unit)+18<=226);
  ui_frame();char frame[40];snprintf(frame,sizeof frame,"audio-gain-%d-max",pos);shot(frame);
  pref_set(r,12);CHECK(pref_get(r)==12);
 }
 /* Scrolled selection survives leaving and reopening AUDIO. Both palettes fit. */
 int gain_sel=ui.list_sel,gain_top=ui.list_top;button_tap(B_HOME);list_enter();
 CHECK(ui.glo_section==2&&ui.list_sel==gain_sel&&ui.list_top==gain_top);
 for(int pos=0;pos<NPARTS;pos++)pref_set(list_rows[10+pos],pos*6);
 for(int light=0;light<2;light++) {
  pref_set(PR(R_PALETTE,0,0,0),light?5:1);ui_frame();shot(light?"audio-gains-light":"audio-gains-amber");
 }
 /* Undoing the first gain edit restores the legacy untagged bytes and live gain. */
 setup(V_HOME,PART_909);enter_group(2);pref_t gain=list_rows[10];
 sound_t initial_sound=proj.sound;undo_start();unsigned normal=gain_meter();CHECK(normal>0&&normal<8000);
 pref_set(gain,24);CHECK(undo_commit_stable());unsigned louder=gain_meter();CHECK(louder>normal*3);
 do_undo(0);CHECK(!memcmp(&proj.sound,&initial_sound,sizeof initial_sound));CHECK(pref_get(gain)==12);
 unsigned undone=gain_meter();CHECK(undone*2<louder&&undone>normal*9/10&&undone<normal*11/10);
 do_undo(1);CHECK(pref_get(gain)==24);unsigned redone=gain_meter();CHECK(redone>undone*3);
 CHECK(proj.sound.v[T_MIX][PART_909][MX_LEVEL]==initial_sound.v[T_MIX][PART_909][MX_LEVEL]);
 printf("lane gain meter normal=%u boosted=%u undo=%u redo=%u\n",normal,louder,undone,redone);
 free(keep);printf("settings sections PASS %u checks\n",checks);return 0;
}
