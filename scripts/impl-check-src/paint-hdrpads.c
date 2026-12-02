/* Header where the pre-merge lane drew "PADS <rate>" (division_pad_owner() != 0): 303 A/B on
 * PART and SEQ, each bass bank, freeplay off/on, dark and light. Prints div_owner per frame.
 * Names: hdrpads-<303|303B>-<part|seq>-<bank>-fp<0|1>-<dark|light>.png. Outside the repo. */
#define SMC_UI_MAIN smc_fixture_main
#include "/workspace/fw-ux/tests/host/smc_ui_test.c"
static int L;
static void theme(void){proj.set.palette=L?5:0;palette_set(proj.set.palette);}
static int bank_to(int v,int bank){
 if(engine_bass_bank(v)!=bank){ if(engine_bass_select_preset(v,bank,0,&proj.sound))return 0;
  for(int i=0;i<2000 && (engine_bass_bank(v)!=bank || engine_bass_preset_pending(v));i++)audio_block();}
 return engine_bass_bank(v)==bank;}
int main(void){
 static const struct{int b;const char*n;}K[]={{ORIGINAL_SOUND_MIAMI,"miami"},{ORIGINAL_SOUND_CHICAGO,"chicago"},{ORIGINAL_SOUND_JUNO,"juno"},{ORIGINAL_SOUND_SYNTHONE,"s1"}};
 static const struct{int v;const char*n;}V[]={{V_PART,"part"},{V_SEQ,"seq"}};
 int shots=0,owned=0;
 for(L=0;L<2;L++)for(int v=0;v<2;v++)for(unsigned ki=0;ki<4;ki++)for(unsigned vi=0;vi<2;vi++)for(int fp=0;fp<2;fp++){
  setup(V[vi].v,PART_303A+v);
  if(!bank_to(v^1,ORIGINAL_SOUND_CHICAGO==K[ki].b?ORIGINAL_SOUND_JUNO:ORIGINAL_SOUND_CHICAGO)){}
  if(!bank_to(v,K[ki].b)){printf("SKIP bank %s voice %d not selectable\n",K[ki].n,v);continue;}
  theme();ui.freeplay[v]=(uint8_t)fp;build_pages();ui.touched=-1;
  int own=division_pad_owner(); if(own)owned++;
  char n[120];snprintf(n,sizeof n,"hdrpads-303%s-%s-%s-fp%d-%s",v?"B":"",V[vi].n,K[ki].n,fp,L?"light":"dark");
  memset(blit_hash,0,sizeof blit_hash);memset(cv_tile_valid,0,sizeof cv_tile_valid);ui_frame();shot(n);shots++;
  printf("SHOT %s div_owner=%d\n",n,own!=0);
 }
 printf("painted %d frames, %d with div_owner\n",shots,owned);
 if(!owned){puts("FAIL no div_owner state");return 1;}
 puts("PASS paint-hdrpads");return 0;}
