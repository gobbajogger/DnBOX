#!/usr/bin/env python3
"""Exercise the actual core0 fallback with a synthetic partially advanced job."""
import pathlib,re,subprocess,sys,tempfile
text=pathlib.Path(sys.argv[1]).read_text()
body=re.search(r'\bstatic void c1_take_over\(uint32_t s\)\n\{.*?\n\}',text,re.S).group()
c=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
enum { JB_909, JB_808, JB_A, JB_B, JB_BRK, JB_N };
static uint8_t eng_c1_waited, eng_c1_next, eng_c1_mask, eng_brk_mark, brk_midi_count;
static unsigned eng_stage, phase_advances, waits;
static int plat_cpu2_wait(void) { ++waits; return -1; }
static void eng_sync(void) {}
static int run_job(int j,int core) {
   assert(j==JB_B && core==0);
   phase_advances+=256;
   eng_stage=4;
   return 1;
}
''' + body + r'''
static void setup(unsigned cursor,unsigned stage,unsigned applied) {
    eng_c1_waited=0;
    eng_c1_next=cursor;
    eng_c1_mask=1u<<JB_B;
    eng_stage=stage;
    waits=0;
    phase_advances=applied;
}
int main(void) {
    setup(JB_B,3,0);
    c1_take_over(JB_N+1);
    assert(phase_advances==256 && waits==1);
    setup(JB_B,3,64); /* peer advanced 64 samples but never published its stage */
    c1_take_over(JB_N+1);
    assert(phase_advances==320 && waits==1);
    setup(JB_B,4,256); /* stage committed but stopped before advancing job cursor */
    c1_take_over(JB_N+1);
    assert(phase_advances==512 && waits==1);
    setup(JB_B+1,4,256);
    c1_take_over(JB_N+1);
    assert(phase_advances==256 && waits==1);
    puts("actual takeover cursor: 256 fresh, 320 after partial, 512 committed-before-cursor, 256 after cursor");
}
'''
with tempfile.TemporaryDirectory() as x:
 d=pathlib.Path(x);src=d/'worker.c';prog=d/'worker'
 src.write_text(c)
 subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined',str(src),'-o',str(prog)],check=True)
 subprocess.run([str(prog)],check=True)
