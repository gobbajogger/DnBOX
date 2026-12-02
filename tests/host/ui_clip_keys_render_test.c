/* SPDX-License-Identifier: GPL-3.0-only */
#include "actual-clip-key-host.inc"
#include <assert.h>
static void save_strip(const char *name)
{
 FILE *f=fopen(name,"wb");
 assert(f);
 assert(fwrite(cv_px,2,240*82,f)==240*82);
 assert(!fclose(f));
}
static void check_mode_strip(void)
{
 uint32_t sig=0;
 for(unsigned light=0;light<2;light++)for(unsigned modes=0;modes<16;modes++){
  proj.set.palette=light?5:1;
  palette_set(proj.set.palette);
  ck.on=modes&7u;
  ck.fl=(ck.fl&~CK_F_LATCH)|((modes&8u)?CK_F_LATCH:0);
  uint16_t keybed[240*(82-23)];
  for(unsigned page=0;page<=3;page++){
   ck.pg=page;
   ck_t saved=ck;
   settings_t settings=proj.set;
   assert(smk_ck_panel(&sig,0));
   assert(!smk_ck_panel(&sig,0));
   assert(!memcmp(&saved,&ck,sizeof ck));
   assert(!memcmp(&settings,&proj.set,sizeof settings));
   assert(cv_w==240 && cv_h==82);
   for(unsigned tab=0;tab<4;tab++){
    unsigned x=3+tab*59;
    assert(cv_px[4*240+x]==swap16(UI_N_FACE));
    assert(cv_px[16*240+x+54]==swap16(UI_N_EDGE));
    assert(cv_px[7*240+x]==swap16((modes&(1u<<tab))?UI_N_ACCENT:UI_N_FACE));
    assert(cv_px[18*240+x+8]==swap16(page==tab+1?C_WHITE:C_BLACK));
    assert(cv_px[19*240+x+46]==swap16(page==tab+1?C_WHITE:C_BLACK));
    assert(cv_px[4*240+x+55]==swap16(C_BLACK));
   }
   if(page)assert(!memcmp(keybed,cv_px+240*23,sizeof keybed));
   else memcpy(keybed,cv_px+240*23,sizeof keybed);
   if(modes==5 && page==2)
    save_strip(light?"light-mode-strip.rgb565be":"dark-mode-strip.rgb565be");
  }
 }
}
int main(void){
 unsigned checked=0;uint16_t previous[240*138];
 proj.set.ck_ch=2;proj.set.ck_gate=4;proj.set.ck_rate=8;
 for(unsigned light=0;light<2;light++)for(unsigned pg=1;pg<=3;pg++)for(unsigned field=0;field<(pg==3?9u:4u);field++){
  palette_set(light?5:1);
  ck.pg=pg|(CK_PAGE_FIELDS[pg-1][field]<<4);ck_t saved=ck;settings_t settings=proj.set;
  cv_begin(240,138,C_BLACK);cv_band(0,138);ck_page_draw();
  assert(!memcmp(&saved,&ck,sizeof ck));assert(!memcmp(&settings,&proj.set,sizeof settings));
  int height=pg==3?11:14,x=6+(int)(field/5)*116,y=16+(int)(field%5)*height;
  assert(cv_px[(y+2)*240+x]==swap16(UI_N_ACCENT));
  assert(cv_px[(y+height-1)*240+x]==swap16(UI_N_EDGE));
  assert(cv_px[(y+2)*240+x+2]==swap16(UI_N_SELECT));
  unsigned ink=0;for(unsigned i=0;i<240*138;i++)ink+=cv_px[i]!=swap16(C_BLACK);assert(ink>0);
  if(field)assert(memcmp(previous,cv_px,sizeof previous));memcpy(previous,cv_px,sizeof previous);
  char name[64];sprintf(name,"%spage-%u-field-%u.rgb565be",light?"light-":"",pg,field);FILE*f=fopen(name,"wb");assert(f);
  assert(fwrite(cv_px,2,240*138,f)==240*138);assert(!fclose(f));checked++;
 }
 uint32_t sig=0;ck_t saved=ck;assert(smk_ck_panel(&sig,1));assert(!memcmp(&saved,&ck,sizeof ck));
 assert(cv_w==240 && cv_h==82);save_strip("keys-strip.rgb565be");
 proj.set.palette=1;palette_set(proj.set.palette);
 assert(smk_ck_panel(&sig,1));assert(!smk_ck_panel(&sig,0));
 proj.set.palette=5;palette_set(proj.set.palette);
 assert(smk_ck_panel(&sig,0));assert(!smk_ck_panel(&sig,0));
 assert(cv_px[240*81+239]==swap16(C_BLACK));
 check_mode_strip();
 assert(checked==34);printf("PASS actual clip-key graphics: %u selected-field states and 128 mode strip states\n",checked);return 0;
}
