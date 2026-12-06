/* Compare exact rendered PCM across the same production-engine inputs. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "dsp/s1c/s1c_config.h"
#include "dsp/s1c/s1c.c"
#include "dsp/s1c/s1c_front.h"
#include "app/s1c_part.h"
#include <assert.h>

extern unsigned dnbox_s1_silent_frames;
int plat_cpu2_run(void (*fn)(uint32_t), uint32_t arg) {(void)fn;(void)arg;return 0;}
int plat_cpu2_wait(void) {return 0;}
int plat_cpu2_busy(void) {return 0;}
void plat_cpu2_sync(void) {}
uint32_t plat_ticks24(void) {return 0;}
static s1_dry_part owner;
static _Alignas(8) uint8_t arena[S1C_ARENA_BYTES];
static uint16_t spare[S1C_DLY_WORDS];

#include <time.h>
#if defined(__x86_64__)
#include <xmmintrin.h>
#endif
static uint64_t now(void) {
 struct timespec t;
 assert(clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t)==0);
 return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;
}
static int cmp(const void *a,const void *b) {
 uint64_t x=*(const uint64_t *)a,y=*(const uint64_t *)b;
 return (x>y)-(x<y);
}
int main(int argc,char **argv) {
 assert(argc==2);
#if defined(__x86_64__)
 /* Additional timing-only sensitivity run; not an audio parity result. */
 if (getenv("DNBOX_SCAN_FTZ")) _mm_setcsr(_mm_getcsr() | 0x8040u);
#endif
 FILE *p=fopen(argv[1],"rb"); assert(p);
 static uint8_t pack[100000]; assert(s1_part_set_pack(pack,fread(pack,1,sizeof pack,p))==906); fclose(p);
 puts("program,repeat,voices,onset_p90_ns,steady_p95_ns,release_p90_ns,total_ns");
 for(unsigned rep=0;rep<3;rep++) for(unsigned ii=0;ii<906;ii++){
  unsigned k=(ii*313+rep*127)%906;
  memset(&owner,0,sizeof owner); memset(arena,0,sizeof arena); memset(spare,0,sizeof spare);
  s1_part_init(&owner); s1_part_bind_delay_spare(&owner,spare); s1_part_bind(&owner,arena);
  assert(s1_part_program(&owner,k)); s1c *s=&owner.e;
  float l[256],r[256]; uint64_t t[64],sum=0; unsigned voices=0;
  for(unsigned warm=0;warm<4;warm++) s1_part_render(&owner,l,r,256);
  int notes[]={48,52,55,59,62,65};
  for(unsigned j=0;j<6;j++) s1c_start(s,notes[j],88);
  for(unsigned b=0;b<64;b++){
   if(b==48) for(unsigned j=0;j<6;j++) s1c_stop(s,notes[j]);
   uint64_t start=now();
   s1_part_render(&owner,l,r,256);
   s1_part_render(&owner,l,r,256);
   t[b]=now()-start;sum+=t[b];
   if(!b) for(unsigned j=0;j<6;j++) voices+=s->v[j].stage!=0;
  }
  qsort(t,16,sizeof t[0],cmp); qsort(t+16,32,sizeof t[0],cmp); qsort(t+48,16,sizeof t[0],cmp);
  printf("%u,%u,%u,%llu,%llu,%llu,%llu\n",k+1,rep,voices,(unsigned long long)t[14],(unsigned long long)t[46],(unsigned long long)t[62],(unsigned long long)sum);
 }
}
