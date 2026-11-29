#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "drum909.h"
#include "ima_adpcm.h"
void trial_drum909_init(drum909_t *);
void trial_drum909_trigger(drum909_t *,int,float);
void trial_drum909_set(drum909_t *,int,int,int);
void trial_drum909_render_st_masked(drum909_t *,float *,float *,float *,float *,int,uint16_t);
void trial_drum909_all_off(drum909_t *);
extern int32_t trial_d9_ima_doc_leaf(const uint8_t *,uint32_t,int32_t *,int32_t *);
static drum909_t a,b;
static const uint8_t *saved[4];
static float aout[4][256],bout[4][256];
static uint32_t uid=6053519;
static uint32_t rand_u(void) { uid^=uid<<13; uid^=uid>>17; return uid^=uid<<5; }
int main(void) {
    unsigned long long frames=0;
    unsigned long cases=0;
    for (unsigned t=0;t<120;t++) {
        drum909_init(&a);trial_drum909_init(&b);
        for(unsigned j=0;j<194;j++){
            if(j%7==0){
                int v=rand_u()%DR_NUM, p=rand_u()%drum909_nparams(v), k=rand_u()&127;
                drum909_set(&a,v,p,k);trial_drum909_set(&b,v,p,k);
            }
            if(j<158 && (j%3)!=2){
                int v=rand_u()%DR_NUM;float vel=(rand_u()&127)/127.f;
                drum909_trigger(&a,v,vel);trial_drum909_trigger(&b,v,vel);
            }
            if(j==166 && (t&1)){ drum909_all_off(&a);trial_drum909_all_off(&b); }
            int n=(rand_u()&255)+1;
            uint16_t mask=j%5==0?(rand_u()&0x7ffu):0x7ffu;
            memset(aout,0,sizeof aout);memset(bout,0,sizeof bout);
            drum909_render_st_masked(&a,aout[0],aout[1],aout[2],aout[3],n,mask);
            trial_drum909_render_st_masked(&b,bout[0],bout[1],bout[2],bout[3],n,mask);
            for (int i=0;i<4;i++) {
                assert((a.smp[i].adpcm==0)==(b.smp[i].adpcm==0));
                const uint8_t *ap=b.smp[i].adpcm;
                b.smp[i].adpcm=a.smp[i].adpcm;
                if (i==3) { assert(memcmp(&a,&b,sizeof a)==0); }
                /* Restore from the array below after projecting all four pointers. */
                saved[i]=ap;
            }
            for (int i=0;i<4;i++) b.smp[i].adpcm=saved[i];
            assert(memcmp(aout,bout,sizeof aout)==0);
            cases++; frames+=n;
        }
    }
    for (int variant = 0; variant < 4; ++variant)
    for (int track = DR_CH; track < DR_CH + 4; ++track) {
        drum909_init(&a); trial_drum909_init(&b);
        drum909_trigger(&a,track,0.8125f); trial_drum909_trigger(&b,track,0.8125f);
        d9_smp_t *sa=&a.smp[track-DR_CH], *sb=&b.smp[track-DR_CH];
        sa->drive=sb->drive=variant == 0 ? 0.2f : 0.85f;
        sa->shape.k=sb->shape.k=0.85f; sa->shape.g=sb->shape.g=1.42f;
        sa->shape.type=sb->shape.type=variant == 3 ? 6 : 0;
        if (variant == 3) { sa->shape.c1=sb->shape.c1=2.5f; sa->shape.c2=sb->shape.c2=1.0f; }
        if (variant == 2) {
            sa->out.v1=sb->out.v1=-0.0f;
        }
        a.send_rev[track]=b.send_rev[track]=0.125f;
        a.send_dly[track]=b.send_dly[track]=0.375f;
        sa->mute=sb->mute=(int)sa->len + 257;
        sa->inc=sb->inc=1; sa->incf=sb->incf=0; sa->frac=sb->frac=0;
        while (sa->mute > 0) {
            int n = sa->mute % 123 + 1;
            if (sa->pos < sa->len && (unsigned)n > sa->len-sa->pos)
                n = sa->len - sa->pos;
            for(int z=0; z<4; ++z) for(int j=0; j<256; ++j)
                aout[z][j]=bout[z][j]=(j&1)?-0.0f:0.0f;
            drum909_render_st_masked(&a,aout[0],aout[1],aout[2],aout[3],n,0x7ffu);
            trial_drum909_render_st_masked(&b,bout[0],bout[1],bout[2],bout[3],n,0x7ffu);
            for (int i=0; i<4; ++i) {saved[i]=b.smp[i].adpcm; b.smp[i].adpcm=a.smp[i].adpcm;}
            assert(memcmp(&a,&b,sizeof a)==0 && memcmp(aout,bout,sizeof aout)==0);
            for (int i=0; i<4; ++i) b.smp[i].adpcm=saved[i];
            cases++; frames+=n;
        }
    }
#ifdef __OPTIMIZE__
    unsigned long long leaf=0;
    for (int nibble=0;nibble<2;nibble++) for (int idx=0;idx<89;idx++)
    for (int code=0;code<16;code++) for (int pred=-32768;pred<=32767;pred++) {
        const uint8_t d = nibble ? (code<<4)|(pred&15) : code|((pred&15)<<4);
        int32_t p0=pred, p1=pred, i0=idx, i1=idx;
        const int32_t x=ima_decode(&d,nibble,&p0,&i0);
        const int32_t y=trial_d9_ima_doc_leaf(&d,nibble,&p1,&i1);
        assert(x==y && p0==p1 && i0==i1);
        leaf++;
    }
    printf("PASS %llu full signed predictor/step/code/nibble transitions\n", leaf);
#endif
    printf("PASS %lu blocks, %llu frames across 4 buses and %zu state bytes (immutable asset pointers projected)\n",cases,frames,sizeof a);
}
