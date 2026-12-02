/* External tape-path CK harness (not the committed test). The extracted actual-clip-key-host.inc
 * hard-codes `static void ck_page_draw(void);` while the X0X_UI_SMALL_CANVAS body is
 * ck_page_draw(const ck_page_scene*, unsigned band); the macro below renames by argument count
 * (1 arg -> ck_page_draw_v, 2 args -> ck_page_draw_b) so both declarations coexist unedited.
 * main = the committed tests/host/ui_clip_keys_render_test.c loop, except each page is drawn the
 * way product smk_clip_lcd_draw (main_fm1.c ~793-800) does: snapshot, then 2 bands of
 * SMK_CLIP_BAND_ROWS via cv_window + ck_page_draw(&scene, band); band rows copied into one
 * 240x138 frame in place of cv_commit_main_band. CK_PAL picks the palette (committed: 1). */
#define CKPD_N(_1,_2,N,...) N
#define ck_page_draw(...) CKPD_N(__VA_ARGS__, ck_page_draw_b, ck_page_draw_v, x)(__VA_ARGS__)
#include "actual-clip-key-host.inc"
#include <assert.h>
/* product band commit is ui.c (not in this extract): here it records each committed band */
static uint16_t kframe[240*240]; static unsigned kbands, krows;
void cv_commit_main_band(unsigned band){unsigned off=band*cv_h*cv_w; if(off+cv_w*cv_h<=240*240){memcpy(kframe+off,cv_px,2u*cv_w*cv_h);} kbands++; if(band*cv_h+cv_h>krows)krows=band*cv_h+cv_h;}
#ifndef CK_PAL
#define CK_PAL 1
#endif
int main(void){
 unsigned checked=0;static uint16_t previous[240*138],frame[240*138];
 palette_set(CK_PAL);proj.set.ck_ch=2;proj.set.ck_gate=4;proj.set.ck_rate=8;
 for(unsigned pg=1;pg<=3;pg++)for(unsigned field=0;field<(pg==3?9u:4u);field++){
  ck.pg=pg|(CK_PAGE_FIELDS[pg-1][field]<<4);ck_t saved=ck;settings_t settings=proj.set;
  ck_page_scene scene;ck_page_snapshot(&scene);
  for(unsigned band=0;band<2u;band++){
   cv_window(240,2u*SMK_CLIP_BAND_ROWS,band*SMK_CLIP_BAND_ROWS,SMK_CLIP_BAND_ROWS,scene.black);
   ck_page_draw(&scene,band);
   assert(cv_w==240&&cv_h==SMK_CLIP_BAND_ROWS);
   memcpy(frame+band*SMK_CLIP_BAND_ROWS*240,cv_px,2u*240*SMK_CLIP_BAND_ROWS);
  }
  assert(!memcmp(&saved,&ck,sizeof ck));assert(!memcmp(&settings,&proj.set,sizeof settings));
  unsigned ink=0;for(unsigned i=0;i<240*138;i++)ink+=frame[i]!=swap16(C_BLACK);assert(ink>0);
  if(field && !memcmp(previous,frame,sizeof previous))printf("SAME-AS-PREVIOUS page %u field %u\n",pg,field);memcpy(previous,frame,sizeof previous);
  char name[64];sprintf(name,"page-%u-field-%u.rgb565be",pg,field);FILE*f=fopen(name,"wb");assert(f);
  assert(fwrite(frame,2,240*138,f)==240*138);assert(!fclose(f));checked++;
 }
 uint32_t sig=0;ck_t saved=ck;assert(smk_ck_panel(&sig,1));assert(!memcmp(&saved,&ck,sizeof ck));
 printf("keys strip cv_w=%u cv_h=%u committed bands=%u rows=%u\n",(unsigned)cv_w,(unsigned)cv_h,kbands,krows);
 FILE*f=fopen("keys-strip.rgb565be","wb");assert(f);
 if(kbands)assert(fwrite(kframe,2,240*krows,f)==240*krows); else assert(fwrite(cv_px,2,cv_w*cv_h,f)==cv_w*cv_h);fclose(f);
 assert(checked==17);printf("PASS tape ck harness: %u states palette %d\n",checked,CK_PAL);return 0;}
