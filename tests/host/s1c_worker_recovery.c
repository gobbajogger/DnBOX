/* SPDX-License-Identifier: GPL-3.0-only */
#define _XOPEN_SOURCE 700
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ucontext.h>
#include "app/s1c_part.h"
extern void candidate_s1c_render(s1c *,float *,float *,unsigned);
extern uint8_t candidate_s1c_worker_allowed;
extern volatile unsigned candidate_s1c_worker_stats[3];
enum { N=64 };
static unsigned suspend_at, waits, submissions, syncs, in_worker, parked, completed;
static ucontext_t worker, foreground;
static _Alignas(16) unsigned char stack[128*1024];
static void (*job_fn)(uint32_t);
static uint32_t job_frames;
static s1_dry_part part, start_part, expected;
static _Alignas(16) uint8_t arena[S1C_ARENA_BYTES], start_arena[S1C_ARENA_BYTES], expected_arena[S1C_ARENA_BYTES];
static float ref[2][N], got[2][N];
static const unsigned sentinel=0x7fc5abcd;
static void worker_main(void){
    in_worker=1;
    job_fn(job_frames);
    in_worker=0;
    completed++;
}
int plat_cpu2_run(void (*job)(uint32_t),uint32_t frames){
    assert(++submissions==1 && frames==N);
    job_fn=job; job_frames=frames;
    assert(!getcontext(&worker));
    worker.uc_stack.ss_sp=stack;
    worker.uc_stack.ss_size=sizeof stack;
    worker.uc_link=&foreground;
    makecontext(&worker,worker_main,0);
    assert(!swapcontext(&foreground,&worker));
    assert(parked && !completed);
    return 1;
}
void plat_cpu2_sync(void){
    if(!in_worker) return;
    /* Two worker fences per eight frames. Yield after the ready write. */
    if(++syncs == 2*suspend_at/8){
        assert(!parked);
        parked=1; in_worker=0;
        assert(!swapcontext(&worker,&foreground));
        in_worker=1;
    }
}
uint32_t plat_ticks24(void){return 0;}
int plat_cpu2_busy(void){return 0;}
int plat_cpu2_wait(void){
    assert(parked && !completed && ++waits==1);
    for(unsigned ch=0;ch<2;ch++) {
        assert(!memcmp(got[ch],ref[ch],suspend_at*sizeof(float)));
        for(unsigned i=suspend_at;i<N;i++)
            assert(!memcmp(&got[ch][i],&sentinel,sizeof sentinel));
    }
    return -1;
}
static void compare(void){
    assert(!memcmp(got,ref,sizeof got));
    assert(!memcmp(&expected,&part,sizeof part));
    assert(!memcmp(expected_arena,arena,sizeof arena));
}
int main(int argc,char **argv){
    assert(argc==3);
    suspend_at=strtoul(argv[1],NULL,10);
    assert(suspend_at==8 || suspend_at==N);
    uint8_t pack[262144];
    FILE *fp=fopen(argv[2],"rb");assert(fp);
    size_t bytes=fread(pack,1,sizeof pack,fp);fclose(fp);
    assert(s1_part_set_pack(pack,bytes)>308);
    s1_part_init(&part);s1_part_bind(&part,arena);assert(s1_part_program(&part,308));
    s1c_set(&part.e,20,0.f);
    s1c_worker_allowed=0;
    s1c_render(&part.e,ref[0],ref[1],1);
    const unsigned params[]={12,34,35,36,37,40,41,42,43,44,59,116,117,118,119,121};
    const float vals[]={.3f,4000.f,.8f,3.f,1.f,1.f,1.f,.6f,.025f,1.f,1.f,.85f,2.f,.75f,900.f,1.f};
    for(unsigned i=0;i<sizeof params/sizeof *params;i++)s1c_set(&part.e,params[i],vals[i]);
    for(unsigned i=0;i<6;i++)s1_part_note(&part,45+i*4,88+i);
    for(unsigned i=0;i<128;i++)s1c_render(&part.e,ref[0],ref[1],N);
    memcpy(&start_part,&part,sizeof part);memcpy(start_arena,arena,sizeof arena);
    s1c_render(&part.e,ref[0],ref[1],N);
    memcpy(&expected,&part,sizeof part);memcpy(expected_arena,arena,sizeof arena);
    memcpy(&part,&start_part,sizeof part);memcpy(arena,start_arena,sizeof arena);
    for(unsigned ch=0;ch<2;ch++)for(unsigned i=0;i<N;i++)
        memcpy(&got[ch][i],&sentinel,sizeof sentinel);
    candidate_s1c_worker_allowed=1;
    candidate_s1c_render(&part.e,got[0],got[1],N);
    assert(waits==1 && parked && !completed);
    assert(candidate_s1c_worker_stats[0]==1 && candidate_s1c_worker_stats[1]==1 && candidate_s1c_worker_stats[2]==N);
    compare();
    /* Advance the live part while the late callback is still parked. */
    memcpy(&start_part,&part,sizeof part);memcpy(start_arena,arena,sizeof arena);
    s1c_render(&part.e,ref[0],ref[1],N);
    memcpy(&expected,&part,sizeof part);memcpy(expected_arena,arena,sizeof arena);
    memcpy(&part,&start_part,sizeof part);memcpy(arena,start_arena,sizeof arena);
    candidate_s1c_render(&part.e,got[0],got[1],N);
    assert(submissions==1);
    compare();
    assert(!swapcontext(&foreground,&worker));
    assert(completed==1 && syncs==2*N/8);
    compare();
    printf("%u/%u stereo frames independently verified consumed before failure; 1 recovery, quarantined next block and resumed late producer; all PCM, part and arena bytes equal serial parent.\n",suspend_at,N);
}
