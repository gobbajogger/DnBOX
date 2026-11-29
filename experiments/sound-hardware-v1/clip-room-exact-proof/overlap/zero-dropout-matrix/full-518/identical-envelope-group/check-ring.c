/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <setjmp.h>
#include <string.h>
#include "app/s1c_part.h"

__attribute__((weak)) unsigned candidate_s1c_follower_calls;
void candidate_s1c_render(s1c *,float *,float *,unsigned);
static s1_dry_part p, prestate, poststate;
static _Alignas(16) unsigned char arena[S1C_ARENA_BYTES],pre[S1C_ARENA_BYTES],post[S1C_ARENA_BYTES];
static float out[4][256];

void candidate_s1c_split_enable(void *,unsigned);
#include <pthread.h>
#include <stdatomic.h>
#include <sched.h>

#define GUARD 64
static _Alignas(16) unsigned char protected_work[6144 + GUARD*2];
#define worker (protected_work+GUARD)
#define WORK_SIZE (6144)
static pthread_t peer;
static void (*entry)(uint32_t);
static uint32_t entry_arg;
static atomic_int done, stall, cancel;
static atomic_uint started, faults[8];
static int have_peer;
static uint32_t ticks;
static unsigned accepted, polls, claims, attempts, denied, mode;
void candidate_s1c_split_arm(void *, unsigned, int (*)(void));
static int try_claim(void) {
    ++polls;
    ++attempts;
    if (attempts < 3 || denied) return 0;
    ++claims;
    return 1;
}
static void *runner(void *unused) {
    (void)unused; entry(entry_arg);
    atomic_store_explicit(&done,1,memory_order_release);
    return 0;
}
void plat_cpu2_sync(void) {
    atomic_thread_fence(memory_order_seq_cst);
    sched_yield();
}
uint32_t plat_ticks24(void) { ticks += atomic_load(&stall)?25001u:1u; return ticks; }
int plat_cpu2_busy(void) {int v=atomic_load(&done);sched_yield();return v==2 ? -1 : v==1 ? 0 : 1;}
int plat_cpu2_wait(void) {
    assert(have_peer);
    atomic_store(&cancel,1);
    assert(pthread_join(peer,0)==0);
    have_peer=0;
    if(mode==3 && atomic_load(&done)==1) {++faults[3];return -1;}
    return atomic_load(&done)==1 ? 0 : -1;
}
int plat_cpu2_run(void (*fn)(uint32_t), uint32_t arg) {
    assert(!have_peer);
    ++accepted;
    if(mode==4){++faults[4];return 0;}
    atomic_store(&done,0); atomic_store(&stall,0); atomic_store(&cancel,0);
    entry=fn;entry_arg=arg;have_peer=1;
    ++started;
    assert(pthread_create(&peer,0,runner,0)==0);
    return 1;
}
void s1ct_hook(unsigned edge,unsigned end) {
    if(mode==1 && edge==1 && end==16u) {
        ++faults[1];atomic_store(&done,2); pthread_exit(0);
    }
    if(mode==2 && edge==0 && end==24u) {
        atomic_store(&stall,1);
        while(!atomic_load(&cancel)) sched_yield();
        ++faults[2];atomic_store(&done,2); pthread_exit(0);
    }
    if(mode==5 && edge==2 && end==32u) {
        ++faults[5];atomic_store(&done,2);pthread_exit(0);
    }
    if(mode==6 && edge==0 && end==40u) {
        ++faults[6];atomic_store(&done,2);pthread_exit(0);
    }
    if(mode==7 && edge==0 && end==56u) {
        ++faults[7];atomic_store(&done,2);pthread_exit(0);
    }
}
static void check_canaries(void) {
    assert(!have_peer);
    for(unsigned i=0;i<GUARD;i++) {
        assert(protected_work[i]==0x5a);
        assert(protected_work[WORK_SIZE+GUARD+i]==0x5a);
    }
}
static void normalize_phases(void) {
    for(unsigned j=0;j<6;j++) {
        const s1c_voice *v=&p.e.v[j];
        if(v->kc>0) {
            assert(v->kd1==v->kf1/p.e.sr && v->kd2==v->kf2/p.e.sr);
            for(unsigned k=0;k<4;k++) {
                float dt=k==0?v->kd1:k==1?v->kd2:k==2?v->kfs/p.e.sr:v->kff/p.e.sr;
                assert(v->kstep[k]==((uint32_t)(int32_t)(dt*2147483520.0f)<<1));
            }
        }
        poststate.e.v[j].kd1=v->kd1; poststate.e.v[j].kd2=v->kd2;
        memcpy(poststate.e.v[j].kstep,v->kstep,sizeof v->kstep);
    }
}
int main(int argc,char **argv) {
    setvbuf(stdout,NULL,_IONBF,0);assert(argc==2);memset(protected_work,0x5a,sizeof protected_work);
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
    for(unsigned k=0;k<=8;k++) {
        memset(arena,0,sizeof arena);
        s1_part_init(&p); s1_part_bind(&p,arena);
        assert(s1_part_program(&p,k==7?517:k>0?S1_PART_INIT:storm));
        if(k && k!=7) {
            s1c_set(&p.e,48,(float)(k%3+1)); /* LCUT */
            s1c_set(&p.e,56,(float)((k+1)%4)); /* LFENV */
            s1c_set(&p.e,14,.7f); s1c_set(&p.e,15,9.5f);
            s1c_set(&p.e,46,.9f); s1c_set(&p.e,47,3.25f);
            s1c_set(&p.e,13,(float)(k%4)); s1c_set(&p.e,45,(float)((k+1)%4));
        }
        if(k==8) {
            s1c_set(&p.e,57,1.0f); /* pitch LFO */
            s1c_set(&p.e,12,.067f); /* device NOISEV */
        }
        for(unsigned warm=0;warm<512;warm++) s1c_render(&p.e,out[0],out[1],256);
        /* Nonflat, nonstationary *phase*: stable controls deliberately do not imply a flat LFO. */
        for(unsigned j=0;j<6;j++) s1_part_note(&p,44+2*j,82+3*j);

        unsigned ac0=accepted;
        for(unsigned b=0;b<144;b++) {
            unsigned n=sizes[b%9];
            mode=(b/9)%8;
            memcpy(&prestate,&p,sizeof p);memcpy(pre,arena,sizeof arena);
            s1c_render(&p.e,out[0],out[1],n);
            memcpy(&poststate,&p,sizeof p);memcpy(post,arena,sizeof arena);
            memcpy(&p,&prestate,sizeof p);memcpy(arena,pre,sizeof arena);
            attempts=0;
            denied=(b%7==0);
            candidate_s1c_split_arm(worker,WORK_SIZE,try_claim);
            candidate_s1c_render(&p.e,out[2],out[3],n);
            candidate_s1c_split_enable(0,0);check_canaries();normalize_phases();
            if(memcmp(&p,&poststate,sizeof p)||memcmp(arena,post,sizeof arena)||
               memcmp(out[0],out[2],n*sizeof(float))||memcmp(out[1],out[3],n*sizeof(float))) {
                fprintf(stderr,"Mismatch: case %u, span %u, mode %u, len %u\n",k,b,mode,n);return 1;
            }
            frames+=n;
        }
        printf("case=%u accepted=%u\n",k,accepted-ac0);
        assert(accepted>ac0);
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
    candidate_s1c_split_arm(worker,WORK_SIZE,try_claim);
    candidate_s1c_render(&p.e,out[2],out[3],256);
    candidate_s1c_split_enable(0,0);check_canaries();normalize_phases();
    assert(accepted==old && !attempts);
    assert(!memcmp(&p,&poststate,sizeof p) && !memcmp(arena,post,sizeof arena) &&
        !memcmp(out[0],out[2],sizeof out[0]) && !memcmp(out[1],out[3],sizeof out[1]));
    frames+=256;
    printf("grouped voice calls: %u\n",candidate_s1c_follower_calls);
    assert(candidate_s1c_follower_calls>0);
    printf("PASS %llu exact stereo frames and complete engine/arena state, including moving-LFO rejection\n",frames);
    for(unsigned j=1;j<=7;j++) {printf("fault mode %u: %u injections\n",j,atomic_load(&faults[j]));assert(atomic_load(&faults[j])>0);}
    free(data);
}
