#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Run actual performance-pad HAL/UI/LED handlers with bounded host dependencies.

The full renderer/engine companion is ui_performance_controls_test.c. This
small source fixture isolates ISR press/release ownership and configuration
variants without requiring the SDK or audio inputs.
"""
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def function(source, signature):
    match = re.search(re.escape(signature) + r"\s*\{", source)
    if not match:
        raise AssertionError(f"missing exact source function: {signature}")
    depth, i = 1, match.end()
    while depth:
        if i >= len(source):
            raise AssertionError(f"unterminated source function: {signature}")
        depth += (source[i] == "{") - (source[i] == "}")
        i += 1
    return source[match.start():i]


def compile_and_run():
    ui = (ROOT / 'firmware/src/app/ui.c').read_text()
    hal = (ROOT / 'firmware/hal/smk_input.h').read_text()
    poll = function(hal, 'static int smk__division_poll(unsigned owner)')
    signatures = (
        'static int __attribute__((noinline)) physical_page_owner(void)',
        'static int division_pad_owner(void)',
        'static pref_t division_pad_ref(int pad)',
        'static const uint8_t *division_pad_values(void)',
        'static int division_pad_value(pref_t r, int pad)',
        'static int division_pad_index(void)',
        'static int division_shape_index(void)',
        'static void division_pad_input(void)',
    )
    handlers = '\n'.join(function(ui, sig) for sig in signatures)
    enum = re.search(r'enum \{ DIVISION_SHAPE_PADS = \d+ \};', ui).group(0)
    pad_start = hal.index('static void smk__padq(uint32_t pad, uint32_t vel)')
    start = hal.index('#if BOARD_SMK37 && X0X_ORIGINAL_SYNTH', pad_start)
    end = hal.index('\n#endif', start) + len('\n#endif')
    pad_branch = hal[start:end]
    lights = function(ui, 'if (division_pad_owner())')
    cpp = r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define BOARD_SMK37 1
#define X0X_ORIGINAL_SYNTH 1
#define X0X_S1C 1
#define X0X_ARP_ENGINE X0X_ARP_HOOKS
#define ORIGINAL_SOUND_CHICAGO 0
#define ORIGINAL_SOUND_MIAMI 1
#define ORIGINAL_SOUND_SYNTHONE 2
#define ORIGINAL_SOUND_JUNO 3
#define ORIGINAL_MIAMI_WOBBLE_RATE 13
#define ORIGINAL_MIAMI_WOBBLE_SHAPE 11
#define V_SEQ 1
#define V_PART 2
#define O_NONE 0
#define O_LIST 1
#define O_ASK 2
#define B_HOME 1
#define B_SAVE 2
#define R_NONE 0
#define R_ENG 1
#define R_ARP 2
#define T_303 2
#define ARP_F_ON 0
#define ARP_F_MODE 1
#define ARP_F_SPEED 3
#define SMK_NPAD 16u
#define PR(k,a,b,c) ((pref_t){k,a,b,c})
#define NONE PR(0,0,0,0)
typedef struct { int kind,a,b,c; } pref_t;
typedef struct { int kind,arp_speed,arp_mode,wobble_rate,shape[3]; } ui_original_control_view;
static int project_busy,perftest,clip,smc_active,arp_page,edit_hold,edits,note_down,note_up;
static int banks[2]={1,1}, pots[2][22], arp[2][4];
static uint32_t serial=7;
static uint8_t smk_pad_note[16];
static struct { int rec,help,overlay,btn,view,part,freeplay[2],held_step,dirty; unsigned act_t; } ui;
static struct { struct { int keyled; } set; } proj;
static const int WHITE_KEY[16]={0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15};
static int perf_testing(void) { return perftest; }
static int is_303(void) { return ui.part==0 || ui.part==1; }
static int bidx(void) { return ui.part; }
static int engine_bass_bank(int v) { return banks[v]; }
static uint32_t engine_bass_choice_serial(void) { return serial; }
static void engine_bass_edit_hold(int on) { edit_hold+=on?1:-1; assert(edit_hold>=0); }
uint8_t smk_clip_mode_on(void) { return (uint8_t)clip; }
static int smc_ui_active(void) { return smc_active; }
static int arp_seq_page(void) { return arp_page; }
static int arp_engine(int voice) { return banks[voice]>=2; }
static int pref_get(pref_t r) { return r.kind==R_ARP ? arp[r.b][r.a] : pots[r.b][r.c]; }
static void pref_set(pref_t r,int value) {
    assert(edit_hold && value>=0 && value<=127);
    if(r.kind==R_ARP) arp[r.b][r.a]=value; else pots[r.b][r.c]=value;
    ++edits;ui.dirty=1;
}
static int original_display_value(pref_t r) { return pref_get(r); }
static const ui_original_control_view *original_text_view(pref_t r,int value) {
    static ui_original_control_view v;
    v.kind=banks[r.b];v.arp_speed=(value*9+63)/127;
    v.wobble_rate=(value*7+63)/127;v.shape[2]=(value*3+63)/127;
    v.arp_mode=value<32?1:value<96?2:3;
    return &v;
}
static void motion_touch(pref_t r) { (void)r; }
static unsigned plat_ms(void) { return 1234; }
static char *put_s(char *p,const char *s) { while((*p=*s++))++p;return p; }
static const char *pref_name(pref_t r) { (void)r;return "CONTROL"; }
static void pref_value(pref_t r,char *n,char *u) { sprintf(n,"%d",pref_get(r));u[0]=0; }
static char said[48];
static void say(const char *a,const char *b) { assert(!b);put_s(said,a); }
static volatile uint32_t smk_div_owner;
static volatile uint8_t smk_div_pending;
static uint16_t smk_div_held;
''' + poll + r'''
static void smk__padq(uint32_t pad,uint32_t vel) {
''' + pad_branch + r'''
    if(vel) { smk_pad_note[pad]=1;++note_down; }
    else if(smk_pad_note[pad]) { smk_pad_note[pad]=0;++note_up; }
}
static int plat_division_pad(unsigned owner) {
    assert(edit_hold);return smk__division_poll(owner);
}
''' + enum + '\n' + handlers + r'''
static void leds(uint32_t *lit,uint32_t *dim) {
    uint32_t k=0,d=0;unsigned i;
''' + lights + r'''
    *lit=k;*dim=d&~k;
}
static void hit(int pad) {
    division_pad_input();smk__padq((unsigned)pad,90);division_pad_input();smk__padq((unsigned)pad,0);
    assert(!edit_hold && !smk_div_held);
}
int main(void) {
    ui.view=V_PART;ui.part=0;ui.held_step=-1;proj.set.keyled=1;
    assert(division_pad_owner()); /* Sound page works without Free Play. */
    static const int rate[4][8]={
        {0,42,85,113,28,71,99,127},
        {0,18,36,54,73,91,109,127},
        {4,5,7,9,6,8,10,11},
        {0,3,6,8,2,5,7,9}};
    static const int shapes[4][4]={{64,0,127,-1},{0,42,85,127},{0,1,2,3},{0,1,2,3}};
    for(int voice=0;voice<2;voice++)for(int kind=0;kind<4;kind++) {
        ui.part=voice;banks[voice]=kind;++serial;
#if !X0X_ARP_HOOKS
        if(kind>=2) { assert(!division_pad_owner());continue; }
#endif
        assert(division_pad_owner());
        for(int pad=0;pad<16;pad++) {
            int old=edits;hit(pad);
            int assigned=pad<12 ? shapes[kind][pad<8?0:pad-8]>=0 : pad==12 && kind!=1;
            assert(edits==old+assigned);
            if(!assigned)continue;
            pref_t r=division_pad_ref(pad);
            if(pad<8) { assert(pref_get(r)==rate[kind][pad]);assert(division_pad_index()==pad); }
            else if(pad<12) { assert(pref_get(r)==shapes[kind][pad-8]);assert(division_shape_index()==pad-8); }
            assert(ui.dirty && ui.act_t==1234);
        }
        uint32_t lit,dim;leds(&lit,&dim);
        assert((lit|dim)==(kind==1?0x0fffu:kind==0?0x17ffu:0x1fffu));
        if(kind!=1) {
            assert(lit&(1u<<12));hit(12);leds(&lit,&dim);assert(!(lit&(1u<<12)));
            /* Native/dotted rates without a pad must not index WHITE_KEY[-1]. */
            if(kind==0)pots[voice][16]=14;else arp[voice][ARP_F_SPEED]=kind==2?0:1;
            assert(division_pad_index()==-1);leds(&lit,&dim);assert(!(lit&255u));
        }
        /* Every knob/CC value retains its native quantized rate and LED.
         * This also covers all rates that are valid but absent from pads. */
        pref_t rate_ref=division_pad_ref(0);
        int saved=pref_get(rate_ref);
        for(int raw=0;raw<128;raw++) {
            if(rate_ref.kind==R_ENG)pots[voice][rate_ref.c]=raw;
            else arp[voice][rate_ref.a]=raw;
            int expected=-1,steps=kind==1?7:9;
            for(int pad=0;pad<8;pad++) {
                int current=kind<2?(raw*steps+63)/127:raw;
                int selected=kind<2?(rate[kind][pad]*steps+63)/127:rate[kind][pad];
                if(current==selected)expected=pad;
            }
            assert(division_pad_index()==expected);leds(&lit,&dim);
            assert((lit&255u)==(expected<0?0u:1u<<expected));
        }
        if(rate_ref.kind==R_ENG)pots[voice][rate_ref.c]=saved;
        else arp[voice][rate_ref.a]=saved;
    }
    assert(!note_down && !note_up);
    ui.part=0;banks[0]=1;++serial;
    /* Lists/help remain playable, but held/record/ARP steps retain their roles. */
    ui.overlay=O_LIST;assert(division_pad_owner());ui.overlay=O_NONE;
    ui.help=1;assert(division_pad_owner());ui.help=0;
    ui.view=V_SEQ;assert(!division_pad_owner());ui.freeplay[0]=1;assert(division_pad_owner());
    ui.held_step=2;assert(!division_pad_owner());ui.held_step=-1;
#if X0X_ARP_HOOKS
    arp_page=1;assert(!division_pad_owner());arp_page=0;
#endif
    ui.rec=1;assert(!division_pad_owner());ui.rec=0;
    ui.overlay=O_ASK;assert(!division_pad_owner());ui.overlay=O_NONE;
    ui.btn=1u<<B_HOME;assert(!division_pad_owner());ui.btn=1u<<B_SAVE;assert(!division_pad_owner());ui.btn=0;
    project_busy=1;assert(!division_pad_owner());project_busy=0;
    perftest=1;assert(!division_pad_owner());perftest=0;
    clip=1;assert(!division_pad_owner());clip=0;
    smc_active=1;assert(!division_pad_owner());smc_active=0;
    ui.part=2;assert(!division_pad_owner());ui.part=0;
    ui.view=0;assert(!division_pad_owner());ui.view=V_PART;ui.freeplay[0]=0;
    /* Pending and held hits cannot migrate to another voice or sound epoch. */
    for(int change=0;change<4;change++) {
        ui.part=0;banks[0]=1;division_pad_input();smk__padq(2,90);int old=edits;
        if(change==0)ui.part=1;
        if(change==1)banks[0]=0;
        if(change==2)serial+=2; /* preset A -> B -> A before next UI poll */
        if(change==3)serial+=16; /* catches an accidentally truncated byte token */
        division_pad_input();assert(edits==old && !smk_div_pending);smk__padq(2,0);
        assert(!note_down && !note_up && !smk_div_held);
    }
    /* Release follows the press role even when the mode changes while held. */
    ui.part=0;division_pad_input();smk__padq(0,90);project_busy=1;division_pad_input();smk__padq(0,0);
    assert(!note_down && !note_up);
    smk__padq(1,90);assert(note_down==1);project_busy=0;division_pad_input();smk__padq(1,0);assert(note_up==1);
    assert(!edit_hold);
    puts("PASS: performance pad maps, native values, LEDs, ownership, sound epochs and release ledger");
}
'''
    with tempfile.TemporaryDirectory(prefix='dnbox-performance-pads-') as temp:
        source=Path(temp)/'pads.c'
        source.write_text(cpp)
        for dev in (0,1):
            for arps in (0,1):
                exe=Path(temp)/f'pads-{dev}-{arps}'
                subprocess.run([os.environ.get('CC','cc'),'-std=c11','-O1','-Wall','-Wextra','-Werror',
                                '-Wno-unused-function','-fsanitize=undefined','-fno-sanitize-recover=all',
                                f'-DX0X_DEV_WOBBLE={dev}',f'-DX0X_ARP_HOOKS={arps}',str(source),'-o',str(exe)],check=True)
                subprocess.run([str(exe)],check=True)


if __name__=='__main__':
    compile_and_run()
