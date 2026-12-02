/* SPDX-License-Identifier: GPL-3.0-only */
/* Native build.py accepts the environment switch; host amalgamated callers
 * use X0X_HOST_DEFS=-DX0X_GFINAL_CHANCE_PROBE=0 for an explicit opt-out. */
#ifndef X0X_GFINAL_CHANCE_PROBE
#define X0X_GFINAL_CHANCE_PROBE 1
#endif
#if X0X_GFINAL_CHANCE_PROBE
#include "gfinal/ui_chance_exact.h"
#ifdef X0X_HOST
/* Host UI is an amalgamated TU; native retains the strict separate object. */
#include "gfinal/ui_chance_exact.c"
#endif
enum { CHANCE_NOT_TARGET, CHANCE_DRAWN,
       CHANCE_NATIVE_LAW_PENDING, CHANCE_RENDER_ERROR };
static uint8_t chance_knob_status[4];
static int chance_draw_prepared(int cx,uint8_t prepared);
static int chance_native_knob(pref_t r,const x0x_param_t *d,int val,int cx)
{
    uint8_t prepared;
    if(r.kind!=R_BRKSET || r.a || r.b) return CHANCE_NOT_TARGET;
    /* Named configured event probabilities share one exact CHANCE type.
     * ROLL is the base stay amount before complexity/fill scaling; R2/3/4/8
     * are the native per-bar settings before length-indexed trigger scaling.
     * Neither glyph nor percent claims measured instantaneous outcomes. */
    switch(r.c){
    case BRK_BCHANCE: case BRK_ROLL:
    case BRK_R2: case BRK_R3: case BRK_R4: case BRK_R8: break;
    default: return CHANCE_NOT_TARGET;
    }
    if(!d || d->max!=100 || ui_chance_prepare_native(val,&prepared))
        return CHANCE_NATIVE_LAW_PENDING;
    return chance_draw_prepared(cx,prepared);
}

static int chance_draw_prepared(int cx,uint8_t prepared)
{
    if(prepared>6)return CHANCE_RENDER_ERROR;
#if X0X_CANVAS_TAPE
    if (cv_tape_capturing) { CV_RECORD(CVT_CHANCE,26,50,cx,prepared); return CHANCE_DRAWN; }
#endif
    const uint16_t face=SOUND_FACE;
    const uint16_t ink=ui_theme_light?SOUND_AMBER:RGB(255,186,65);
    /* Canonical Dark corners blend before RGB565 quantization. */
    const uint16_t corner=ui_theme_light?blend(face,ink,15):0xf587;
    cv_rect(cx-20,26,40,24,face);
    frame(cx-7,31,13,13,ink);
    for(int x=cx-7;x<=cx+5;x+=12){
        cv_pset(x,31,corner);
        cv_pset(x,43,corner);
    }
    uint16_t pips=ui_chance_pip_mask(prepared);
    for(int y=33;y<=39;y+=3)
        for(int x=cx-5;x<=cx+1;x+=3,pips>>=1)
            if(pips&1u)cv_rect(x,y,2,2,ink);
    return CHANCE_DRAWN;
}
#endif
