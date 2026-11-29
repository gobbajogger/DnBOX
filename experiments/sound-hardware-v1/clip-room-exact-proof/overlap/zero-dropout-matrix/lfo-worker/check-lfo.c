/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <setjmp.h>
#include <string.h>
#include "app/s1c_part.h"

void candidate_s1c_render(s1c *,float *,float *,unsigned);
static s1_dry_part p, prestate, poststate;
static _Alignas(16) unsigned char arena[S1C_ARENA_BYTES],pre[S1C_ARENA_BYTES],post[S1C_ARENA_BYTES];
static float out[4][256];

void candidate_s1c_split_enable(void *,unsigned);
static _Alignas(16) unsigned char worker[6144];
static jmp_buf abort_now;
static int running, bad, syncs;
static uint32_t ticks;
static unsigned accepted, short_fault, full_fault, timed, refused, polls, claims, attempts, denied, mode;
static unsigned stall, late;
static int early_after;
void candidate_s1c_split_arm(void *, unsigned, int (*)(void));
static int try_claim(void) {
    ++polls;
    ++attempts;
    if (attempts < 3 || denied) return 0;
    ++claims;
    return 1;
}
void plat_cpu2_sync(void) {
    if (running && ++syncs == early_after && (mode==1 || mode==2)) longjmp(abort_now, 1);
}
uint32_t plat_ticks24(void) {ticks += stall ? 25000 : 1; return (uint32_t)ticks;}
int plat_cpu2_busy(void) {return stall ? 1 : bad ? -1 : 0;}
int plat_cpu2_wait(void) {
    if (stall) { stall=0; ++timed; return -1; }
    if (late) { late=0; ++full_fault; return -1; }
    return bad ? -1:0;
}
int plat_cpu2_run(void (*fn)(uint32_t),uint32_t arg) {
    bad=stall=late=0;
    ++accepted;
    if (mode==4) { ++refused; return 0; }
    syncs=0;
    early_after=3; /* after first ready=8, before ready=16 */
    if (!setjmp(abort_now)) {running=1;fn(arg);}
    else if (mode==1) {++short_fault; bad=1;}
    else stall=1;
    running=0;
    if (mode==3) late=1;
    return 1;
}

int main(int argc,char **argv) {
    assert(argc==2);
    FILE *f=fopen(argv[1],"rb"); assert(f);
    assert(!fseek(f,0,SEEK_END));
    long sz=ftell(f); assert(sz>0 && !fseek(f,0,SEEK_SET));
    unsigned char *data=malloc((size_t)sz); assert(data);
    assert(fread(data,1,(size_t)sz,f)==(size_t)sz && !fclose(f));
    unsigned count=s1_part_set_pack(data,(uint32_t)sz);
    assert(count==694);
    unsigned storm=0;
    for (;storm<count;storm++) if (!strcmp(s1_part_program_name(storm),"After the storm")) break;
    assert(storm<count);
    unsigned long long frames=0;
    const unsigned sizes[]={16,31,64,112,127,209,224,243,256};
    for(unsigned k=0;k<=6;k++) {
        memset(arena,0,sizeof arena);
        s1_part_init(&p); s1_part_bind(&p,arena);
        assert(s1_part_program(&p,k>0?S1_PART_INIT:storm));
        if(k) {
            s1c_set(&p.e,48,(float)(k%3+1)); /* LCUT */
            s1c_set(&p.e,56,(float)((k+1)%4)); /* LFENV */
            s1c_set(&p.e,14,.7f); s1c_set(&p.e,15,9.5f);
            s1c_set(&p.e,46,.9f); s1c_set(&p.e,47,3.25f);
            s1c_set(&p.e,13,(float)(k%4)); s1c_set(&p.e,45,(float)((k+1)%4));
        }
        for(unsigned warm=0;warm<512;warm++) s1c_render(&p.e,out[0],out[1],256);
        /* Nonflat, nonstationary *phase*: stable controls deliberately do not imply a flat LFO. */
        for(unsigned j=0;j<6;j++) s1_part_note(&p,44+2*j,82+3*j);
        unsigned st[5]={accepted,short_fault,timed,full_fault,refused};
        for(unsigned b=0;b<100;b++) {
            unsigned n=sizes[b%9];
            mode=(b/9)%5;
            memcpy(&prestate,&p,sizeof p);memcpy(pre,arena,sizeof arena);
            s1c_render(&p.e,out[0],out[1],n);
            memcpy(&poststate,&p,sizeof p);memcpy(post,arena,sizeof arena);
            memcpy(&p,&prestate,sizeof p);memcpy(arena,pre,sizeof arena);
            attempts=0;
            denied=(b%7==0);
            candidate_s1c_split_arm(worker,sizeof worker,try_claim);
            candidate_s1c_render(&p.e,out[2],out[3],n);
            candidate_s1c_split_enable(0,0);
            if(memcmp(&p,&poststate,sizeof p)||memcmp(arena,post,sizeof arena)||
               memcmp(out[0],out[2],n*sizeof(float))||memcmp(out[1],out[3],n*sizeof(float))) {
                fprintf(stderr,"Mismatch: case %u, span %u, mode %u, len %u\n",k,b,mode,n);return 1;
            }
            frames+=n;
        }
        printf("case %u: program %u; submitted %u, aborted after start %u, timed out %u, final handshake failed %u, refused %u\n",
            k,k?S1_PART_INIT:storm,accepted-st[0],short_fault-st[1],timed-st[2],full_fault-st[3],refused-st[4]);
        assert(accepted>st[0] && short_fault>st[1] && timed>st[2] && full_fault>st[3] && refused>st[4]);
    }
    /* A live modulation amount edit must leave the worker disarmed even
     * though phase is supported and all six voices still meet stage guards. */
    unsigned old=accepted;
    denied=0; attempts=0; mode=0;
    s1c_set(&p.e,14,.1171875f);
    memcpy(&prestate,&p,sizeof p);memcpy(pre,arena,sizeof arena);
    s1c_render(&p.e,out[0],out[1],256);
    memcpy(&poststate,&p,sizeof p);memcpy(post,arena,sizeof arena);
    memcpy(&p,&prestate,sizeof p);memcpy(arena,pre,sizeof arena);
    candidate_s1c_split_arm(worker,sizeof worker,try_claim);
    candidate_s1c_render(&p.e,out[2],out[3],256);
    candidate_s1c_split_enable(0,0);
    assert(accepted==old && !attempts);
    assert(!memcmp(&p,&poststate,sizeof p) && !memcmp(arena,post,sizeof arena) &&
        !memcmp(out[0],out[2],sizeof out[0]) && !memcmp(out[1],out[3],sizeof out[1]));
    frames+=256;
    printf("PASS %llu exact stereo frames and complete engine/arena state, including moving-LFO rejection\n",frames);
    free(data);
}
