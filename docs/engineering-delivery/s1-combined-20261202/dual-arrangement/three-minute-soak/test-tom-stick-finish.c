#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include D9_INPUT
static uint32_t rng=0x9fe1287bu;
static uint32_t next(void) { rng ^= rng<<13; rng ^= rng>>17; rng ^= rng<<5; return rng; }
static float unit(void) { return (next()>>8) * (1.0f/16777216.0f); }
int main(void) {
    const int ns[]={1,12,15,16,17,244,188,68,256,256,8,7,31,255,36,23};
    unsigned samples=0, spans=0;
    for (unsigned j=0;j<96;j++) {
        d9_tom_t t={0}; d9_bt_t p={0};
        p.tune=54.f+(j%3)*36.f; p.sweep_depth=1.12f; p.sweep_time=160.f+(j%3)*20.f;
        p.decay=10.f+unit()*350.f; p.attack=unit()*.75f; p.level=.55f;
        d9_biquad_set(&t.noise_bp,D9_BP,1200.f,1.2f);
        d9_biquad_set(&t.dc_block,D9_HP,20.0f,.7071f);
        d9_shape_prep(&p.shape,.2f+unit()*4.f,j%9==0 ? 1 : 0);
        for(unsigned b=0;b<600;b++) {
            const int n=ns[(b+j)%16];
            if(b==0 || b%37==0 || (j%2&&b%37==5)) d9_tom_trigger(&t,&p,.2f+unit()*1.1f);
            float nz[DR_NZ_HIST+256], dry[256]={0}, right[256]={0}, v[256]={0}, d[256]={0}, y[256]={0};
            for(unsigned i=0;i<sizeof(nz)/sizeof(*nz);i++) nz[i]=unit()*2.f-1.f;
            const d9_bus_t bus={.dry=dry,.dry_r=j%3 ? right : 0,.rev=v,.dly=d,.y=y,
                .srev=.37f,.sdly=.64f,.pl=.5f,.pr=.99f,.dpl=.00001f,.dpr=-.0002f};
            d9_render_tom(&t,&p,nz+DR_NZ_HIST,&bus,n);
            if(fwrite(&t,sizeof t,1,stdout)!=1) return 1;
            const float *rows[]={dry,right,v,d,y};
            for(int i=0;i<5;i++) if(fwrite(rows[i],sizeof(float),n,stdout)!=(size_t)n)return 1;
            samples+=n; spans++;
        }
    }
    fprintf(stderr,"%u rendered samples across %u spans\n",samples,spans);
    return fflush(stdout)!=0;
}
