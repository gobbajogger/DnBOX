#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Run the actual ALNK IRQ body against a scripted DMA half bit and TIMER4."""
from pathlib import Path
import os
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
main = (root / "firmware/src/app/main_fm1.c").read_text()
irq = main[main.index("void fm1_alnk0_irq(void)"):main.index("extern void isr_alnk0(void);")]
config = "\n".join(line for line in main.splitlines() if line.startswith((
    "#define HALF_FRAMES ", "#define HALF_WORDS ", "#define ALNK_HALF_TICKS ")))
for path, name in (("firmware/hal/fm1_audio.h", "FM1_AUDIO_HALF"),
                   ("firmware/hal/fm1_time.h", "FM1_TICKS_PER_US"),
                   ("firmware/src/seq/sequencer.h", "FS")):
    config += "\n" + next(line for line in (root / path).read_text().splitlines()
                          if line.startswith("#define " + name + " "))

model = r"""
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#define X0X_DEBUG 1
CONFIG
static struct { unsigned late; } x0x_dbg;
static struct { unsigned late_in; } x0x_worst;
static unsigned audio_xruns, pending, initial_half, phase, changes;
static uint32_t counter, render_ticks, ack_ticks;
static int32_t abuf[2*HALF_WORDS];
static void require(int ok, const char *msg){
    if (!ok) { fprintf(stderr,"%s\n",msg);exit(1); }
}
static unsigned fm1_audio_pending(void){require(phase++==0,"pending");return pending;}
static void fm1_audio_ack_aux(unsigned bits){require(phase++==1&&bits==pending,"aux ack");}
static uint32_t fm1_ticks(void){return counter;}
static unsigned fm1_audio_free_half(void){
    if(phase==2){phase=3;return initial_half;}
    require(phase++==5,"final half read");return initial_half^(changes&1u);
}
static void render_block(int32_t *dest){
    require(phase++==3&&dest==abuf+initial_half*HALF_WORDS,"rendered wrong half");
    counter+=render_ticks;
}
static void fm1_audio_ack_half(void){require(phase++==4,"half ack");counter+=ack_ticks;}
IRQ
static void shot(const char *name,unsigned initial,unsigned swaps,uint32_t start,
                 uint32_t render,uint32_t ack,unsigned expected){
    unsigned before=audio_xruns;
    phase=0;pending=FM1_AUDIO_HALF;initial_half=initial;changes=swaps;
    counter=start;render_ticks=render;ack_ticks=ack;
    fm1_alnk0_irq();
    require(phase==6,"missing service");
    require(audio_xruns==before+expected&&x0x_dbg.late==audio_xruns&&
            x0x_worst.late_in==audio_xruns,name);
}
int main(void){
    const uint32_t deadline=278639; /* floor(512 * 24 MHz / 44100 Hz) */
    shot("two DMA transitions escaped parity",0,2,0,2*deadline,0,1);
    shot("no transition / short render",1,0,9,40,0,0);
    shot("late entry near boundary lost odd-parity miss",0,1,80,7,0,1);
    shot("three transitions must count once",1,3,0,3*deadline,0,1);
    shot("below precise elapsed threshold",0,0,0,deadline-1,0,0);
    shot("at elapsed threshold with matching parity",0,2,0,deadline-15,15,1);
    shot("long service crossing TIMER4 wrap",1,2,UINT32_MAX-17,2*deadline,0,1);
    shot("short service crossing TIMER4 wrap",0,0,UINT32_MAX-17,40,0,0);
    unsigned previous=audio_xruns;phase=0;pending=0x10u;
    fm1_alnk0_irq();require(phase==2&&audio_xruns==previous,"aux-only IRQ");
    puts("PASS actual IRQ: 0/1/2/3 DMA transitions, delayed entry, one count per service, threshold, ack time, TIMER4 wrap, aux-only IRQ");
}
"""
with tempfile.TemporaryDirectory() as temp:
    source = Path(temp) / "irq.c"
    exe = Path(temp) / "irq"
    source.write_text(model.replace("CONFIG", config).replace("\nIRQ\n", "\n" + irq + "\n"))
    subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-O2", "-Wall",
                    "-Wextra", "-Wno-unused-function", str(source), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
