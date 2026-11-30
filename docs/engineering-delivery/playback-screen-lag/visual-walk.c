#include <time.h>
#define clock_gettime(clock, dst) (*(dst) = (struct timespec){0,0}, 0)
#define SMC_UI_MAIN legacy_fixture
#define cv_commit_rect(region, x, y) cv_tape_commit_whole_main()
#include "smc_ui_test.c"
#undef cv_commit_rect
int main(int argc, char **argv)
{
  int force = argc > 1;
  load_force = 0;
  setup(V_HOME,PART_909);
  audio_due_ms = now_ms; ui_due = now_ms;
  seq_start(&seq);
  run_ms(32);
  const int views[]={V_HOME,V_PART,V_GEN,V_FX,V_MIX,V_SONG,V_SEQ};
  const int parts[]={PART_909,PART_808,PART_303A,PART_303B,PART_BRK};
  unsigned frames=0;
  for (unsigned pass=0; pass<2; ++pass) {
    for (unsigned v=0;v<sizeof(views)/sizeof(*views);++v)
      for (unsigned p=0;p<sizeof(parts)/sizeof(*parts);++p) {
        if (views[v] == V_GEN && parts[p] != PART_303A && parts[p] != PART_303B) continue;
        ui.part=parts[p];
        set_view(views[v]); build_pages();
        const int pages=pg.n;
        for(int page=0;page<pages;++page) {
          *page_of(ui.view)=page; build_pages();
          if(p<2) ui.sel[ui.part]=(page+p)%NDRUM;
          for(int frame=0;frame<6;++frame) {
            if(frame==3) { proj.set.palette=(page+v+p+pass)%6; palette_set(proj.set.palette); }
            if(frame==1 && pass && page%3==0) fader(0,page%128);
            if(frame==3 && pass) smc_ui_cancel();
            if(force) memset(blit_hash,0,sizeof blit_hash);
            run_ms(16);
            uint64_t hash=UINT64_C(14695981039346656037);
            for(unsigned i=0;i<sizeof(fb)/sizeof(*fb);++i)
              hash=(hash^fb[i])*UINT64_C(1099511628211);
            printf("%d %d %d %d %d %016llx\n",pass,v,p,page,frame,(unsigned long long)hash);
            ++frames;
          }
        }
      }
  }
  fprintf(stderr,"%u frames, %u tape rejects\n",frames,cv_tape_rejects);
  return 0;
}
