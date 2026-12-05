/* SPDX-License-Identifier: GPL-3.0-only */
#define SMC_UI_MAIN unused_smc_ui_main
#include "smc_ui_test.c"
static void test_pictogram_edges(void)
{
 setup(V_HOME, PART_909);
 int previous=0;
 for (int scale=1; scale<=3; scale++) {
  cv_begin(240,KNOB_H,C_BLACK);
  ui_pictogram(8,4,UI_G_NEXT,scale,C_WHITE);
  int blended=0;
  for (int y=0; y<KNOB_H; y++) for (int x=0; x<240; x++) {
   uint16_t pixel=cv_px[y*240+x];
   if (x<8 || x>=8+9*scale || y<4 || y>=4+9*scale)
    CHECK(pixel==swap16(C_BLACK));
   else if (pixel!=swap16(C_BLACK) && pixel!=swap16(C_WHITE))
    blended++;
  }
  CHECK(blended>previous);
  previous=blended;
  cv_begin(240,KNOB_H,C_BLACK);
  ui_pictogram(8,4,UI_G_STOP,scale,C_WHITE);
  for (int i=0; i<240*KNOB_H; i++)
   CHECK(cv_px[i]==swap16(C_BLACK) || cv_px[i]==swap16(C_WHITE));
 }
}

static void test_pictogram_atlas(void)
{
 static const int palettes[]={0,5};
 for(unsigned p=0;p<sizeof palettes/sizeof palettes[0];p++) {
  palette_set(palettes[p]);
  for(int scale=1;scale<=3;scale++) {
   int size=9*scale;
   for(int id=0;id<UI_G_COUNT;id++) {
    cv_begin(32,32,C_BLACK);
    ui_pictogram(2,2,id,scale,C_WHITE);
    unsigned solids=0;
    for(int y=0;y<32;y++)for(int x=0;x<32;x++) {
     uint16_t pixel=cv_px[y*32+x];
     if(x<2||x>=2+size||y<2||y>=2+size)CHECK(pixel==swap16(C_BLACK));
     if(pixel==swap16(C_WHITE))solids++;
    }
    CHECK((solids>0)==(id!=UI_G_NONE));
   }
   for(int band=0;band<2;band++) {
    cv_begin(240,120,C_BLACK);
    for(int cell=0;cell<21;cell++) {
     int id=band*21+cell;
     if(id<UI_G_COUNT)
      ui_pictogram(6+cell%7*33+(27-size)/2,6+cell/7*37+(27-size)/2,id,scale,C_WHITE);
    }
    lcd_blit(0,band*120,240,120,cv_px);
   }
   char name[48];
   snprintf(name,sizeof name,"pictograms-%s-%dpx",p?"light":"dark",size);
   shot(name);
  }
 }
 palette_set(0);
}

int main(void)
{
 test_pictogram_edges();
 test_pictogram_atlas();
 const int views[]={V_HOME,V_SEQ,V_GEN,V_FX,V_MIX,V_SONG,V_GLO,V_PART};
 unsigned slots=0,pages=0;
 for(unsigned vi=0;vi<sizeof views/sizeof views[0];vi++)for(int part=0;part<NPARTS;part++) {
  setup(views[vi],part);
  int count=pg.n;
  for(int page=0;page<count;page++) {
   *page_of(views[vi])=page;build_pages();
   for(int i=0;i<4;i++) {
    pref_t r=pg.r[cur_page()][i];const x0x_param_t *d=pref_desc(r);if(!d)continue;
    slots++;
    for(int edge=0;edge<3;edge++) {
     int val=edge==0?0:edge==1?d->max/2:d->max;
     cv_begin(240,KNOB_H,C_BLACK);
     control_glyph(r,val,30,C_HI);
     for(int y=0;y<KNOB_H;y++)for(int x=0;x<240;x++)
      if(x<10 || x>50 || y<26 || y>50)CHECK(cv_px[y*240+x]==swap16(C_BLACK));
    }
   }
   project_t *b=malloc(sizeof proj);CHECK(b);memcpy(b,&proj,sizeof proj);ui_frame();CHECK(!memcmp(b,&proj,sizeof proj));free(b);
   pages++;
   if((part==PART_909 && views[vi]!=V_PART) || (part==PART_BRK && views[vi]==V_PART) || (part==PART_303B && views[vi]==V_SEQ)) {
    char name[80];snprintf(name,sizeof name,"shared-view%d-part%d-page%d",views[vi],part,page);shot(name);
   }
  }
 }
 /* Preserve the DJ master's neutral centre as well as pan and transpose. */
 pref_t pans[]={PR(R_ENG,T_MIX,0,MX_PAN),PR(R_BTRANS,0,0,0),PR(R_ENG,T_MST,0,MST_DJF)};
 for(int i=0;i<3;i++)for(int j=0;j<3;j++) {
  const x0x_param_t *d=pref_desc(pans[i]);int v=j==0?0:j==1?(d->max+1)/2:d->max;
  cv_begin(240,KNOB_H,C_BLACK);CHECK(control_glyph(pans[i],v,30,C_HI));
  int x=j==0?12:j==1?30:48;CHECK(cv_px[34*240+x]==swap16(C_HI));
 }
 cv_begin(240,KNOB_H,C_BLACK);CHECK(!control_glyph(PR(R_CLKOUT,0,0,0),0,30,C_HI));
 test_distinct_maps();
 printf("shared_glyph PASS (%u checks, %u mapped slots, %u pages)\n",checks,slots,pages);return 0;
}
