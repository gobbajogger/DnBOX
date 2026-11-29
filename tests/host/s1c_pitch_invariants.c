/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "app/s1c_part.h"
extern void candidate_s1c_render(s1c *,float *,float *,unsigned);
#if S1C_VOICE_WORKER
extern uint8_t candidate_s1c_worker_allowed;
extern volatile unsigned s1c_worker_stats[3],candidate_s1c_worker_stats[3];
static unsigned fail_job;
int plat_cpu2_run(void (*job)(uint32_t), uint32_t n){if (!fail_job) job(n); return 1;}
int plat_cpu2_busy(void){return 0;}
int plat_cpu2_wait(void){return fail_job?-1:0;}
void plat_cpu2_sync(void){}
uint32_t plat_ticks24(void){return 0;}
#endif
static s1_dry_part part, before, expected;
_Alignas(16) static uint8_t arena[S1C_ARENA_BYTES], before_arena[S1C_ARENA_BYTES], expected_arena[S1C_ARENA_BYTES];
static float ref[2][512], got[2][512];
static unsigned frames,spans,eligible,moving,mono,route,negativezero,nonzero;
static const unsigned LPITCH=57,LDET=55,SEMI1=3,DETM=31,MONO=20;
static const unsigned smooth[46]={0,1,2,5,6,7,10,11,12,14,16,17,18,19,21,22,23,24,25,26,27,28,29,30,31,32,34,35,36,37,38,39,40,41,42,43,44,46,116,117,118,119,121,143,144,149};
static unsigned bits(float x){unsigned u;memcpy(&u,&x,4);return u;}
static void check(unsigned n){
    float c2=part.e.port_c2,c1=1.f-c2;
    int moves=0;
    for(unsigned k=0;k<46;k++)
        moves|=bits(part.e.c[k])!=bits(c1*part.e.t[smooth[k]]+c2*part.e.c[k]);
    moving+=moves;mono+=part.e.t[MONO]>0.f;
    route+=part.e.t[LDET]!=0.f||part.e.t[LPITCH]!=0.f;
    negativezero+=bits(part.e.t[LDET])==0x80000000u;
    if(!moves && part.e.t[MONO]==0.f && part.e.t[LDET]==0.f && part.e.t[LPITCH]==0.f && n>8){
        for(unsigned v=0;v<S1C_VOICES;v++)if(part.e.v[v].stage && part.e.v[v].root>=0)eligible++;
    }
    memcpy(&before,&part,sizeof part); memcpy(before_arena,arena,sizeof arena);
    s1c_render(&part.e,ref[0],ref[1],n);
    memcpy(&expected,&part,sizeof part);memcpy(expected_arena,arena,sizeof arena);
    memcpy(&part,&before,sizeof part);memcpy(arena,before_arena,sizeof arena);
    candidate_s1c_render(&part.e,got[0],got[1],n);
    if(memcmp(ref[0],got[0],4*n)||memcmp(ref[1],got[1],4*n)||memcmp(&expected,&part,sizeof part)||memcmp(arena,expected_arena,sizeof arena)){
        fprintf(stderr,"span %u, %u frames mismatch\n",spans,n);exit(1);
    }
    for(unsigned i=0;i<n;i++)if(got[0][i]!=0.f || got[1][i]!=0.f)nonzero++;
    frames+=n;spans++;
}
int main(int argc,char **argv){
    assert(argc == 2);
    unsigned char pack[262144]; FILE *fp=fopen(argv[1],"rb");assert(fp);
    const size_t bytes=fread(pack,1,sizeof pack,fp);fclose(fp);
    unsigned presets=s1_part_set_pack(pack,bytes);assert(presets > 1);
#if S1C_VOICE_WORKER
    s1c_worker_allowed=candidate_s1c_worker_allowed=1;
#endif
    const unsigned sizes[]={0,1,3,7,8,9,15,16,17,31,32,63,64,96,127,128,129,160,255,256,511,512};
    const unsigned keys[]={41,51,55,90,95,112};
    s1_part_init(&part);s1_part_bind(&part,arena);
    for(unsigned p=0;p<=presets;p++){
#if S1C_VOICE_WORKER
        fail_job = (p>=presets-1);
#endif
        assert(s1_part_program(&part,p==presets?S1_PART_INIT:p));
        for(unsigned k=0;k<6;k++)s1_part_note(&part,keys[k],75+7*k);
        for(unsigned b=0;b<28;b++){
            if(b==2){s1c_set(&part.e,LPITCH,0.f);s1c_set(&part.e,LDET,-0.f);s1c_set(&part.e,MONO,0.f);}
            if(b==3){part.e.port_c2=0.f;}
            if(b==5){s1c_set(&part.e,SEMI1,-7.f);s1_part_note(&part,127,100);}
            if(b==7){s1c_set(&part.e,LDET,2.f);s1c_set(&part.e,LPITCH,1.f);}
            if(b==9){s1c_set(&part.e,LDET,0.f);s1c_set(&part.e,LPITCH,0.f);}
            if(b==11){part.e.port_c2=.5f;s1c_set(&part.e,DETM,1.25f);}
            if(b==14){s1c_set(&part.e,MONO,1.f);s1_part_note(&part,88,103);}
            if(b==16){s1c_set(&part.e,MONO,0.f);s1_part_note(&part,91,78);}
            if(b==18){part.e.port_c2=0.f;s1c_set(&part.e,LPITCH,-0.f);s1c_set(&part.e,LDET,-0.f);}
            if(b==19){for(unsigned k=0;k<6;k++)s1_part_note(&part,keys[k],85+k);}
            if(b==21){for(unsigned k=0;k<6;k++)part.e.v[k].kc=(int)k+1;}
            if(b==22){for(unsigned k=0;k<6;k++)s1_part_note(&part,keys[k],0);}
            if(b==24){s1_part_note(&part,93,95);s1c_set(&part.e,DETM,-0.f);}
            check(sizes[(p+b)% (sizeof sizes/sizeof *sizes)]);
        }
    }
#if S1C_VOICE_WORKER
    for(unsigned i=0;i<3;++i)assert(s1c_worker_stats[i]==candidate_s1c_worker_stats[i]);
    assert(s1c_worker_stats[0]>0 && s1c_worker_stats[1]==1);
    printf("Worker jobs %u; recovery %u; worker frames %u. ",s1c_worker_stats[0],s1c_worker_stats[1],s1c_worker_stats[2]);
#endif
    assert(eligible && moving && mono && route && negativezero && nonzero);
    printf("%u packed programs + INIT, %u spans, %u frames (%u nonzero), %u eligible live-voice spans, %u moving-control, %u mono, %u routed, %u negative-zero selector spans. All stereo words, part and arena match.\n",presets,spans,frames,nonzero,eligible,moving,mono,route,negativezero);
}
