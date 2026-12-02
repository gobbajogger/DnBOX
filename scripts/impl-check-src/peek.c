#define SMC_UI_MAIN retained_fixture_main
#include "/workspace/fw-ux/tests/host/smc_ui_test.c"
static void theme(int light){proj.set.palette=light?5:0;palette_set(proj.set.palette);}
static void page(int view,int part,int pg_){setup(view,part);*page_of(view)=(uint8_t)pg_;build_pages();smc.view=(uint8_t)view;ui_frame();}
int main(void)
{
 for(int light=0;light<2;light++){
  char n[96];
  for(int part=PART_909;part<=PART_808;part++){
   page(V_MIX,part,1);theme(light);smc_page_set(1);CHECK(smc_lock_toggle());set_view(V_HOME);build_pages();ui_frame();smc_lock_button(1);smc_lock_button(0);CHECK(smc_peek->on);
   fader(0,10);ui_frame();snprintf(n,sizeof n,"i8-smc-peek-mix%s-fader1-%s",part?"808":"909",light?"light":"dark");shot(n);
   page(V_MIX,part,1);theme(light);smc_page_set(1);fader(0,90);ui_frame();snprintf(n,sizeof n,"i8-smc-popup-mix%s-fader1-%s",part?"808":"909",light?"light":"dark");shot(n);
  }
 }
 puts("PASS peek");return 0;
}
