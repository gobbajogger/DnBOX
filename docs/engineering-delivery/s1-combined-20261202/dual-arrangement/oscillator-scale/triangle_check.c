#include <stdint.h>
#include <stdio.h>
#include <string.h>
float triangle_reference(uint32_t, float), triangle_candidate(uint32_t,float);
int main(int argc,char **argv){
 const float morph[8]={0.0f,-0.0f,0x1p-18f,0.015358448f,0.460039854f,0.97411835f,0.5f,1.0f};
 uint64_t n=0;
 uint32_t p=0;
 do {
  if(argc>1 || p<2048 || !(p&1023) ||
    (p&0x1fffffff)<300 || (p&0x1fffffff)>0x1fffffff-300) {
   for(unsigned j=0;j<(argc>1?1u:8u);++j){
    float f=morph[argc>1?(p^(p>>8)^(p>>16)^(p>>24))&7u:j];
    float a=triangle_reference(p,f), b=triangle_candidate(p,f);
    if(memcmp(&a,&b,4)){printf("mismatch at %08x morph=%a: %a != %a\n",p,f,a,b);return 1;}
    ++n;
   }
  }
 }while(++p);
 printf("%llu exact triangle/pulse-morph samples\n",(unsigned long long)n);
}
