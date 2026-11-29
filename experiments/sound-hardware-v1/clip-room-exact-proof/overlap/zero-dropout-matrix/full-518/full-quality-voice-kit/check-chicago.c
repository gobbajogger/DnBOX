#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
int original_chicago_packed_lookup(const void *,uint32_t,float *,float *);
int reference(const void *,uint32_t,float *,float *);
void original_chicago_boot_metadata(void);
static uint32_t bits(float x){uint32_t w; memcpy(&w,&x,4);return w;}
static void check(unsigned i){float a,e,b,f;assert(reference(0,i,&a,&e));assert(original_chicago_packed_lookup(0,i,&b,&f));assert(bits(a)==bits(b)&&bits(e)==bits(f));}
static uint32_t bench(int(*lookup)(const void *,uint32_t,float *,float *)){
    float a,e;uint32_t h=0;uint32_t x=991;
    for(unsigned n=0;n<4000000;n++){x=x*1664525u+1013904223u;assert(lookup(0,(x>>8)%16385u,&a,&e));h+=bits(a)^bits(e);}
    return h;
}
int main(){
    for(unsigned i=0;i<16385;i++)check(i);
    original_chicago_boot_metadata();
    for(unsigned i=16385;i-->0;)check(i);
    float a,e;assert(!original_chicago_packed_lookup(0,16385u,&a,&e));assert(!original_chicago_packed_lookup(0,UINT32_MAX,&a,&e));
    clock_t t0=clock();uint32_t x=bench(reference);clock_t t1=clock();uint32_t y=bench(original_chicago_packed_lookup);clock_t t2=clock();
    assert(x==y);
    printf("PASS: 32770 A/E pairs pre/post boot and 4,000,000 random pair hash %08x; host reference %.3fs, prepared %.3fs\n",x,(double)(t1-t0)/CLOCKS_PER_SEC,(double)(t2-t1)/CLOCKS_PER_SEC);
}
