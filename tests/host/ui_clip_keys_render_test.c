/* SPDX-License-Identifier: GPL-3.0-only */
#include "actual-clip-key-host.inc"
#include <assert.h>
#include <math.h>
#include <stdlib.h>

#if X0X_UI_SMALL_CANVAS
void cv_commit_main_band(unsigned band) { (void)band; }
#endif

static double linear_channel(unsigned channel, unsigned max)
{
 double v = (double)channel / max;
 return v <= .04045 ? v / 12.92 : pow((v + .055) / 1.055, 2.4);
}

static double luminance(uint16_t pixel)
{
 uint16_t c = swap16(pixel);
 return .2126 * linear_channel(c >> 11, 31) +
        .7152 * linear_channel((c >> 5) & 63, 63) +
        .0722 * linear_channel(c & 31, 31);
}

static void check_chip_contrast(void)
{
 for (int theme = 0; theme < 2; theme++)
  for (int on = 0; on < 2; on++) {
   palette_set(theme ? 5 : 0);
   ck.on = on ? CK_M_SCALE | CK_M_CHORD | CK_M_ARP : 0;
   ck.fl = on ? CK_F_LATCH : 0;
   uint32_t sig = 0;
   assert(smk_ck_panel(&sig, 1));
   for (int chip = 0; chip < 4; chip++) {
    int x = 3 + chip * 59;
    double bg = luminance(cv_px[10 * 240 + x + 7]);
    unsigned readable = 0;
    for (int y = 7; y < 15; y++)
     for (int col = x + 9; col < x + 45; col++) {
      double fg = luminance(cv_px[y * 240 + col]);
      double ratio = (fmax(fg, bg) + .05) / (fmin(fg, bg) + .05);
      readable += ratio >= 4.5;
     }
    if (readable < 12)
     fprintf(stderr, "chip contrast: theme=%d on=%d chip=%d readable=%u bg=%f\n", theme, on, chip, readable, bg);
    assert(readable >= 12);
   }
  }
}

static void render_page(uint16_t pixels[240 * 138])
{
#if X0X_UI_SMALL_CANVAS
 ck_page_scene scene;
 ck_page_snapshot(&scene);
 for (unsigned band = 0; band < 2; band++) {
  cv_window(240, 138, band * 69, 69, C_BLACK);
  ck_page_draw(&scene, band);
  memcpy(pixels + band * 69 * 240, cv_px, 69 * 240 * sizeof *pixels);
 }
#else
 cv_begin(240, 138, C_BLACK);
 cv_band(0, 138);
 ck_page_draw();
 memcpy(pixels, cv_px, 240 * 138 * sizeof *pixels);
#endif
}

static void check_key_order(uint16_t pixels[240 * 138])
{
 ck.pg = 1 | CK_E_ON << 4;
 memset(ck.keys, 0, sizeof ck.keys);
 for (int theme = 0; theme < 2; ++theme) {
  palette_set(theme ? 5 : 0);
  render_page(pixels);
  double white = luminance(pixels[82 * 240 + 12]);
  double black = luminance(pixels[82 * 240 + 20]);
  assert((white + .05) / (black + .05) >= 3);
 }
}

int main(void){
 unsigned checked=0;uint16_t previous[240*138], pixels[240*138];
 palette_set(getenv("CLIP_KEYS_LIGHT") ? 5 : 1);
 proj.set.ck_ch=2;proj.set.ck_gate=4;proj.set.ck_rate=8;
 for(unsigned pg=1;pg<=3;pg++)for(unsigned field=0;field<(pg==3?9u:4u);field++){
  ck.pg=pg|(CK_PAGE_FIELDS[pg-1][field]<<4);ck_t saved=ck;settings_t settings=proj.set;
  render_page(pixels);
  assert(!memcmp(&saved,&ck,sizeof ck));assert(!memcmp(&settings,&proj.set,sizeof settings));
  unsigned rows = pg == 3 ? 5 : 2;
  for (unsigned item = 0; item < (pg == 3 ? 9u : 4u); item++) {
   unsigned x = 4 + (item / rows) * 120;
   unsigned y = pg == 3 ? 2 + (item % rows) * 12 : 8 + (item % rows) * 30;
   assert((pixels[(y + 4) * 240 + x] == swap16(C_WHITE)) == (item == field));
  }
  if (pg < 3 && field == 2)
   assert(pixels[15 * 240 + 233] == swap16(C_BLACK));
  unsigned ink=0;for(unsigned i=0;i<240*138;i++)ink+=pixels[i]!=swap16(C_BLACK);assert(ink>0);
  if(field)assert(memcmp(previous,pixels,sizeof previous));memcpy(previous,pixels,sizeof previous);
  char name[64];sprintf(name,"page-%u-field-%u.rgb565be",pg,field);FILE*f=fopen(name,"wb");assert(f);
  assert(fwrite(pixels,2,240*138,f)==240*138);assert(!fclose(f));checked++;
 }
 uint32_t sig=0;ck_t saved=ck;assert(smk_ck_panel(&sig,1));assert(!memcmp(&saved,&ck,sizeof ck));
 assert(cv_w==240 && cv_h==82);FILE*f=fopen("keys-strip.rgb565be","wb");assert(f);assert(fwrite(cv_px,2,240*82,f)==240*82);fclose(f);
 check_chip_contrast();
 check_key_order(pixels);
 assert(checked==17);printf("PASS actual clip-key graphics: %u selected-field states and chip contrast in both palettes\n",checked);return 0;
}
