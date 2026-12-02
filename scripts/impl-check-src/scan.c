#define SMC_UI_MAIN smc_fixture_main
#include "/workspace/fw-ux/tests/host/smc_ui_test.c"
static void check(const char *tag)
{
    int pgi=cur_page(); int32_t w[4],x[4];
    for(int i=0;i<4;i++) w[i]=pref_desc(pg.r[pgi][i])?tw(&FONT_XS,caps_of(pref_name(pg.r[pgi][i]))):0;
    knob_label_xs(w,x);
    for(int i=0;i<4;i++) if(w[i] && x[i]!=i*60+30-w[i]/2)
        printf("MOVED %s view=%d part=%d page=%d col=%d [%s] %d->%d w=%d\n",tag,ui.view,ui.part,pgi,i,caps_of(pref_name(pg.r[pgi][i])),i*60+30-w[i]/2,x[i],w[i]);
}
int main(void)
{
    for(int view=0;view<NVIEWS;view++) for(int part=0;part<NPARTS;part++){
        if(view==V_GLO) continue;
        int voices=(view==V_PART && part<NKIT)?NDRUM:1;
        for(int v=0;v<voices;v++){
            setup(view,part); if(part<NKIT) ui.sel[part]=(uint8_t)v; build_pages();
            int n=pg.n;
            for(int p=0;p<n;p++){ *page_of(view)=(uint8_t)p; build_pages(); check("walk"); }
        }
    }
    for (unsigned kind=0;kind<4;kind++) for(int part=PART_303A;part<=PART_303B;part++) for(int view=0;view<NVIEWS;view++){
        if(view==V_GLO) continue;
        setup(view,part);
        if(engine_bass_select_preset(part-PART_303A,kind,0,&proj.sound)) continue;
        for(int b=0;b<12;b++){int32_t a[512];engine_render(a,256);}
        build_pages(); int n=pg.n;
        for(int p=0;p<n;p++){ *page_of(view)=(uint8_t)p; build_pages(); check(kind==0?"k0":kind==1?"k1":kind==2?"k2":"k3"); }
    }
    puts("SCAN DONE");
    return 0;
}
