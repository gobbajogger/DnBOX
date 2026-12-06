#!/usr/bin/env python3
"""Exercise the actual firmware estimator, extracted from engine.c, on a staged timing counterexample."""
import pathlib,re,subprocess,sys,tempfile
src=pathlib.Path(sys.argv[1]).read_text()
obj=re.search(r'(static ENG_PLAN_MINSIZE uint32_t plan_cost\([^\n]*\)\n\{.*?\n\})',src,re.S).group(1)
candidate='uint32_t nn' in obj.splitlines()[0]
call='plan_cost(m,c,nn)' if candidate else 'plan_cost(m,c)'
body=r'''
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
enum {JB_909, JB_808, JB_A, JB_B, JB_BRK, JB_N};
#define ENG_PLAN_MINSIZE
#define ENG_C1_LAT (24u*10u)
static uint32_t eng_job_mix_cost[JB_N];
'''
body+=obj
body+='\nstatic uint32_t cost(unsigned m,const uint32_t *c,unsigned nn) { (void)nn; return '+call+'; }\n'
body+=r'''
static unsigned pick(const uint32_t *c,unsigned current){
 const unsigned routes[] = {11,10,7,6};
 unsigned best=0;
 uint32_t b=UINT32_MAX;
 for (unsigned i=0;i<4;i++){
   unsigned m=routes[i]; uint32_t x=cost(m,c,256);
   if(x<b){b=x; best=m;}
 }
 return b*16 < cost(current,c,256)*15 ? best : current;
}
int main(void){
 const uint32_t c[]={3000,3000,4000,9000,1500};
 const uint32_t reverse[]={3000,3000,9000,4000,1500};
 const uint32_t half[]={1500,1500,2000,4500,750};
 assert(pick(c,10)==10);
 eng_job_mix_cost[JB_808]=1501; eng_job_mix_cost[JB_A]=101; eng_job_mix_cost[JB_B]=101;
 printf("staged forward costs route 7=%u route 10=%u choice=%u\n",cost(7,c,256),cost(10,c,256),pick(c,10));
 assert(pick(c,10)==7);
 assert(cost(7,c,256)==11840 && cost(10,c,256)==13500);
 assert(cost(7,half,128)==6040 && cost(10,half,128)==6750);
 /* A different renderer placement must be scored, not blindly reuse the forward plan. */
 assert(cost(7,reverse,256)==16840 && cost(11,reverse,256)==10500);
 eng_job_mix_cost[JB_808]=5001; /* stale mix peak greater than active total */
 assert(cost(10,c,256)==15000); /* clamped, no unsigned underflow */
 return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 (p/'test.c').write_text(body)
 subprocess.run(['cc','-DDNBOX_DIAG_MEASURED_JOB_MIX=1','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined',str(p/'test.c'),'-o',str(p/'plan')],check=True)
 subprocess.run([str(p/'plan')],check=True)
