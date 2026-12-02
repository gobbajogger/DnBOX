/* S1 extra mod route (wheel target) knob: the page without readout, and the readout at every
 * distinct wheel text, dark and light. Outside the repo; same snap/touch/theme as paint-readout.c.
 * Names: s1route-<part>-<view>-p<page>-k<k>-none-<theme>.png, s1route-<part>-<view>-p<page>-k<k>-v<val>-<theme>.png */
#define SMC_UI_MAIN smc_fixture_main
#include "/workspace/fw-ux/tests/host/smc_ui_test.c"
#include <stdarg.h>
static int L;
static void theme(void){proj.set.palette=L?5:0;palette_set(proj.set.palette);}
static void snap(const char *fmt, ...){char n[160],m[200];va_list ap;va_start(ap,fmt);vsnprintf(n,sizeof n,fmt,ap);va_end(ap);
 snprintf(m,sizeof m,"%s-%s",n,L?"light":"dark");memset(blit_hash,0,sizeof blit_hash);memset(cv_tile_valid,0,sizeof cv_tile_valid);ui_frame();shot(m);}
static void touch(int k){ui.touched=k;ui.touch_view=ui.view;ui.touch_part=ui.part;ui.touch_page=(uint8_t)cur_page();ui.touch_until=plat_ms()+5000;}
static int s1voice(int v){
 if(engine_bass_bank(v)!=ORIGINAL_SOUND_SYNTHONE){ if(engine_bass_select_preset(v,ORIGINAL_SOUND_SYNTHONE,0,&proj.sound))return 0;
  for(int i=0;i<2000 && (engine_bass_bank(v)!=ORIGINAL_SOUND_SYNTHONE || engine_bass_preset_pending(v));i++)audio_block();}
 return engine_bass_bank(v)==ORIGINAL_SOUND_SYNTHONE;}
static int open_page(int v,int g,int p){setup(V_PART,PART_303A+v);if(!s1voice(v))return 0;theme();
 s1_panel_group[v]=(uint8_t)g;*page_of(V_PART)=0;build_pages();*page_of(V_PART)=(uint8_t)p;build_pages();ui.touched=-1;ui_frame();return 1;}
int main(void){
 int shots=0,found=0;
 if(getenv("RO_SHOTS"))setenv("SMC_UI_SHOTS",getenv("RO_SHOTS"),1);
 for(L=0;L<2;L++) for(int v=0;v<2;v++) for(int g=0;g<S1_UI_GROUPS;g++){
  if(!open_page(v,g,0)){printf("FAIL synthone select voice %d\n",v);return 1;}
  if(!s1_direct_editor()){printf("not direct editor v%d g%d\n",v,g);continue;}
  int np=pg.n;
  for(int p=0;p<np;p++)for(int k=0;k<4;k++){
   open_page(v,g,p); if(cur_page()!=p)continue;
   pref_t r=pg.r[cur_page()][k];
   if(!(r.kind==R_S1PATCH && s1_ref_id(r)==S1_EXTRA_MOD_ROUTE))continue;
   if(!L)found++;
   const x0x_param_t *d=pref_desc(r); int max=d?d->max:0, orig=pref_get(r);
   printf("FOUND 303%s group %d page %d/%d k%d max=%d orig=%d %s\n",v?"B":"",g,p,np,k,max,orig,L?"light":"dark");
   snap("s1route-303%s-g%02d-p%d-k%d-none",v?"B":"",g,p,k);shots++;
   char prev[48]="\x01";
   for(int val=0;val<=max;val++){
    char txt[48]; s1_wheel_text(val,txt);
    if(!strcmp(txt,prev))continue; strcpy(prev,txt);
    open_page(v,g,p); r=pg.r[cur_page()][k];
    pref_set(r,val); build_pages(); touch(k);
    snap("s1route-303%s-g%02d-p%d-k%d-v%03d",v?"B":"",g,p,k,val);shots++;
    printf("SHOT v=%d text=\"%s\" %s\n",val,txt,L?"light":"dark");
   }
  }
 }
 printf("found %d route knobs, painted %d frames\n",found,shots);
 if(!found){puts("FAIL no S1 mod route knob");return 1;}
 puts("PASS paint-s1route");return 0;}
