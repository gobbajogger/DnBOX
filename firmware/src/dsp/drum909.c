/* SPDX-License-Identifier: GPL-3.0-only */
/* The 9W9 TR-909 voices on the FM-1. A port of 9W9's er99_engine.c,
 * er99_circuit.h, er99_tom909.h and er99_perc909.h (GPL-3.0): the circuit models,
 * the fitted constants, the defaults and the per-trigger pinning are 9W9's, line
 * for line; only the arithmetic substrate changed (see drum909_dsp.h). Comments
 * that explain WHY a constant is what it is live in 9W9 and are not repeated. */
#define X0X_DRUM_TABLES_DEFINE              /* the shared lookup tables live here (x0x_drum_tables.h) */
#define X0X_IMA_TABLES_DEFINE               /* one IMA step/index table for breaks + 909 + engine */
#include "../../hal/fm_mac.h"
#if DNBOX_DIAG_D9_FULL_MAC
#define D9_PRIVATE_MAC 1
#define D9_ACCUMULATE fm_mac_add
#define D9_SUBTRACT fm_mac_sub
#endif
#include "drum909.h"
#include "x0x_drum_samples.h"
#include "ima_adpcm.h"
#if DNBOX_DIAG_D9_STEADY_SYNTH
#include "../../hal/fm_mac.h"
#endif
#if X0X_D9_IMA_PRECOMPUTE
#include "../app/plat.h"
#endif
#include "../x0x_cold.h"          /* X0X_COLD: init/set/get are boot/UI/MIDI — not d9_render */

#define D9_VCA_VT 0.0002f
#define D9_VCA_NORM (1.0f / (1.0f - D9_VCA_VT))

/* Soft VCA floor (snare amp + noise env gates); inline in the sample loop */
D9_INLINE float d9_vca(float x)
{
    return x > D9_VCA_VT ? (x - D9_VCA_VT) * D9_VCA_NORM : 0.0f;
}

#define D9_SNAPPY_MIX 1.95f
#define D9_BD_BASE_HZ 49.0f
#define D9_BD_DF_PER_MS 4.6f
#define D9_BD_PHOLD_MS 16.0f
#define D9_INV_TANH_1_6 1.0849887132644653f    /* 1 / tanhf(1.6f) */
#define D9_INV_TANH_2_0 1.037314772605896f     /* 1 / tanhf(2.0f) */
#define D9_PH_QUARTER 0x40000000u              /* 9W9 starts every hit at phase 0.25 */

/* 9W9's back-to-back diode rounding at the two fixed drives the circuits use */
/* inline with their tanh: they run per sample in the voice loops (no call) */
/* The input is always a triangle in [-1,1]: neither fixed drive reaches
 * the tanh clamp. Folding exact powers of two into the float coordinate
 * leaves the same rounded binary32 operations (there is no underflow). */
_Static_assert((int)X0X_TANH_SCALE == 128 && X0X_TANH_N > 256, "fixed-drive coordinates");
#if DNBOX_DIAG_D9_TANH_TAIL16 && !DNBOX_DIAG_D9_TANH_RAM
_Static_assert(X0X_TANH_TAIL_BEGIN > 256, "fixed-drive coordinates use the raw region");
#endif
D9_INLINE float d9_diode_coord(float a, float norm)
{
    fm_bits_t u = {.f=a};
    const uint32_t sign = u.u & 0x80000000u;
    u.u &= 0x7fffffffu;
    const int32_t i = (int32_t)u.f;
    const float t0 = x0x_tanh_raw[(unsigned)i], t1 = x0x_tanh_raw[(unsigned)i + 1u];
    const float fr = u.f - (float)i;
    fm_bits_t y = {.f = D9_ACCUMULATE(t0, t1 - t0, fr)};
    y.u |= sign;
    return y.f * norm;
}
D9_INLINE float d9_diode16(float x)
{
    return d9_diode_coord((1.6f * X0X_TANH_SCALE) * x, D9_INV_TANH_1_6);
}
D9_INLINE float d9_diode20_phase(uint32_t ph)
{
    const uint32_t fold = ph ^ (uint32_t)((int32_t)ph >> 31);
    return d9_diode_coord((float)(int32_t)fold * (1.0f / 4194304.0f) - 256.0f, D9_INV_TANH_2_0);
}
/* d9_shape with the diode (every voice's default type) inline, tanh included */
D9_INLINE float d9_shape_v(const d9_shape_t *s, float x, float *st)
{
    if (s->type == 0)
        return d9_tanh_inline(s->k * x) * s->g;
    return d9_shape_other(s, x, st);
}

/* ===================================================================== */
/* Parameters                                                             */
/* ===================================================================== */
enum { CV_LIN, CV_EXP, CV_SW };
enum { F_TUNE, F_ATTACK, F_DECAY, F_LEVEL, F_PDEPTH, F_PITCH, F_DRIVE, F_DIST, F_REV, F_DLY,
       F_TONE, F_SNAPPY, F_TAIL, F_ACCENT, F_VEL, F_PAN };

const char *const x0x_dist_names[8] = {
    "Off", "Diode", "Clip", "SAT", "BFZ", "PDIST", "Fold", "Crush"
};

#if DNBOX_DIAG_D9_COMPACT_SPEC
/* Linear ranges and pot maps share conversion and descriptor IDs. The
 * public metadata remains in immutable objects with stable addresses. */
enum {
    D9_CV_UNIT = 0x80, D9_CV_BD_TUNE, D9_CV_LEVEL,
    D9_CV_SD_DECAY, D9_CV_ACCENT, D9_CV_SWITCH
};
_Static_assert(X0X_EXP_COUNT <= D9_CV_UNIT,
               "exponential table IDs must precede linear conversions");
typedef struct { x0x_param_t ui; uint8_t field, convert; } d9_pspec_t;

#define ITEM(name, field, def, convert) {{name, 127, def, 0}, field, convert}
#define EXP(name, field, def, table) ITEM(name, field, def, X0X_EXP_##table)
#define LEVEL(def) ITEM("Level", F_LEVEL, def, D9_CV_LEVEL)
#define DRIVE(def) EXP("Drive", F_DRIVE, def, DRIVE)
enum {
    S_BD_TUNE, S_BD_ATTACK, S_BD_DECAY, S_BD_LVL, S_BD_PD, S_BD_PITCH, S_DRIVE0,
    S_DIST, S_REV, S_DLY, S_PAN,
    S_SD_TUNE, S_SD_TONE, S_SD_SNAPPY, S_SD_DECAY, S_SD_LVL, S_SD_DRIVE,
    S_LT_TUNE, S_LT_DECAY, S_MT_TUNE, S_MT_DECAY, S_HT_TUNE, S_HT_DECAY,
    S_TOM_LVL, S_TOM_ATTACK, S_TOM_DRIVE,
    S_RS_LVL, S_RS_TUNE, S_RS_DRIVE,
    S_CP_LVL, S_CP_TUNE, S_CP_TAIL, S_CP_DRIVE,
    S_CH_DECAY, S_CH_LVL, S_OH_DECAY, S_OH_LVL, S_SMP_TUNE,
    S_CR_LVL, S_RD_LVL, S_CY_DECAY, S_ACCENT, S_VEL
};
static const d9_pspec_t d9_pots[] = {
    [S_BD_TUNE]    = ITEM("Tune", F_TUNE, 34, D9_CV_BD_TUNE),
    [S_BD_ATTACK]  = ITEM("Attack", F_ATTACK, 13, D9_CV_UNIT),
    [S_BD_DECAY]   = EXP("Decay", F_DECAY, 90, BD_DECAY),
    [S_BD_LVL]     = LEVEL(94),
    [S_BD_PD]      = ITEM("P.Dpth", F_PDEPTH, 0, D9_CV_UNIT),
    [S_BD_PITCH]   = EXP("Pitch", F_PITCH, 45, BD_PITCH),
    [S_DRIVE0]     = DRIVE(0),
    [S_DIST]       = {{"Dist", 6, 0, &x0x_dist_names[1]}, F_DIST, D9_CV_SWITCH},
    [S_REV]        = ITEM("Rev", F_REV, 0, D9_CV_UNIT),
    [S_DLY]        = ITEM("Dly", F_DLY, 0, D9_CV_UNIT),
    [S_PAN]        = ITEM("Pan", F_PAN, 64, D9_CV_SWITCH),
    [S_SD_TUNE]    = EXP("Tune", F_TUNE, 64, SD_TUNE),
    [S_SD_TONE]    = EXP("Tone", F_TONE, 68, SD_TONE),
    [S_SD_SNAPPY]  = ITEM("Snappy", F_SNAPPY, 64, D9_CV_UNIT),
    [S_SD_DECAY]   = ITEM("Decay", F_DECAY, 41, D9_CV_SD_DECAY),
    [S_SD_LVL]     = LEVEL(58),
    [S_SD_DRIVE]   = DRIVE(36),
    [S_LT_TUNE]    = EXP("Tune", F_TUNE, 66, LT_TUNE),
    [S_LT_DECAY]   = EXP("Decay", F_DECAY, 111, LT_DECAY),
    [S_MT_TUNE]    = EXP("Tune", F_TUNE, 69, MT_TUNE),
    [S_MT_DECAY]   = EXP("Decay", F_DECAY, 100, MT_DECAY),
    [S_HT_TUNE]    = EXP("Tune", F_TUNE, 53, HT_TUNE),
    [S_HT_DECAY]   = EXP("Decay", F_DECAY, 105, HT_DECAY),
    [S_TOM_LVL]    = LEVEL(52),
    [S_TOM_ATTACK] = ITEM("Attack", F_ATTACK, 23, D9_CV_UNIT),
    [S_TOM_DRIVE]  = DRIVE(41),
    [S_RS_LVL]     = LEVEL(103),
    [S_RS_TUNE]    = EXP("Tune", F_TUNE, 62, RS_TUNE),
    [S_RS_DRIVE]   = DRIVE(24),
    [S_CP_LVL]     = LEVEL(122),
    [S_CP_TUNE]    = EXP("Tune", F_TUNE, 63, CP_TUNE),
    [S_CP_TAIL]    = EXP("Tail", F_TAIL, 63, CP_TAIL),
    [S_CP_DRIVE]   = DRIVE(30),
    [S_CH_DECAY]   = EXP("Decay", F_DECAY, 84, CH_DECAY),
    [S_CH_LVL]     = LEVEL(89),
    [S_OH_DECAY]   = EXP("Decay", F_DECAY, 97, OH_DECAY),
    [S_OH_LVL]     = LEVEL(80),
    [S_SMP_TUNE]   = EXP("Tune", F_TUNE, 64, SMP_PITCH),
    [S_CR_LVL]     = LEVEL(47),
    [S_RD_LVL]     = LEVEL(42),
    [S_CY_DECAY]   = EXP("Decay", F_DECAY, 108, CY_DECAY),
    [S_ACCENT]     = ITEM("Accent", F_ACCENT, 42, D9_CV_ACCENT),
    [S_VEL]        = ITEM("Veloc", F_VEL, 127, D9_CV_UNIT)
};
#undef ITEM
#undef EXP
#undef LEVEL
#undef DRIVE

#define D9_FX S_DIST, S_REV, S_DLY, S_PAN
#define D9_TOM S_TOM_LVL, S_TOM_ATTACK, S_TOM_DRIVE, D9_FX
#define D9_ROWS(X) \
    X(DR_BD, S_BD_TUNE, S_BD_ATTACK, S_BD_DECAY, S_BD_LVL, S_BD_PD, S_BD_PITCH, S_DRIVE0, D9_FX) \
    X(DR_SD, S_SD_TUNE, S_SD_TONE, S_SD_SNAPPY, S_SD_DECAY, S_SD_LVL, S_SD_DRIVE, D9_FX) \
    X(DR_LT, S_LT_TUNE, S_LT_DECAY, D9_TOM) \
    X(DR_MT, S_MT_TUNE, S_MT_DECAY, D9_TOM) \
    X(DR_HT, S_HT_TUNE, S_HT_DECAY, D9_TOM) \
    X(DR_RS, S_RS_LVL, S_RS_TUNE, S_RS_DRIVE, D9_FX) \
    X(DR_CP, S_CP_LVL, S_CP_TUNE, S_CP_TAIL, S_CP_DRIVE, D9_FX) \
    X(DR_CH, S_CH_DECAY, S_CH_LVL, S_SMP_TUNE, S_DRIVE0, D9_FX) \
    X(DR_OH, S_OH_DECAY, S_OH_LVL, S_SMP_TUNE, S_DRIVE0, D9_FX) \
    X(DR_CR, S_SMP_TUNE, S_CR_LVL, S_CY_DECAY, S_DRIVE0, D9_FX) \
    X(DR_RD, S_SMP_TUNE, S_RD_LVL, S_CY_DECAY, S_DRIVE0, D9_FX) \
    X(DR_KIT, S_ACCENT, S_VEL)
#define D9_ROW(voice, ...) [voice] = {__VA_ARGS__},
static const uint8_t d9_spec_ids[DR_NUM + 1][DR_MAX_PARAMS] = {D9_ROWS(D9_ROW)};
#undef D9_ROW
#define D9_COUNT(voice, ...) [voice] = sizeof((uint8_t[]){__VA_ARGS__}),
static const uint8_t d9_nspec[DR_NUM + 1] = {D9_ROWS(D9_COUNT)};
#undef D9_COUNT
#undef D9_ROWS
#undef D9_TOM
#undef D9_FX

X0X_COLD static const d9_pspec_t *d9_spec(int voice, int i)
{
    return &d9_pots[d9_spec_ids[voice][i]];
}

static int d9_curve(const d9_pspec_t *s)
{
    if (s->convert < D9_CV_UNIT)
        return CV_EXP;
    return s->convert == D9_CV_SWITCH ? CV_SW : CV_LIN;
}
#else
typedef struct {
    x0x_param_t ui;
    uint8_t field, curve, exp;
    float lo, hi;
} d9_pspec_t;


#define LIN(nm, f, d, lo, hi) { { nm, 127, d, 0 }, f, CV_LIN, 0, lo, hi }
#define EXP(nm, f, d, tab)    { { nm, 127, d, 0 }, f, CV_EXP, X0X_EXP_##tab, 0.0f, 0.0f }
#define DRIVE(d)              EXP("Drive", F_DRIVE, d, DRIVE)
#define DIST                  { { "Dist", 6, 0, (&x0x_dist_names[1]) }, F_DIST, CV_SW, 0, 0.0f, 0.0f }
#define SENDS                 LIN("Rev", F_REV, 0, 0.0f, 1.0f), LIN("Dly", F_DLY, 0, 0.0f, 1.0f)
#define LEVEL(d)              LIN("Level", F_LEVEL, d, 0.0f, 1.35f)
#define PAN                   { { "Pan", 127, 64, 0 }, F_PAN, CV_SW, 0, 0.0f, 0.0f }   /* X0X: last on every voice */

/* Pot defaults are the positions 9W9 seeds from its engineering defaults
 * (er99_engine_seed_pots); the engine itself starts on the exact defaults. */
/* Kick, closed/open hat, and crash/ride all end on this Drive=0 FX block.
 * One copy. SD/RS/CP/toms keep their own Drive default and reuse Dist+Rev+Dly+Pan
 * from index 1. */
static const d9_pspec_t d9_fx0_tail[] = {
    DRIVE(0), DIST, SENDS, PAN,
};
#define D9_FX0_N NP(d9_fx0_tail)
#define D9_BD_HEAD 6
#define D9_BD_N (D9_BD_HEAD + D9_FX0_N)
static const d9_pspec_t d9_bd_p[] = {
    LIN("Tune", F_TUNE, 34, 6.0f, 32.0f), LIN("Attack", F_ATTACK, 13, 0.0f, 1.0f),
    EXP("Decay", F_DECAY, 90, BD_DECAY), LEVEL(94),
    LIN("P.Dpth", F_PDEPTH, 0, 0.0f, 1.0f), EXP("Pitch", F_PITCH, 45, BD_PITCH),
};
/* Snare / rim / clap / toms keep their own Drive default, then reuse Dist+Rev+Dly+Pan
 * from d9_fx0_tail[1..] (same records as kick/hats/cymbals after Drive=0). */
#define D9_FX_AFTER_DRIVE 1
#define D9_FX_DIST_N (D9_FX0_N - D9_FX_AFTER_DRIVE)
static const d9_pspec_t d9_sd_p[] = {
    EXP("Tune", F_TUNE, 64, SD_TUNE), EXP("Tone", F_TONE, 68, SD_TONE),
    LIN("Snappy", F_SNAPPY, 64, 0.0f, 1.0f), LIN("Decay", F_DECAY, 41, 120.0f, 800.0f),   /* X0X: 9W9's fixed 340 ms */
    LEVEL(58), DRIVE(36),
};
#define D9_SD_HEAD NP(d9_sd_p)
#define D9_SD_N (D9_SD_HEAD + D9_FX_DIST_N)
/* The low, mid, and high toms share Level+Attack+Drive, then Dist+sends+pan
 * from d9_fx0_tail[1..]. Tune and decay stay on each tom head. */
static const d9_pspec_t d9_tom_tail[] = {
    LEVEL(52), LIN("Attack", F_ATTACK, 23, 0.0f, 1.0f), DRIVE(41),
};
#define D9_TOM_HEAD 2
#define D9_TOM_MID NP(d9_tom_tail)
#define D9_TOM_N (D9_TOM_HEAD + D9_TOM_MID + D9_FX_DIST_N)
static const d9_pspec_t d9_lt_p[] = {
    EXP("Tune", F_TUNE, 66, LT_TUNE), EXP("Decay", F_DECAY, 111, LT_DECAY),
};
static const d9_pspec_t d9_mt_p[] = {
    EXP("Tune", F_TUNE, 69, MT_TUNE), EXP("Decay", F_DECAY, 100, MT_DECAY),
};
static const d9_pspec_t d9_ht_p[] = {
    EXP("Tune", F_TUNE, 53, HT_TUNE), EXP("Decay", F_DECAY, 105, HT_DECAY),
};
static const d9_pspec_t d9_rs_p[] = {
    LEVEL(103), EXP("Tune", F_TUNE, 62, RS_TUNE), DRIVE(24),
};
#define D9_RS_HEAD NP(d9_rs_p)
#define D9_RS_N (D9_RS_HEAD + D9_FX_DIST_N)
static const d9_pspec_t d9_cp_p[] = {
    LEVEL(122), EXP("Tune", F_TUNE, 63, CP_TUNE), EXP("Tail", F_TAIL, 63, CP_TAIL), DRIVE(30),
};
#define D9_CP_HEAD NP(d9_cp_p)
#define D9_CP_N (D9_CP_HEAD + D9_FX_DIST_N)
/* Hats and cymbals share this sample-pitch Tune record (same defaults). */
static const d9_pspec_t d9_smp_tune[] = {
    EXP("Tune", F_TUNE, 64, SMP_PITCH),
};
/* Closed and open hats: decay + level per hat, then shared tune, then fx0. */
#define D9_HAT_HEAD 2
#define D9_HAT_N (D9_HAT_HEAD + NP(d9_smp_tune) + D9_FX0_N)
static const d9_pspec_t d9_ch_p[] = {
    EXP("Decay", F_DECAY, 84, CH_DECAY), LEVEL(89),
};
static const d9_pspec_t d9_oh_p[] = {
    EXP("Decay", F_DECAY, 97, OH_DECAY), LEVEL(80),
};
/* Crash and ride: shared tune, level per cymbal, then shared decay, then fx0. */
static const d9_pspec_t d9_cy_decay[] = {
    EXP("Decay", F_DECAY, 108, CY_DECAY),
};
#define D9_CY_LVL 1
#define D9_CY_HEAD (NP(d9_smp_tune) + D9_CY_LVL) /* tune + level; pot order unchanged */
#define D9_CY_N (D9_CY_HEAD + NP(d9_cy_decay) + D9_FX0_N)
static const d9_pspec_t d9_cr_p[] = {
    LEVEL(47),
};
static const d9_pspec_t d9_rd_p[] = {
    LEVEL(42),
};
static const d9_pspec_t d9_kit_p[] = {
    LIN("Accent", F_ACCENT, 42, 1.0f, 4.0f), LIN("Veloc", F_VEL, 127, 0.0f, 1.0f),
};

#define NP(a) ((int)(sizeof(a) / sizeof(a[0])))
static const d9_pspec_t *const d9_specs[DR_NUM + 1] = {
    d9_bd_p, d9_sd_p, d9_lt_p, d9_mt_p, d9_ht_p, d9_rs_p, d9_cp_p, d9_ch_p, d9_oh_p, d9_cr_p, d9_rd_p, d9_kit_p,
};
/* every list must fit pots[][DR_MAX_PARAMS]: a longer one writes into the next voice's pots */
#define FITS(a) _Static_assert(NP(a) <= DR_MAX_PARAMS, #a " has more params than DR_MAX_PARAMS")
FITS(d9_bd_p); FITS(d9_sd_p); FITS(d9_lt_p); FITS(d9_mt_p); FITS(d9_ht_p); FITS(d9_rs_p); FITS(d9_cp_p);
FITS(d9_ch_p); FITS(d9_oh_p); FITS(d9_cr_p); FITS(d9_rd_p); FITS(d9_kit_p); FITS(d9_tom_tail); FITS(d9_fx0_tail);
FITS(d9_smp_tune); FITS(d9_cy_decay);
_Static_assert(NP(d9_bd_p) == D9_BD_HEAD, "kick head is tune..pitch only");
_Static_assert(D9_BD_N <= DR_MAX_PARAMS, "kick pot count");
_Static_assert(NP(d9_sd_p) == D9_SD_HEAD, "snare head ends at drive");
_Static_assert(D9_SD_N <= DR_MAX_PARAMS, "snare pot count");
_Static_assert(NP(d9_rs_p) == D9_RS_HEAD, "rim head ends at drive");
_Static_assert(D9_RS_N <= DR_MAX_PARAMS, "rim pot count");
_Static_assert(NP(d9_cp_p) == D9_CP_HEAD, "clap head ends at drive");
_Static_assert(D9_CP_N <= DR_MAX_PARAMS, "clap pot count");
_Static_assert(NP(d9_lt_p) == D9_TOM_HEAD && NP(d9_mt_p) == D9_TOM_HEAD && NP(d9_ht_p) == D9_TOM_HEAD,
               "tom heads are tune and decay only");
_Static_assert(NP(d9_tom_tail) == D9_TOM_MID, "tom mid is level, attack, drive");
_Static_assert(D9_TOM_N <= DR_MAX_PARAMS, "tom pot count");
_Static_assert(NP(d9_ch_p) == D9_HAT_HEAD && NP(d9_oh_p) == D9_HAT_HEAD,
               "hat heads are decay and level only");
_Static_assert(D9_HAT_N <= DR_MAX_PARAMS, "hat pot count");
_Static_assert(NP(d9_cr_p) == D9_CY_LVL && NP(d9_rd_p) == D9_CY_LVL,
               "cymbal heads are level only; tune is shared");
_Static_assert(D9_CY_N <= DR_MAX_PARAMS, "cymbal pot count");
static const uint8_t d9_nspec[DR_NUM + 1] = {
    D9_BD_N, D9_SD_N, D9_TOM_N, D9_TOM_N, D9_TOM_N, D9_RS_N, D9_CP_N,
    D9_HAT_N, D9_HAT_N, D9_CY_N, D9_CY_N, NP(d9_kit_p),
};

/* UI / MIDI pot metadata — not the 909 audio render (X0X_COLD) */
X0X_COLD static const d9_pspec_t *d9_spec(int voice, int i)
{
    if (voice == DR_BD && i >= D9_BD_HEAD)
        return &d9_fx0_tail[i - D9_BD_HEAD];
    if (voice == DR_SD && i >= D9_SD_HEAD)
        return &d9_fx0_tail[i - D9_SD_HEAD + D9_FX_AFTER_DRIVE];
    if (voice == DR_RS && i >= D9_RS_HEAD)
        return &d9_fx0_tail[i - D9_RS_HEAD + D9_FX_AFTER_DRIVE];
    if (voice == DR_CP && i >= D9_CP_HEAD)
        return &d9_fx0_tail[i - D9_CP_HEAD + D9_FX_AFTER_DRIVE];
    if (voice == DR_LT || voice == DR_MT || voice == DR_HT) {
        if (i >= D9_TOM_HEAD + D9_TOM_MID)
            return &d9_fx0_tail[i - (D9_TOM_HEAD + D9_TOM_MID) + D9_FX_AFTER_DRIVE];
        if (i >= D9_TOM_HEAD)
            return &d9_tom_tail[i - D9_TOM_HEAD];
    }
    if (voice == DR_CH || voice == DR_OH) {
        if (i < D9_HAT_HEAD)
            return &d9_specs[voice][i];
        if (i == D9_HAT_HEAD)
            return &d9_smp_tune[0];
        return &d9_fx0_tail[i - (D9_HAT_HEAD + 1)];
    }
    if (voice == DR_CR || voice == DR_RD) {
        if (i == 0)
            return &d9_smp_tune[0];
        if (i == 1)
            return &d9_specs[voice][0];
        if (i == D9_CY_HEAD)
            return &d9_cy_decay[0];
        return &d9_fx0_tail[i - (D9_CY_HEAD + 1)];
    }
    return &d9_specs[voice][i];
}

static int d9_curve(const d9_pspec_t *s)
{
    return s->curve;
}
#endif

int drum909_nparams(int voice)
{
    return voice >= 0 && voice <= DR_KIT ? d9_nspec[voice] : 0;
}

const x0x_param_t *drum909_param(int voice, int i)
{
    if (voice < 0 || voice > DR_KIT || i < 0 || i >= d9_nspec[voice])
        return 0;
    return &d9_spec(voice, i)->ui;
}

/* UI / tests only — not the audio render (X0X_COLD) */
X0X_COLD int drum909_get(const drum909_t *d, int voice, int i)
{
    if (voice < 0 || voice > DR_KIT || i < 0 || i >= d9_nspec[voice])
        return 0;
    return d->pots[voice][i];
}

/* er99_pot_to_value */
static float d9_pot_value(const d9_pspec_t *s, int pot)
{
    if (d9_curve(s) == CV_EXP)
#if DNBOX_DIAG_D9_COMPACT_SPEC
        return x0x_pot_exp_value(s->convert, pot);
#else
        return x0x_pot_exp_value(s->exp, pot);
#endif
    if (d9_curve(s) == CV_SW)
        return (float)pot;
    const float t = (float)pot / 127.0f;
#if DNBOX_DIAG_D9_COMPACT_SPEC
    static const float ranges[][2] = {
        [D9_CV_UNIT - D9_CV_UNIT] = {0.0f, 1.0f},
        [D9_CV_BD_TUNE - D9_CV_UNIT] = {6.0f, 32.0f},
        [D9_CV_LEVEL - D9_CV_UNIT] = {0.0f, 1.35f},
        [D9_CV_SD_DECAY - D9_CV_UNIT] = {120.0f, 800.0f},
        [D9_CV_ACCENT - D9_CV_UNIT] = {1.0f, 4.0f}
    };
    const float *range = ranges[s->convert - D9_CV_UNIT];
    return range[0] + (range[1] - range[0]) * t;
#else
    return s->lo + (s->hi - s->lo) * t;
#endif
}

/* UI readout: the engine value of a pot and its unit (X0X_U_*). BD Tune is a
 * sweep time constant whose unit is not confirmed, so it stays unitless. */
X0X_COLD int drum909_param_si(int voice, int i, int pot, float *val)
{
    if (voice < 0 || voice > DR_KIT || i < 0 || i >= d9_nspec[voice])
        return X0X_U_NONE;
    const d9_pspec_t *s = d9_spec(voice, i);
    if (d9_curve(s) == CV_SW)
        return X0X_U_NONE;
    float v = d9_pot_value(s, pot);
    *val = v;
    switch (s->field) {
    case F_LEVEL: case F_ACCENT: return X0X_U_GAIN;
    case F_VEL: *val=v*100;return X0X_U_PCT;
    case F_DRIVE: *val=(float)pot*100/127;return X0X_U_PCT;
    case F_PITCH: return X0X_U_RATIO;
    case F_REV: case F_DLY: case F_ATTACK: case F_PDEPTH: case F_SNAPPY: *val = v * 100.0f; return X0X_U_PCT;
    case F_DECAY: case F_TAIL: return X0X_U_MS;
    case F_TONE: /* SD noise decay: fixed 24 ms hold is separate. */
        *val = v * 0.7f; return X0X_U_MS; /* admitted pot table is 300..4000 */
    case F_TUNE:
        if (voice==DR_BD && d9_curve(s)==CV_LIN)return X0X_U_MS;
        if (d9_curve(s) != CV_EXP) return X0X_U_NONE;
#if DNBOX_DIAG_D9_COMPACT_SPEC
        return s->convert == X0X_EXP_SMP_PITCH ? X0X_U_RATIO : X0X_U_HZ;
#else
        return s->exp == X0X_EXP_SMP_PITCH ? X0X_U_RATIO : X0X_U_HZ;
#endif
    default: return X0X_U_NONE;
    }
}

/* 909 kick base pitch (FINAL-GOAL row 16: "909 pitch and tune shouldn't be doing
 * the same thing"). PITCH is a base-pitch offset in its own right, at any P.Dpth: the
 * ratio to the default pot 45 (whose 1.0034 table word, and the boot 1.0, read as
 * 0 st, so the default kit is bit-identical). TUNE stays the sweep time constant.
 * Before this, base = BASE*(1+m*(pm-1)) made PITCH inert at the default P.Dpth 0. */
#define D9_BD_PITCH_POT0 45
static float d9_bd_base(float pm)
{
    const float unity = x0x_pot_exp_value(X0X_EXP_BD_PITCH, D9_BD_PITCH_POT0);
    if (!(pm > 0.0f) || (pm >= 1.0f && pm <= unity)) return D9_BD_BASE_HZ;
    return D9_BD_BASE_HZ * (pm / unity);
}

/* UI: the 909 kick's pitch t ms after a hit, from its pot values (Tune = sweep
 * time constant ms, P.Dpth, Pitch), the same formula d9_bt_trigger/d9_render_bd use. */
X0X_COLD float drum909_bd_hz(float tau, float m, float pm, float t_ms)
{
    tau = tau < 6.0f ? 6.0f : (tau > 32.0f ? 32.0f : tau);
    m = m < 0.0f ? 0.0f : (m > 1.0f ? 1.0f : m);
    if (!(pm > 0.0f)) pm = 1.0f;
    float base = d9_bd_base(pm), df = D9_BD_DF_PER_MS * tau * (1.0f + 1.2f * m);
    t_ms -= D9_BD_PHOLD_MS;
    return base + (t_ms > 0.0f ? df * fm_expf(-t_ms / tau) : df);
}

/* UI glyph motion: the voice's own amplitude envelope now (the value its last
 * render tick returned), before level/velocity. 0 when the voice is idle. */
X0X_COLD float drum909_env(const drum909_t *d, int voice)
{
    float e;
    switch (voice) {
    case DR_BD: case DR_SD: e = d->bt[voice].amp.cur; break;
    case DR_LT: case DR_MT: case DR_HT: e = d->tom[voice - DR_LT].env[0].cur; break;
    case DR_RS: e = d->rim.amp.cur; break;
    case DR_CP: e = d->clap.burst.cur + d->clap.tail.cur; break;
    case DR_CH: case DR_OH: case DR_CR: case DR_RD:
        e = d->smp[voice - DR_CH].playing ? d->smp[voice - DR_CH].out.cur : 0.0f; break;
    default: return 0.0f;
    }
    return e > 0.0f ? e : 0.0f;
}

/* ===================================================================== */
/* Rim and clap filter setup (er99_rim909_retune, er99_clap909_retune)    */
/* ===================================================================== */
__attribute__((noinline)) static void d9_rim_retune(d9_rim_t *v)
{
    d9_biquad_set(&v->bp1, D9_BP, v->tune, v->res);
    d9_biquad_set(&v->bp2, D9_BP, v->tune2, v->res * 1.1f);
}

static void d9_clap_retune(d9_clap_t *v) { d9_biquad_set(&v->bp, D9_BP, v->tune, v->res); }

__attribute__((noinline)) static void d9_smp_rate(d9_smp_t *s)
{
    const float p = s->pitch > 0.0f ? s->pitch : 1.0f;
    s->inc = (uint32_t)p;
    s->incf = (uint32_t)((p - (float)s->inc) * 4294967296.0f);
}

/* ===================================================================== */
/* Apply one parameter (er99_engine_set_raw for the keys the panel has)   */
/* ===================================================================== */
static void d9_apply(drum909_t *d, int voice, int field, float v)
{
    if (field == F_PAN) {
        if (voice < DR_NUM)
            x0x_pan_gains((int)v, &d->pan_l[voice], &d->pan_r[voice]);
        return;
    }
    if (field == F_REV || field == F_DLY) {
        float *a = field == F_DLY ? d->send_dly : d->send_rev;
        a[voice] = v < 0.0f ? 0.0f : (v > 1.0f ? 1.0f : v);
        return;
    }
    if (voice == DR_KIT) {
        if (field == F_ACCENT) d->accent = v;
        else d->vel_depth = v < 0.0f ? 0.0f : (v > 1.0f ? 1.0f : v);
        return;
    }
    if (voice <= DR_HT) {
        d9_bt_t *b = &d->bt[voice];
        switch (field) {
        case F_TUNE: b->tune = v; break;
        case F_ATTACK: b->attack = v; break;
        case F_DECAY: b->decay = v; break;
        case F_LEVEL: b->level = v; break;
        case F_PDEPTH: b->sweep_depth = v; break;
        case F_PITCH: b->pitch_mod = v; break;
        case F_TONE: b->noise_decay = v; break;
        case F_SNAPPY: b->snappy = v; break;
        case F_DRIVE: b->drive = v; break;
        case F_DIST: b->dist_type = (int32_t)v; break;
        default: break;
        }
        d9_shape_prep(&b->shape, b->drive, b->dist_type);
        return;
    }
    if (voice == DR_RS) {
        d9_rim_t *r = &d->rim;
        switch (field) {
        case F_TUNE: r->tune = v; d9_rim_retune(r); break;
        case F_LEVEL: r->level = v; break;
        case F_DRIVE: r->drive = v; break;
        case F_DIST: r->dist_type = (int32_t)v; break;
        default: break;
        }
        d9_shape_prep(&r->shape, r->drive, r->dist_type);
        return;
    }
    if (voice == DR_CP) {
        d9_clap_t *c = &d->clap;
        switch (field) {
        case F_TUNE: c->tune = v; d9_clap_retune(c); break;
        case F_TAIL: c->tail_decay = v; break;
        case F_LEVEL: c->level = v; break;
        case F_DRIVE: c->drive = v; break;
        case F_DIST: c->dist_type = (int32_t)v; break;
        default: break;
        }
        d9_shape_prep(&c->shape, c->drive, c->dist_type);
        return;
    }
    d9_smp_t *s = &d->smp[voice - DR_CH];
    switch (field) {
    case F_TUNE: s->pitch = v; d9_smp_rate(s); break;
    case F_DECAY: s->decay = v; break;
    case F_LEVEL: s->volume = v; break;
    case F_DRIVE: s->drive = v; break;
    case F_DIST: s->dist_type = (int32_t)v; break;
    default: break;
    }
    d9_shape_prep(&s->shape, s->drive, s->dist_type);
}

/* UI/MIDI pot path — not the 909 audio render (X0X_COLD) */
X0X_COLD void drum909_set(drum909_t *d, int voice, int i, int value)
{
    if (voice < 0 || voice > DR_KIT || i < 0 || i >= d9_nspec[voice])
        return;
    const d9_pspec_t *s = d9_spec(voice, i);
    if (value < 0) value = 0;
    if (value > s->ui.max) value = s->ui.max;
    d->pots[voice][i] = (uint8_t)value;
    d9_apply(d, voice, s->field, d9_pot_value(s, value));
}

/* ===================================================================== */
/* Init (er99_engine_init)                                                */
/* ===================================================================== */
/* Boot only (drum909_init). d9_render stays -O2. */
X0X_COLD static void d9_bt_init(d9_bt_t *v)
{
    d9_biquad_set(&v->dc_block, D9_HP, 20.0f, 0.7071f);
    d9_env_set(&v->pitch, v->tune);
    d9_env_set(&v->amp, 0.0f);
    d9_env_set(&v->click_env, 0.0f);
    d9_env_set(&v->noise_env, 0.0f);
    d9_biquad_set(&v->click_lp, D9_LP, v->click_tone > 0.0f ? v->click_tone : 3000.0f, 0.7071f);
    d9_biquad_set(&v->noise_hpf, D9_HP, v->noise_hp > 0.0f ? v->noise_hp : 800.0f, 0.7071f);
    d9_biquad_set(&v->noise_lpf, D9_LP, 6500.0f, 0.7071f);
    if (v->pitch_mod <= 0.0f)
        v->pitch_mod = 1.0f;
    d9_shape_prep(&v->shape, v->drive, v->dist_type);
}

/* Boot only (engine_init). d9_render and drum909_trigger stay -O2. */
#if X0X_D9_IMA_PRECOMPUTE
/* Predictor magnitude is at most 61436. The next index depends only on
 * magnitude and current index, so both signs share each entry. */
#if DNBOX_DIAG_BREAK_IMA_TABLE
#include "ima_precomputed.h"
uint16_t d9_ima_delta[89][8] X0X_POOL;
uint8_t d9_ima_index[89][8] X0X_POOL;
static uint8_t d9_ima_initialized;
#define D9_IMA_INIT_LINKAGE
#else
static uint16_t d9_ima_delta[89][8] X0X_POOL;
static uint8_t d9_ima_index[89][8] X0X_POOL;
#define D9_IMA_INIT_LINKAGE static
#endif

X0X_COLD D9_IMA_INIT_LINKAGE void d9_init_ima_transitions(void)
{
#if DNBOX_DIAG_BREAK_IMA_TABLE
    if (d9_ima_initialized) return;
#endif
    for (int index = 0; index < 89; ++index) {
        const int step = IMA_STEP_T[index];
        for (unsigned magnitude = 0; magnitude < 8; ++magnitude) {
            const int delta = ((step * (int)(2u * magnitude + 1u)) >> 3)
                - IMA_ROUND_CORR[((step & 7) << 3) | magnitude];
            const int next = index + IMA_IDX_T[magnitude];
            const int clamped = next < 0 ? 0 : next > 88 ? 88 : next;
            d9_ima_delta[index][magnitude] = (uint16_t)delta;
            d9_ima_index[index][magnitude] = (uint8_t)clamped;
        }
    }
#if DNBOX_DIAG_BREAK_IMA_TABLE
    d9_ima_initialized = 1;
#endif
}

#if DNBOX_DIAG_BREAK_IMA_TABLE
#define d9_ima_decode ima_precomputed_decode
#else
static inline int32_t d9_ima_decode(const uint8_t *data, uint32_t i, int32_t *pred, int32_t *index)
{
    const uint32_t byte = data[i >> 1];
    const unsigned code = (i & 1u) ? (byte >> 4) : (byte & 15u);
    const unsigned magnitude = code & 7u;
    const int32_t delta = d9_ima_delta[*index][magnitude];
    const int32_t next = d9_ima_index[*index][magnitude];
    const int32_t sample = *pred + ((code & 8u) ? -delta : delta);
#if DNBOX_DIAG_D9_IMA_SAT16
    *pred = fm_sat16(sample);
#else
    *pred = sample < -32768 ? -32768 : sample > 32767 ? 32767 : sample;
#endif
    *index = next;
    return *pred;
}
#endif

#else
#define d9_ima_decode ima_decode
#endif

#if DNBOX_DIAG_D9_TANH_RAM
static X0X_COLD __attribute__((noinline)) void d9_init_tanh(void)
{
    enum { SEED_STORED = sizeof x0x_tanh_boot_seed / sizeof x0x_tanh_boot_seed[0] };
#if DNBOX_DIAG_D9_TANH_SEED_PACK
    enum { SEED_WORDS = X0X_TANH_BOOT_SEED_WORDS };
    _Static_assert(SEED_STORED == 3, "third-difference seed requires three words");
#else
    enum { SEED_WORDS = SEED_STORED };
#endif
    _Static_assert(SEED_WORDS >= 3 && SEED_WORDS < X0X_TANH_N + 2u &&
                   sizeof x0x_tanh_boot_delta == (X0X_TANH_N + 3u - SEED_WORDS) / 2u,
                   "tanh seed and residuals must cover the entire table");
    /* Startup zeros this storage. The last entry is the nonzero guard
     * point and is written last, so repeated engine init needs no decode. */
    if (x0x_tanh_raw[X0X_TANH_N + 1u] != 0.0f)
        return;
    for (unsigned i = 0; i < SEED_STORED; ++i)
        x0x_tanh_raw[i] = (fm_bits_t){.u = x0x_tanh_boot_seed[i]}.f;
    uint32_t word = x0x_tanh_boot_seed[SEED_STORED - 1u];
    uint32_t d1 = word - x0x_tanh_boot_seed[SEED_STORED - 2u];
    uint32_t d2 = d1 - (x0x_tanh_boot_seed[SEED_STORED - 2u] - x0x_tanh_boot_seed[SEED_STORED - 3u]);
#if DNBOX_DIAG_D9_TANH_SEED_PACK
    const uint8_t *early = x0x_tanh_boot_early;
    for (unsigned i = SEED_STORED; i < SEED_WORDS; ++i) {
        uint32_t code = 0;
        unsigned shift = 0, octet;
        do {
            octet = *early++;
            code |= (uint32_t)(octet & 127u) << shift;
            shift += 7;
        } while (octet & 128u);
        d2 += (code >> 1) ^ (0u - (code & 1u));
        d1 += d2;
        word += d1;
        x0x_tanh_raw[i] = (fm_bits_t){.u = word}.f;
    }
#endif
    for (unsigned i = 0; i < X0X_TANH_N + 2u - SEED_WORDS; ++i) {
        const unsigned nibble = (x0x_tanh_boot_delta[i >> 1] >> ((i & 1u) * 4u)) & 15u;
        d2 += (uint32_t)((int)(nibble ^ 8u) - 8);
        d1 += d2;
        word += d1;
        x0x_tanh_raw[SEED_WORDS + i] = (fm_bits_t){.u = word}.f;
    }
}
#endif

X0X_COLD void drum909_init(drum909_t *d)
{
#if DNBOX_DIAG_D9_TANH_RAM
    d9_init_tanh();
#endif
#if X0X_D9_IMA_PRECOMPUTE
    d9_init_ima_transitions();
#endif
    uint8_t *p = (uint8_t *)d;
    for (unsigned i = 0; i < sizeof(*d); ++i)
        p[i] = 0;
    for (int v = 0; v < DR_NUM; ++v)
        d->pan_l[v] = d->pan_r[v] = d->pan_lc[v] = d->pan_rc[v] = 1.0f;   /* centre */
    d->noise = 0xC0FFEEu;
    d->nz_pos = DR_NZ_HIST;

    for (int i = 0; i < 5; ++i) {
        d9_bt_t *b = &d->bt[i];
        b->drive = 2.0f; b->level = 0.8f; b->click_tone = 3000.0f;
        switch (i) {
        case 0:
            b->tune = 13.0f; b->sweep_depth = 0.0f; b->pitch_mod = 1.0f;
            b->decay = 1380.0f; b->amp_hold = 40.0f;
            b->attack = 0.10f; b->click_tone = 2500.0f;
            b->drive = 0.2f; b->level = 1.0f;
            break;
        case 1:
            b->tune = 205.0f; b->tune2 = 325.0f; b->osc2_mix = 0.40f;
            b->sweep_depth = 1.045f; b->sweep_time = 30.0f;
            b->decay = 340.0f; b->attack = 0.15f;
            b->snappy = 0.5f; b->noise_decay = 1200.0f; b->noise_hp = 1000.0f;
            b->drive = 1.8f; b->level = 0.62f;
            break;
        case 2:
            b->tune = 68.0f; b->sweep_depth = 1.12f; b->sweep_time = 200.0f;
            b->decay = 1700.0f; b->attack = 0.18f; b->level = 0.55f;
            break;
        case 3:
            b->tune = 102.0f; b->sweep_depth = 1.12f; b->sweep_time = 180.0f;
            b->decay = 1050.0f; b->attack = 0.18f; b->level = 0.55f;
            break;
        default:
            b->tune = 132.0f; b->sweep_depth = 1.12f; b->sweep_time = 160.0f;
            b->decay = 1100.0f; b->attack = 0.18f; b->level = 0.55f;
            break;
        }
        d9_bt_init(b);
    }
    for (int i = 0; i < 3; ++i) {
        d9_tom_t *t = &d->tom[i];
        for (int j = 0; j < 3; ++j)
            d9_env_set(&t->env[j], 0.0f);
        d9_env_set(&t->pitch, 100.0f);
        d9_env_set(&t->noise_env, 0.0f);
        d9_biquad_set(&t->noise_bp, D9_BP, 1200.0f, 1.2f);
        d9_biquad_set(&t->dc_block, D9_HP, 20.0f, 0.7071f);
    }

    d9_rim_t *r = &d->rim;
    r->tune = 210.0f; r->tune2 = 480.0f; r->res = 10.0f;
    r->decay = 200.0f; r->noise_mix = 0.35f;
    r->drive = 1.4f; r->dist_type = 0; r->level = 1.1f;
    d9_biquad_set(&r->bp1, D9_BP, r->tune, r->res);
    d9_biquad_set(&r->bp2, D9_BP, r->tune2, r->res * 1.1f);
    d9_biquad_set(&r->hp, D9_HP, 120.0f, 0.7071f);
    d9_env_set(&r->amp, 0.0f);
    r->accent = 1.0f;
    d9_shape_prep(&r->shape, r->drive, r->dist_type);

    d9_clap_t *c = &d->clap;
    c->tune = 950.0f; c->res = 2.0f;
    c->spread = 12.0f; c->burst_decay = 50.0f;
    c->tail_decay = 345.0f; c->tail_level = 0.58f;
    c->drive = 1.6f; c->dist_type = 0; c->level = 1.3f;
    d9_biquad_set(&c->bp, D9_BP, c->tune, c->res);
    d9_biquad_set(&c->hp, D9_HP, 400.0f, 0.7071f);
    d9_env_set(&c->burst, 0.0f);
    d9_env_set(&c->tail, 0.0f);
    c->pulse_index = 4;
    c->accent = 1.0f;
    d9_shape_prep(&c->shape, c->drive, c->dist_type);

    /* CH OH CR RD (9W9 orders them ohh rc cr chh) */
    static const float vols[4] = { 0.95f, 0.85f, 0.5f, 0.45f };
    static const float decs[4] = { 110.0f, 450.0f, 1800.0f, 1800.0f };
    for (int i = 0; i < 4; ++i) {
        d9_smp_t *s = &d->smp[i];
        s->volume = vols[i];
        s->decay = decs[i];
        s->drive = 0.2f;
        s->dist_type = 0;
        s->pitch = 1.0f;
        d9_smp_rate(s);
        d9_env_set(&s->out, 0.0f);
        d9_shape_prep(&s->shape, s->drive, s->dist_type);
        if (i == 2) { s->adpcm = x0x_smp_crash; s->len = X0X_SMP_CRASH_LEN; }
        else if (i == 3) { s->adpcm = x0x_smp_ride; s->len = X0X_SMP_RIDE_LEN; }
        else { s->adpcm = x0x_smp_hh; s->len = X0X_SMP_HH_LEN; }
    }

    d->accent = 2.0f;
    d->vel_depth = 1.0f;

    for (int v = 0; v <= DR_KIT; ++v)
        for (int i = 0; i < d9_nspec[v]; ++i)
            d->pots[v][i] = d9_spec(v, i)->ui.def;
}

/* ===================================================================== */
/* Triggers (er99_engine_trigger and the voices' *_trigger)                */
/* ===================================================================== */
static void d9_bt_trigger(d9_bt_t *v, int bd, float accent)
{
    if (v->click_stale && v->mute > 0)
        v->click_warm = 1;
    v->click_stale = 0;
    v->ph = v->ph2 = D9_PH_QUARTER;
    d9_biquad_reset(&v->dc_block);
    if (bd) {
        const float tau = v->tune < 6.0f ? 6.0f : (v->tune > 32.0f ? 32.0f : v->tune);
        const float m = v->sweep_depth < 0.0f ? 0.0f : (v->sweep_depth > 1.0f ? 1.0f : v->sweep_depth);
        v->bd_base = d9_bd_base(v->pitch_mod);
        v->bd_df = D9_BD_DF_PER_MS * tau * (1.0f + 1.2f * m);
        v->bd_mult = d9_exp_small(-1.0f / (tau * D9_MS));
        v->bd_phold = (int32_t)(D9_BD_PHOLD_MS * D9_MS);
        d9_env_set(&v->pitch, v->bd_base);
    } else {
        d9_env_set(&v->pitch, v->tune * v->sweep_depth);
        d9_env_exp(&v->pitch, v->tune, v->sweep_time * D9_MS);
    }
    d9_env_set(&v->amp, 1.0f);
    v->amp_hold_left = (int32_t)(v->amp_hold * D9_MS);
    if (v->amp_hold_left <= 0)
        d9_env_exp(&v->amp, 0.00001f, v->decay * D9_MS);
    d9_env_set(&v->click_env, 1.0f);
    d9_env_exp(&v->click_env, 0.00001f, 3.0f * D9_MS);
    if (v->snappy > 0.0f) {
        d9_env_set(&v->noise_env, 1.0f);
        v->noise_hold = (int32_t)(24.0f * D9_MS);
        v->noise_gated = 0;
    }
    v->impulse = 2;
    v->out_gain = v->level * accent;
    const float longest = v->decay > v->noise_decay ? v->decay : v->noise_decay;
    v->mute = d9_ceil((longest + 20.0f) * D9_MS);
}

__attribute__((noinline)) static void d9_tom_trigger(d9_tom_t *t, const d9_bt_t *p, float accent)
{
    if (t->stick_stale && t->mute > 0)
        t->stick_warm = 1;
    t->stick_stale = 0;
    for (int i = 0; i < 3; ++i)
        t->ph[i] = D9_PH_QUARTER;
    d9_biquad_reset(&t->dc_block);
    d9_env_set(&t->pitch, p->tune * p->sweep_depth);
    d9_env_exp(&t->pitch, p->tune, p->sweep_time * D9_MS);
    const float d1 = p->decay;
    d9_env_set(&t->env[0], 1.0f);
    d9_env_exp(&t->env[0], 0.00001f, d1 * D9_MS);
    d9_env_set(&t->env[1], 0.55f);
    d9_env_exp(&t->env[1], 0.00001f, 110.0f * D9_MS);
    d9_env_set(&t->env[2], 0.45f);
    d9_env_exp(&t->env[2], 0.00001f, 70.0f * D9_MS);
    t->noise_level = p->attack;
    d9_env_set(&t->noise_env, 1.0f);
    d9_env_exp(&t->noise_env, 0.00001f, 8.0f * D9_MS);
    t->out_gain = p->level * accent;
    t->mute = d9_ceil((d1 + 60.0f) * D9_MS);
}

void drum909_trigger(drum909_t *d, int voice, float vel)
{
    if (voice < 0 || voice >= DR_NUM)
        return;
    if (!(vel >= 0.0f)) vel = 0.0f;
    if (vel > 1.0f) vel = 1.0f;
    const float vgain = d->accent * (1.0f - d->vel_depth * (1.0f - vel));

    switch (voice) {
    case DR_BD: {
        d9_bt_t *b = &d->bt[DR_BD];
        b->tune2 = 0.0f; b->osc2_mix = 0.0f;
        b->click_tone = 2500.0f;
        b->amp_hold = 40.0f;
        d9_bt_trigger(b, 1, vgain);
        break;
    }
    case DR_SD: {
        d9_bt_t *b = &d->bt[DR_SD];
        b->tune2 = b->tune * 1.585f;
        b->osc2_mix = 0.40f;
        b->sweep_depth = 1.045f;
        b->sweep_time = 30.0f;
        b->attack = 0.0f;                     /* (X0X: the body's decay is its DECAY pot, 9W9's 340 ms by default) */
        if (b->noise_hp < 990.0f || b->noise_hp > 1010.0f) {
            b->noise_hp = 1000.0f;
            d9_biquad_set(&b->noise_hpf, D9_HP, 1000.0f, 0.7071f);
        }
        d9_bt_trigger(b, 0, vgain);
        break;
    }
    case DR_LT: case DR_MT: case DR_HT:
        d9_tom_trigger(&d->tom[voice - DR_LT], &d->bt[voice], vgain);
        break;
    case DR_RS: {
        d9_rim_t *r = &d->rim;
        const float t2 = r->tune * 2.286f, q = 10.0f;
        if (r->tune2 != t2 || r->res != q) {
            r->tune2 = t2; r->res = q;
            d9_rim_retune(r);
        }
        r->noise_mix = 0.35f;
        r->decay = 200.0f;
        d9_env_set(&r->amp, 1.0f);
        d9_env_exp(&r->amp, 0.00001f, r->decay * D9_MS);
        r->impulse = 2;
        r->accent = vgain;
        r->mute = d9_ceil((r->decay + 20.0f) * D9_MS);
        break;
    }
    case DR_CP: {
        d9_clap_t *c = &d->clap;
        c->pulse_index = 0;
        c->next_pulse = 0.0f;
        d9_env_set(&c->tail, 0.0f);
        c->accent = vgain;
        c->mute = d9_ceil((c->tail_decay + c->spread * 4.0f + 40.0f) * D9_MS);
        break;
    }
    default: {
        d9_smp_t *s = &d->smp[voice - DR_CH];
        if (voice == DR_CH || voice == DR_OH) {
            /* one pair of cymbals: each choke the other with a 3 ms fade */
            d9_smp_t *o = &d->smp[voice == DR_CH ? DR_OH - DR_CH : 0];
            d9_env_exp(&o->out, 0.00001f, 3.0f * 0.001f * D9_SR);
            o->mute = d9_ceil(6.0f * 0.001f * D9_SR);
        }
        d9_env_set(&s->out, s->volume * vgain);
        d9_env_exp(&s->out, 0.00001f, s->decay * 0.001f * D9_SR);
        s->pos = 0;
        s->frac = 0;
        s->dk = 0;                                 /* decode again from the start */
        s->pred = s->idx = 0;
        s->h0 = s->h1 = 0;
        s->playing = 1;
        s->mute = d9_ceil(s->decay * 0.001f * D9_SR);
        break;
    }
    }
}

/* ===================================================================== */
/* Rendering                                                              */
/* ===================================================================== */
typedef struct {
    float *dry, *rev, *dly;   /* rev / dly are 0 when the voice's send is 0 */
    float srev, sdly;
    float *dry_r, pl, pr;     /* X0X stereo: dry_r 0 = mono (dry gets y as 9W9's) */
    float dpl, dpr;           /* the pans' glide per sample this block (0 settled) */
    float *y;                 /* the voice's samples this block, mixed after its loop (d9_emit_block) */
} d9_bus_t;

#if DNBOX_DIAG_D9_ENGINE_CENTER
/* Only the engine's stage-owned, cleared stereo buses may use one accumulator. */
static uint8_t d9_engine_center;
#endif

/* a voice's block into the buses, after its sample loop: per sample the same products and
 * sums as one call a sample did (each bus element gets this voice's one addition, the voices
 * in the same order), the bus tests once a block instead of per sample */
__attribute__((noinline)) static void d9_emit_block(const d9_bus_t *b, int m)
{
    const float *y = b->y;
    float *dry = b->dry;
    if (!dry) return;                 /* runtime solo suppresses the voice, including an already-playing tail */
    if (b->dry_r) {
        float *dry_r = b->dry_r;
        const float pl = b->pl, pr = b->pr, dpl = b->dpl, dpr = b->dpr;
#if DNBOX_DIAG_D9_ENGINE_CENTER
        if (d9_engine_center) {
            for (int i = 0; i < m; ++i)
                dry[i] = D9_ACCUMULATE(dry[i], y[i], pl);
        } else
#endif
        if (dpl == 0.0f && dpr == 0.0f) {
            for (int i = 0; i < m; ++i) {
                dry[i] = D9_ACCUMULATE(dry[i], y[i], pl);
                dry_r[i] = D9_ACCUMULATE(dry_r[i], y[i], pr);
            }
        } else {
            for (int i = 0; i < m; ++i) {
                dry[i] = D9_ACCUMULATE(dry[i], y[i], D9_ACCUMULATE(pl, dpl, (float)i));
                dry_r[i] = D9_ACCUMULATE(dry_r[i], y[i], D9_ACCUMULATE(pr, dpr, (float)i));
            }
        }
    } else
        for (int i = 0; i < m; ++i)
            dry[i] += y[i];
    if (b->rev) { float *rev = b->rev; const float k = b->srev; for (int i = 0; i < m; ++i) rev[i] = D9_ACCUMULATE(rev[i], y[i], k); }
    if (b->dly) { float *dly = b->dly; const float k = b->sdly; for (int i = 0; i < m; ++i) dly[i] = D9_ACCUMULATE(dly[i], y[i], k); }
}

/* A filter on the shared noise that a voice stopped running (its envelope had
 * run out) is brought back to the state 9W9's would have, by running it over
 * the noise it missed. Both filters forget fast (the click LP's poles are at
 * r = 0.78, the stick BP's at 0.93: r^DR_NZ_HIST < 2e-8), so the last
 * DR_NZ_HIST samples are all that matter. `end` points one past the last
 * sample the filter should have seen; the DR_NZ_HIST before it are readable. */
__attribute__((noinline)) static void d9_warm(d9_biquad_t *f, const float *end)
{
    d9_biquad_reset(f);
    for (int i = -DR_NZ_HIST; i < 0; ++i)
        d9_biquad_tick(f, end[i]);
}

/* Kick (er99_bt_render with the stock sweep, one shell) */
static void d9_render_bd(d9_bt_t *v, const float *nz, const d9_bus_t *bus, int n)
{
    const int m = n < v->mute ? n : v->mute;
    v->mute -= m;
    d9_env_anchor(&v->amp);
    d9_env_anchor(&v->click_env);
    const float attack = v->attack;
    if (v->click_warm) {                 /* retriggered while its click filter was skipped */
        d9_warm(&v->click_lp, nz);
        v->click_warm = 0;
    }
    const uint32_t hold_inc = v->bd_phold > 0 && m > 0 ? d9_inc(v->bd_base + v->bd_df) : 0;
    for (int i = 0; i < m; ++i) {
        uint32_t inc;
        if (v->bd_phold > 0) { inc = hold_inc; --v->bd_phold; }
        else { inc = d9_inc(v->bd_base + v->bd_df); v->bd_df *= v->bd_mult; }
        if (v->amp_hold_left > 0 && --v->amp_hold_left == 0)
            d9_env_exp(&v->amp, 0.00001f, v->decay * 0.001f * D9_SR);
        const float amp = d9_env_tick(&v->amp);

        v->ph += inc;
        float o = d9_diode16(d9_tri(v->ph));
        o = D9_ACCUMULATE(o, 0.05f * o, o);
        o = d9_biquad_tick(&v->dc_block, o);
        const float body = d9_shape_v(&v->shape, o, v->crush_st) * amp;

        /* the beater click; once its 3 ms envelope has run out it sits at -100 dB
         * for the rest of the note, and is skipped */
        float click = 0.0f;
        if (v->impulse > 0 || v->click_env.left) {
            if (v->impulse > 0) { click += 1.0f; v->impulse--; }
            click += d9_biquad_tick(&v->click_lp, nz[i]);
            click *= d9_env_tick(&v->click_env) * attack;
        }
        bus->y[i] = (body + click) * v->out_gain;
    }
    d9_emit_block(bus, m);
    if (!(v->impulse > 0 || v->click_env.left))
        v->click_stale = 1;
    if (v->click_stale && v->mute == 0) {  /* note over: freeze where 9W9's froze */
        d9_warm(&v->click_lp, nz + m);
        v->click_stale = 0;
    }
}

#if DNBOX_DIAG_D9_STEADY_SYNTH
volatile uint32_t d9_steady_snare_frames, d9_steady_tom_frames;

/* With an anchored amplitude ramp crossing no boundary, each tick returns
 * the old product and advances exactly once. The authoritative envelope
 * state can be written after the last output. */
/* One oscillator remains after the two upper partials and the stick expire. */
static void d9_tom_steady(d9_tom_t *t, const d9_shape_t *shape, float *restrict y, int m)
{
    const float f = t->pitch.v, r = t->env[0].r;
    const uint32_t inc = d9_inc(f);
    const float k = shape->k, g = shape->g, out_gain = t->out_gain;
    const float b0 = t->dc_block.b0, b1 = t->dc_block.b1, b2 = t->dc_block.b2;
    const float a1 = t->dc_block.a1, a2 = t->dc_block.a2;
    float x1 = t->dc_block.x1, x2 = t->dc_block.x2;
    float y1 = t->dc_block.y1, y2 = t->dc_block.y2;
    uint32_t ph = t->ph[0];
    float amp = t->env[0].v, cur = amp;
    for (int i = 0; i < m; ++i) {
        cur = amp;
        amp *= r;
        ph += inc;
        float o = fm_mac_add(0.0f, d9_diode20_phase(ph), cur);
        o *= 0.55f;
        const float in = d9_tanh_inline(k * (o + 0.0f)) * g;
        float out = fm_mac_add(b0 * in, b1, x1);
        out = fm_mac_add(out, b2, x2);
        out = fm_mac_sub(out, a1, y1);
        out = fm_mac_sub(out, a2, y2);
        x2 = x1;
        x1 = in;
        y2 = y1;
        y1 = out;
        y[i] = out * out_gain;
    }
    t->ph[0] = ph;
    t->pitch.cur = f;
    t->env[0].cur = cur;
    t->env[0].v = amp;
    t->env[0].left -= m;
    t->dc_block.x1 = x1;
    t->dc_block.x2 = x2;
    t->dc_block.y1 = y1;
    t->dc_block.y2 = y2;
    d9_steady_tom_frames += m;
}
#endif

#if DNBOX_DIAG_D9_TOM_TRIPLE
/* The stick and shell only meet at their sample-wise sum. Preserve its
 * filtered prefix so both shell paths can use the same stick render. */
D9_NOINLINE void d9_tom_stick(d9_tom_t *restrict t, const float *restrict nz,
                             float *restrict output, int m, float gain)
{
    const int left = t->noise_env.left;
    const int end = left > 0 && left < m ? left : m;
    int i = 0;
    for (; i < end; ++i)
        output[i] = d9_biquad_tick(&t->noise_bp, nz[i]) * d9_env_tick(&t->noise_env) * gain;
    for (; i < m; ++i)
        output[i] = 0.0f;
}

#if DNBOX_DIAG_D9_TOM_TRIPLE_TILE
typedef struct {
    d9_biquad_t dc;
    float k, g, gain;
    int has_stick;
} d9_tom_tile_filter_t;

#if DNBOX_DIAG_D9_TOM_PARTIAL_TILE
typedef struct {
    float amp, cur;
    uint32_t phase;
} d9_tom_partial_state_t;

D9_NOINLINE void d9_tom_seed_partial(float *restrict mixes, int n, float fr, float ar,
                                    d9_tom_partial_state_t *restrict state,
                                    float *restrict pitch)
{
    float f = pitch[0], fc = pitch[1], amp = state->amp, cur = state->cur;
    uint32_t phase = state->phase;
    for (int i = 0; i < n; ++i) {
        fc = f;
        f *= fr;
        cur = amp;
        amp *= ar;
        phase += d9_inc(fc);
        mixes[i] = D9_ACCUMULATE(0.0f, d9_diode20_phase(phase), cur);
    }
    *state = (d9_tom_partial_state_t){amp, cur, phase};
    pitch[0] = f;
    pitch[1] = fc;
}

D9_NOINLINE void d9_tom_add_partial(float *restrict mixes, int n, float f, float fr,
                                   float ar, float ratio, d9_tom_partial_state_t *restrict state)
{
    float amp = state->amp, cur = state->cur;
    uint32_t phase = state->phase;
    for (int i = 0; i < n; ++i) {
        const float fc = f;
        f *= fr;
        cur = amp;
        amp *= ar;
        phase += d9_inc(fc * ratio);
        mixes[i] = D9_ACCUMULATE(mixes[i], d9_diode20_phase(phase), cur);
    }
    *state = (d9_tom_partial_state_t){amp, cur, phase};
}
#endif

/* The oscillator and filter recurrences are independent until the mix
 * enters this stage. A small tile keeps their working sets separate. */
D9_NOINLINE void d9_tom_finish_tile(float *restrict output, const float *restrict mixes,
                                  int n, d9_tom_tile_filter_t *restrict filter)
{
    const float k = filter->k, g = filter->g, gain = filter->gain;
    const int has_stick = filter->has_stick;
    for (int i = 0; i < n; ++i) {
        const float stick = has_stick ? output[i] : 0.0f;
        const float shaped = d9_tanh_inline(k * (mixes[i] * 0.55f + stick)) * g;
        output[i] = d9_biquad_tick(&filter->dc, shaped) * gain;
    }
}
#endif

/* The caller admits only uninterrupted anchored ramps. Retain the original
 * sample graph while keeping its four active ramps in local state. */
D9_NOINLINE void d9_tom_sweep_three(d9_tom_t *restrict t, const d9_shape_t *restrict shape,
                                    float *restrict output, int m, int has_stick)
{
    float f = t->pitch.v, amp0 = t->env[0].v, amp1 = t->env[1].v, amp2 = t->env[2].v;
    const float fr = t->pitch.r, r0 = t->env[0].r, r1 = t->env[1].r, r2 = t->env[2].r;
    float fc = f, cur0 = amp0, cur1 = amp1, cur2 = amp2;
    uint32_t ph0 = t->ph[0], ph1 = t->ph[1], ph2 = t->ph[2];
#if DNBOX_DIAG_D9_TOM_TRIPLE_TILE
    enum { TILE_FRAMES = 16 };
    float mixes[TILE_FRAMES];
    d9_tom_tile_filter_t filter = {
        .dc = t->dc_block, .k = shape->k, .g = shape->g,
        .gain = t->out_gain, .has_stick = has_stick,
    };
#if DNBOX_DIAG_D9_TOM_PARTIAL_TILE
    float pitch[2] = {f, fc};
    d9_tom_partial_state_t partials[3] = {
        {amp0, cur0, ph0}, {amp1, cur1, ph1}, {amp2, cur2, ph2},
    };
#endif
    for (int offset = 0; offset < m; offset += TILE_FRAMES) {
        const int count = m - offset < TILE_FRAMES ? m - offset : TILE_FRAMES;
#else
    d9_biquad_t dc = t->dc_block;
    const float k = shape->k, g = shape->g, gain = t->out_gain;
    {
        const int count = m;
#endif
#if DNBOX_DIAG_D9_TOM_TRIPLE_TILE && DNBOX_DIAG_D9_TOM_PARTIAL_TILE
        /* Regenerate identical frequencies from the tile's initial pitch.
         * Each private sample keeps the original sequence of three sums. */
        const float start = pitch[0];
        d9_tom_seed_partial(mixes, count, fr, r0, &partials[0], pitch);
        d9_tom_add_partial(mixes, count, start, fr, r1, 1.50f, &partials[1]);
        d9_tom_add_partial(mixes, count, start, fr, r2, 2.75f, &partials[2]);
#else
        for (int i = 0; i < count; ++i) {
            fc = f;
            f *= fr;
            cur0 = amp0;
            amp0 *= r0;
            ph0 += d9_inc(fc);
            float mix = D9_ACCUMULATE(0.0f, d9_diode20_phase(ph0), cur0);
            cur1 = amp1;
            amp1 *= r1;
            ph1 += d9_inc(fc * 1.50f);
            mix = D9_ACCUMULATE(mix, d9_diode20_phase(ph1), cur1);
            cur2 = amp2;
            amp2 *= r2;
            ph2 += d9_inc(fc * 2.75f);
            mix = D9_ACCUMULATE(mix, d9_diode20_phase(ph2), cur2);
#if DNBOX_DIAG_D9_TOM_TRIPLE_TILE
            mixes[i] = mix;
#else
            const float stick = has_stick ? output[i] : 0.0f;
            const float shaped = d9_tanh_inline(k * (mix * 0.55f + stick)) * g;
            output[i] = d9_biquad_tick(&dc, shaped) * gain;
#endif
        }
#endif
#if DNBOX_DIAG_D9_TOM_TRIPLE_TILE
        d9_tom_finish_tile(output + offset, mixes, count, &filter);
#endif
    }
#if DNBOX_DIAG_D9_TOM_TRIPLE_TILE && DNBOX_DIAG_D9_TOM_PARTIAL_TILE
    f = pitch[0];
    fc = pitch[1];
    amp0 = partials[0].amp; cur0 = partials[0].cur; ph0 = partials[0].phase;
    amp1 = partials[1].amp; cur1 = partials[1].cur; ph1 = partials[1].phase;
    amp2 = partials[2].amp; cur2 = partials[2].cur; ph2 = partials[2].phase;
#endif
#if DNBOX_DIAG_D9_TOM_TRIPLE_TILE
    const d9_biquad_t dc = filter.dc;
    /* Use the same independently observable writes as the original span. */
    volatile d9_tom_t *const state = t;
#else
    d9_tom_t *const state = t;
#endif
    state->pitch.cur = fc;
    state->pitch.v = f;
    state->pitch.left -= m;
    state->env[0].cur = cur0;
    state->env[0].v = amp0;
    state->env[0].left -= m;
    state->ph[0] = ph0;
    state->env[1].cur = cur1;
    state->env[1].v = amp1;
    state->env[1].left -= m;
    state->ph[1] = ph1;
    state->env[2].cur = cur2;
    state->env[2].v = amp2;
    state->env[2].left -= m;
    state->ph[2] = ph2;
    state->dc_block.x1 = dc.x1;
    state->dc_block.x2 = dc.x2;
    state->dc_block.y1 = dc.y1;
    state->dc_block.y2 = dc.y2;
}
#endif

/* Snare (er99_bt_render, two shells + ENV4 noise). Its click path is pinned
 * off (attack 0 at every trigger), so it is not computed: 0 either way. */
#if DNBOX_DIAG_D9_SD_OUTLINE
D9_NOINLINE
#else
static
#endif
void d9_render_sd(d9_bt_t *v, const float *nz, const d9_bus_t *bus, int n)
{
    const int m = n < v->mute ? n : v->mute;
    v->mute -= m;
    d9_env_anchor(&v->pitch);
    d9_env_anchor(&v->amp);
    d9_env_anchor(&v->noise_env);
    const float ratio = v->tune > 1.0f ? v->tune2 / v->tune : 1.0f;
    const float mix2 = v->osc2_mix, inv_mix = 1.0f / (1.0f + v->osc2_mix);
#if DNBOX_DIAG_D9_STEADY_SYNTH
    const int pitch_ramping = v->pitch.left != 0;
    uint32_t inc1 = 0, inc2 = 0;
    if (m > 0 && !pitch_ramping) {
        v->pitch.cur = v->pitch.v;
        inc1 = d9_inc(v->pitch.v);
        inc2 = d9_inc(v->pitch.v * ratio);
        d9_steady_snare_frames += m;
    }
#endif
    for (int i = 0; i < m; ++i) {
#if DNBOX_DIAG_D9_STEADY_SYNTH
        if (pitch_ramping) {
            const float f = d9_env_tick(&v->pitch);
            inc1 = d9_inc(f);
            inc2 = d9_inc(f * ratio);
        }
#else
        const float f = d9_env_tick(&v->pitch);
#endif
        float amp = d9_env_tick(&v->amp);
#if DNBOX_DIAG_D9_SD_STAGE_ORDER
        /* Retire the envelope stage before scheduling the two shell phases. */
        amp = fm_stage_fence(amp);
#endif
        amp = d9_vca(amp);

#if DNBOX_DIAG_D9_STEADY_SYNTH
        v->ph += inc1;
        v->ph2 += inc2;
#else
        v->ph += d9_inc(f);
        v->ph2 += d9_inc(f * ratio);
#endif
        float o = d9_diode20_phase(v->ph);
        o = D9_ACCUMULATE(o, d9_diode20_phase(v->ph2), mix2);
        o *= inv_mix;
        float y = d9_shape_v(&v->shape, o, v->crush_st) * amp;

        if (v->snappy > 0.0f && !v->noise_gated) {
            if (v->noise_hold > 0 && --v->noise_hold == 0)
                d9_env_exp(&v->noise_env, 0.00001f,
                           (v->noise_decay > 0.0f ? v->noise_decay : 120.0f) * 0.7f * 0.001f * D9_SR);
            float env = d9_env_tick(&v->noise_env);
            if (v->noise_hold <= 0) {
                env = d9_vca(env);
                if (env <= 0.0f)
                    v->noise_gated = 1;
            }
            y += d9_biquad_tick(&v->noise_lpf, d9_biquad_tick(&v->noise_hpf, nz[i])) * env * v->snappy
               * D9_SNAPPY_MIX;
        }
        bus->y[i] = y * v->out_gain;
    }
    d9_emit_block(bus, m);
}

/* Toms (er99_tom909_render): three VCOs on their own envelopes + stick noise.
 * The two upper partials and the stick are attack features (110 / 70 / 8 ms);
 * once their envelopes have run out (-100 dB) they are skipped. */
static void d9_render_tom(d9_tom_t *t, const d9_bt_t *p, const float *nz, const d9_bus_t *bus, int n)
{
    const int m = n < t->mute ? n : t->mute;
    t->mute -= m;
    d9_env_anchor(&t->pitch);
    d9_env_anchor(&t->env[0]);
    d9_env_anchor(&t->env[1]);
    d9_env_anchor(&t->env[2]);
    d9_env_anchor(&t->noise_env);
    const float stick_g = t->noise_level * 1.5f;
    if (t->stick_warm) {
        d9_warm(&t->noise_bp, nz);
        t->stick_warm = 0;
    }
#if DNBOX_DIAG_D9_TOM_TRIPLE
    const int has_stick = t->noise_env.left != 0;
    if (has_stick)
        d9_tom_stick(t, nz, bus->y, m, stick_g);
#endif
#if DNBOX_DIAG_D9_STEADY_SYNTH
    if (m > 0 && !t->pitch.left && t->env[0].left > m && !t->env[1].left &&
        !t->env[2].left &&
#if DNBOX_DIAG_D9_TOM_TRIPLE
        !has_stick &&
#else
        !t->noise_env.left &&
#endif
        p->shape.type == 0)
        d9_tom_steady(t, &p->shape, bus->y, m);
    else
#endif
#if DNBOX_DIAG_D9_TOM_TRIPLE
    if (m >= 16 && t->pitch.left > m &&
        p->shape.type == 0 && t->env[0].left > m &&
        t->env[1].left > m && t->env[2].left > m)
        d9_tom_sweep_three(t, &p->shape, bus->y, m, has_stick);
    else
#endif
    for (int i = 0; i < m; ++i) {
        const float f = d9_env_tick(&t->pitch);
        float o = 0.0f;
        t->ph[0] += d9_inc(f);
        o = D9_ACCUMULATE(o, d9_diode20_phase(t->ph[0]), d9_env_tick(&t->env[0]));
        if (t->env[1].left) {
            t->ph[1] += d9_inc(f * 1.50f);
            o = D9_ACCUMULATE(o, d9_diode20_phase(t->ph[1]), d9_env_tick(&t->env[1]));
        }
        if (t->env[2].left) {
            t->ph[2] += d9_inc(f * 2.75f);
            o = D9_ACCUMULATE(o, d9_diode20_phase(t->ph[2]), d9_env_tick(&t->env[2]));
        }
        o *= 0.55f;
#if DNBOX_DIAG_D9_TOM_TRIPLE
        const float stick = has_stick ? bus->y[i] : 0.0f;
#else
        float stick = 0.0f;
        if (t->noise_env.left)
            stick = d9_biquad_tick(&t->noise_bp, nz[i]) * d9_env_tick(&t->noise_env) * stick_g;
#endif
        float y = d9_shape_v(&p->shape, o + stick, t->crush_st);
        y = d9_biquad_tick(&t->dc_block, y);
        bus->y[i] = y * t->out_gain;
    }
    d9_emit_block(bus, m);
    if (!t->noise_env.left)
        t->stick_stale = 1;
    if (t->stick_stale && t->mute == 0) {
        d9_warm(&t->noise_bp, nz + m);
        t->stick_stale = 0;
    }
}

static inline __attribute__((always_inline)) float d9_rim_ring(d9_biquad_t *f)
{
    const float y = D9_SUBTRACT(D9_SUBTRACT(0.0f, f->a1, f->y1), f->a2, f->y2);
    f->y2 = f->y1; f->y1 = y;
    return y;
}

/* Rim shot (er99_rim909_render) */
static void d9_render_rim(d9_rim_t *v, const float *nz, const d9_bus_t *bus, int n)
{
    const int m = n < v->mute ? n : v->mute;
    v->mute -= m;
    d9_env_anchor(&v->amp);
    const float g = v->level, accent = v->accent, noise_mix = v->noise_mix;
    const d9_shape_t shape = v->shape;
    const int warm = v->impulse < m - 2 ? v->impulse + 2 : m;
    int i = 0;
    for (; i < warm; ++i) {
        float exc = 0.0f;
        if (v->impulse > 0) {
            exc += D9_ACCUMULATE(1.0f, nz[i], noise_mix);
            v->impulse--;
        }
        const float a = d9_env_tick(&v->amp);
        float y = d9_biquad_tick(&v->bp1, exc) * 60.0f + d9_biquad_tick(&v->bp2, exc) * 32.0f;
        y = d9_shape_v(&shape, y * a, v->crush_st);
        y = d9_biquad_tick(&v->hp, y);
        bus->y[i] = y * g * accent;
    }
    for (; i < m; ++i) {
        const float a = d9_env_tick(&v->amp);
        float y = d9_rim_ring(&v->bp1) * 60.0f + d9_rim_ring(&v->bp2) * 32.0f;
        y = d9_shape_v(&shape, y * a, v->crush_st);
        y = d9_biquad_tick(&v->hp, y);
        bus->y[i] = y * g * accent;
    }
    d9_emit_block(bus, m);
}

/* Hand clap (er99_clap909_render) */
__attribute__((noinline)) static void d9_render_clap(d9_clap_t *v, const float *nz, const d9_bus_t *bus, int n)
{
    static const float amp[4] = { 1.22f, 1.35f, 1.68f, 1.0f };
    const int m = n < v->mute ? n : v->mute;
    v->mute -= m;
    d9_env_anchor(&v->burst);
    d9_env_anchor(&v->tail);
    const float g = v->level, accent = v->accent;
    const float burst_samples = v->burst_decay * D9_MS, tail_samples = v->tail_decay * D9_MS;
    const float spread_samples = v->spread * D9_MS, tail_level = v->tail_level;
    const d9_shape_t shape = v->shape;
    for (int i = 0; i < m; ++i) {
        if (v->pulse_index < 4) {
            if (v->next_pulse <= 0.0f) {
                d9_env_set(&v->burst, amp[v->pulse_index]);
                d9_env_exp(&v->burst, 0.00001f, burst_samples);
                if (v->pulse_index == 3) {
                    d9_env_set(&v->tail, tail_level);
                    d9_env_exp(&v->tail, 0.00001f, tail_samples);
                }
                v->pulse_index++;
                v->next_pulse = spread_samples;
            }
            v->next_pulse -= 1.0f;
        }
        const float env = d9_env_tick(&v->burst) + d9_env_tick(&v->tail);
        float y = d9_biquad_tick(&v->bp, nz[i]) * env;
        y = d9_shape_v(&shape, y, v->crush_st);
        y = d9_biquad_tick(&v->hp, y);
        bus->y[i] = y * g * accent;
    }
    d9_emit_block(bus, m);
}

/* Hats, ride, crash (render_sampler) */
static void d9_render_smp(d9_smp_t *s, const d9_bus_t *bus, int n)
{
    if (!s->playing)
        return;
    const int m = n < s->mute ? n : s->mute;
    s->mute -= m;
    d9_env_anchor(&s->out);
    const int drive = s->drive > 0.25f;
    const float pre = 1.0f + s->drive * 0.5f;
    const uint8_t *adpcm = s->adpcm;
    const uint32_t len = s->len;
    uint32_t pos = s->pos, frac = s->frac, dk = s->dk;
    int32_t pred = s->pred, idx = s->idx, h0 = s->h0, h1 = s->h1;
    const uint32_t inc = s->inc, incf = s->incf;
    /* Decode forward to sample pos+1 (to the last sample at the end): the same
     * values as a fully decoded buffer. pos only goes up, so each sample is
     * decoded once (up to 4 a sample at pitch x4). Drive and the shape type
     * are constant for the block. */
#define D9_SMP_CORE \
        float v = 0.0f; \
        if (pos < len) { \
            const uint32_t need = pos + 2 < len ? pos + 2 : len; \
            while (dk < need) { \
                h0 = h1; \
                h1 = d9_ima_decode(adpcm, dk++, &pred, &idx); \
            } \
            const int last = pos + 1 >= len; \
            const float a = (float)(last ? h1 : h0) * (1.0f / 32768.0f); \
            const float b = last ? 0.0f : (float)h1 * (1.0f / 32768.0f); \
            const float fr = (float)frac * (1.0f / 4294967296.0f); \
            v = D9_ACCUMULATE(a, b - a, fr); \
            const uint32_t f2 = frac + incf; \
            pos += inc + (f2 < frac); \
            frac = f2; \
        } \
        v *= d9_env_tick(&s->out);
#if DNBOX_DIAG_D9_SAMPLE_SHAPE_SPLIT
    /* Diode shaping has no mutable state. Decode into the private voice
     * buffer first, then shape the same samples before publishing the cursor. */
    if (!drive || s->shape.type == 0) {
        float *const output = bus->y;
#if DNBOX_DIAG_D9_SAMPLE_STEP1
#if DNBOX_DIAG_D9_SAMPLE_CARRY_RUNS
        /* At a one-sample integer rate the fractional carry is the only way
         * to advance by two. With enough source frames, the next predictor
         * is always needed and at most one preceding nibble is missing. */
        if (m > 0 && inc == 1u && pos < len && (uint32_t)m <= (len - pos) / 2u &&
                dk - pos <= 1u && s->out.left > m) {
            /* Count consecutive source frames through the carry frame.
             * Its output still uses the current phase, and only the next
             * frame needs the extra nibble. */
            unsigned ahead = dk - pos;
            volatile d9_env_t *const env = &s->out;
            int i = 0;
            while (i < m) {
                const uint32_t remaining = (uint32_t)(m - i);
                const uint32_t before_wrap = incf
                    ? (UINT32_MAX - frac) / incf : UINT32_MAX;
                const uint32_t carry = before_wrap < remaining;
                const uint32_t count = carry ? before_wrap + 1u : remaining;
                if (!ahead)
                    h1 = d9_ima_decode(adpcm, pos, &pred, &idx);
                uint32_t next = pos + 1u;
                const int until = i + (int)count;
                while (i < until) {
                    h0 = h1;
                    h1 = d9_ima_decode(adpcm, next++, &pred, &idx);
                    const float a = (float)h0 * (1.0f / 32768.0f);
                    const float b = (float)h1 * (1.0f / 32768.0f);
                    const float fr = (float)frac * (1.0f / 4294967296.0f);
                    float v = D9_ACCUMULATE(a, b - a, fr);
                    frac += incf;
                    const float amplitude = env->v;
                    env->cur = amplitude;
                    env->left -= 1;
                    env->v = amplitude * s->out.r;
                    v *= amplitude;
                    output[i++] = v;
                }
                pos += count + carry;
                ahead = 1u - carry;
            }
            dk = pos + ahead;
#else
        /* At a one-sample integer rate the fractional carry is the only way
         * to advance by two. With enough source frames, the next predictor
         * is always needed and at most one preceding nibble is missing. */
        if (m > 0 && inc == 1u && pos < len && (uint32_t)m <= (len - pos) / 2u &&
                dk - pos <= 1u) {
            unsigned ahead = dk - pos;
            for (int i = 0; i < m; ++i) {
                if (!ahead)
                    h1 = d9_ima_decode(adpcm, pos, &pred, &idx);
                h0 = h1;
                h1 = d9_ima_decode(adpcm, pos + 1u, &pred, &idx);
                const float a = (float)h0 * (1.0f / 32768.0f);
                const float b = (float)h1 * (1.0f / 32768.0f);
                const float fr = (float)frac * (1.0f / 4294967296.0f);
                float v = D9_ACCUMULATE(a, b - a, fr);
                const uint32_t f2 = frac + incf;
                const unsigned carry = f2 < frac;
                pos += 1u + carry;
                ahead = 1u - carry;
                frac = f2;
                v *= d9_env_tick(&s->out);
                output[i] = v;
            }
            dk = pos + ahead;
#endif
        } else
#endif
        for (int i = 0; i < m; ++i) { D9_SMP_CORE; output[i] = v; }
        if (drive) {
            const float k = s->shape.k, g = s->shape.g;
            for (int i = 0; i < m; ++i)
                output[i] = d9_tanh_inline(k * (output[i] * pre)) * g;
        }
    } else
#else
    if (!drive) {
        for (int i = 0; i < m; ++i) { D9_SMP_CORE; bus->y[i] = v; }
    } else if (s->shape.type == 0) {
        const float k = s->shape.k, g = s->shape.g;
        for (int i = 0; i < m; ++i) {
            D9_SMP_CORE;
            v = d9_tanh_inline(k * (v * pre)) * g;
            bus->y[i] = v;
        }
    } else
#endif
    {
        for (int i = 0; i < m; ++i) {
            D9_SMP_CORE;
            v = d9_shape_other(&s->shape, v * pre, s->crush_st);
            bus->y[i] = v;
        }
    }
#if DNBOX_DIAG_D9_SAMPLE_SHAPE_SPLIT
    /* Keep the individual PCM cursor writes visible to peer takeover. */
    volatile d9_smp_t *const state = s;
#else
    d9_smp_t *const state = s;
#endif
    state->pos = pos;
    state->frac = frac;
    state->dk = dk;
    state->pred = pred;
    state->idx = idx;
    state->h0 = h0;
    state->h1 = h1;
#undef D9_SMP_CORE
    d9_emit_block(bus, m);
}

static float *d9_dry_r;         /* the render in progress: its right side (0: mono) */
static float d9_pl0[DR_NUM], d9_pr0[DR_NUM];   /* each voice's pan where this block starts */
__attribute__((noinline)) static void d9_bus(d9_bus_t *b, drum909_t *d, int voice, float *dry, float *rev, float *dly,
                          uint16_t audible_tracks)
{
    b->dry = audible_tracks & (1u << voice) ? dry : 0;
    b->dry_r = d9_dry_r;
    b->pl = d9_pl0[voice];                         /* the pan glides from here over this block */
    b->pr = d9_pr0[voice];
    b->dpl = d->pan_dl[voice];
    b->dpr = d->pan_dr[voice];
    if (b->dpl == 0.0f && b->dpr == 0.0f) {
        b->pl += b->dpl * 0.0f;
        b->pr += b->dpr * 0.0f;
    }
    b->srev = d->send_rev[voice];
    b->sdly = d->send_dly[voice];
    b->rev = b->srev != 0.0f ? rev : 0;
    b->dly = b->sdly != 0.0f ? dly : 0;
}

/* Identical noise/history transition for an active or silent span. */
static float *d9_noise_span(drum909_t *d, int n)
{
    /* the shared noise, written on after the previous block so nz[-DR_NZ_HIST
     * .. -1] is the noise before this block; the tail is moved to the front
     * only when the buffer runs out (every other 256-frame block) */
    if (d->nz_pos + n > DR_NZ_BUF) {
        for (int i = 0; i < DR_NZ_HIST; ++i)
            d->nz_buf[i] = d->nz_buf[d->nz_pos - DR_NZ_HIST + i];
        d->nz_pos = DR_NZ_HIST;
    }
    float *const nz = d->nz_buf + d->nz_pos;
    d->nz_pos += n;
    for (int i = 0; i < n; ++i)
        nz[i] = d9_noise(&d->noise);
    return nz;
}

void drum909_advance_noise(drum909_t *d, int n)
{
    if (n > 256) n = 256;
    if (n > 0) (void)d9_noise_span(d, n);
}

static void d9_render(drum909_t *d, float *dry, float *rev, float *dly, int n, uint16_t audible_tracks)
{
    d9_bus_t bus;
    float y[256];
    bus.y = y;
    if (n > 256)
        n = 256;
    float *const nz = d9_noise_span(d, n);

    /* 9W9's summing order: BD SD LT MT HT RS CP OH RD CR CH */
    if (d->bt[DR_BD].mute > 0) {
        d9_bus(&bus, d, DR_BD, dry, rev, dly, audible_tracks);
        d9_render_bd(&d->bt[DR_BD], nz, &bus, n);
    }
    if (d->bt[DR_SD].mute > 0) {
        d9_bus(&bus, d, DR_SD, dry, rev, dly, audible_tracks);
        d9_render_sd(&d->bt[DR_SD], nz, &bus, n);
    }
    for (int t = 0; t < 3; ++t)
        if (d->tom[t].mute > 0) {
            d9_bus(&bus, d, DR_LT + t, dry, rev, dly, audible_tracks);
            d9_render_tom(&d->tom[t], &d->bt[DR_LT + t], nz, &bus, n);
        }
    if (d->rim.mute > 0) {
        d9_bus(&bus, d, DR_RS, dry, rev, dly, audible_tracks);
        d9_render_rim(&d->rim, nz, &bus, n);
    }
    if (d->clap.mute > 0) {
        d9_bus(&bus, d, DR_CP, dry, rev, dly, audible_tracks);
        d9_render_clap(&d->clap, nz, &bus, n);
    }
    static const uint8_t order[4] = { DR_OH, DR_RD, DR_CR, DR_CH };
    for (int k = 0; k < 4; ++k) {
        d9_smp_t *s = &d->smp[order[k] - DR_CH];
        if (s->mute > 0) {
            d9_bus(&bus, d, order[k], dry, rev, dly, audible_tracks);
            d9_render_smp(s, &bus, n);
        }
    }
}

void drum909_render(drum909_t *d, float *dry, float *rev, float *dly, int n)
{
    d9_dry_r = 0;
    FM1_RENDER_ENTRY(d9_render)(d, dry, rev, dly, n, 0x7FFu);
}

static void d9_render_st_masked(drum909_t *d, float *dry_l, float *dry_r, float *rev, float *dly,
                                int n, uint16_t audible_tracks, int engine_owned)
{
#if DNBOX_DIAG_D9_ENGINE_CENTER
    /* A failed peer may leave the flag set. Initialize it before taking a
     * new span, and leave ordinary callers on their original stereo path. */
    uint32_t reject_center = !engine_owned;
#else
    (void)engine_owned;
#endif
    d9_dry_r = dry_r;
    for (int v = 0; v < DR_NUM; ++v) {             /* every voice's pan glides, sounding or not */
        d9_pl0[v] = d->pan_lc[v];
        d9_pr0[v] = d->pan_rc[v];
        d->pan_dl[v] = x0x_glide_block(&d->pan_lc[v], d->pan_l[v], n > 256 ? 256 : n);
        d->pan_dr[v] = x0x_glide_block(&d->pan_rc[v], d->pan_r[v], n > 256 ? 256 : n);
#if DNBOX_DIAG_D9_ENGINE_CENTER
        /* Raw-bit equality covers signed zero too. An accepted pair will
         * take the same settled-pan adjustment in d9_bus on both sides. */
        const uint32_t left = (fm_bits_t){.f = d9_pl0[v]}.u, right = (fm_bits_t){.f = d9_pr0[v]}.u;
        const uint32_t ld = (fm_bits_t){.f = d->pan_dl[v]}.u, rd = (fm_bits_t){.f = d->pan_dr[v]}.u;
        reject_center |= (left ^ right) | (ld ^ rd) | (ld << 1);
#endif
    }
#if DNBOX_DIAG_D9_ENGINE_CENTER
    const uint8_t centered = reject_center == 0u;
    d9_engine_center = centered;
#endif
    FM1_RENDER_ENTRY(d9_render)(d, dry_l, rev, dly, n, audible_tracks);
    d9_dry_r = 0;
#if DNBOX_DIAG_D9_ENGINE_CENTER
    d9_engine_center = 0;
    if (centered && n > 0)
        __builtin_memcpy(dry_r, dry_l, (unsigned)(n > 256 ? 256 : n) * sizeof *dry_l);
#endif
}

void drum909_render_st_masked(drum909_t *d, float *dry_l, float *dry_r, float *rev, float *dly,
                             int n, uint16_t audible_tracks)
{
    d9_render_st_masked(d, dry_l, dry_r, rev, dly, n, audible_tracks, 0);
}

#if DNBOX_DIAG_D9_ENGINE_CENTER
void drum909_render_engine_st_zeroed(drum909_t *d, float *dry_l, float *dry_r, float *rev, float *dly,
                                     int n, uint16_t audible_tracks)
{
    d9_render_st_masked(d, dry_l, dry_r, rev, dly, n, audible_tracks, 1);
}
#endif

void drum909_render_st(drum909_t *d, float *dry_l, float *dry_r, float *rev, float *dly, int n)
{
    drum909_render_st_masked(d, dry_l, dry_r, rev, dly, n, 0x7FFu);
}

void drum909_pan_settle(drum909_t *d)
{
    for (int v = 0; v < DR_NUM; ++v) {
        d->pan_lc[v] = d->pan_l[v];
        d->pan_rc[v] = d->pan_r[v];
    }
}

int drum909_active(const drum909_t *d)
{
    for (int i = 0; i < 5; ++i)
        if (i < 2 ? d->bt[i].mute > 0 : d->tom[i - 2].mute > 0)
            return 1;
    if (d->rim.mute > 0 || d->clap.mute > 0)
        return 1;
    for (int i = 0; i < 4; ++i)
        if (d->smp[i].mute > 0 && d->smp[i].playing)
            return 1;
    return 0;
}

void drum909_all_off(drum909_t *d)
{
    int i;
    d->bt[DR_BD].mute = 0;
    d->bt[DR_SD].mute = 0;
    for (i = 0; i < 3; i++)
        d->tom[i].mute = 0;
    d->rim.mute = 0;
    d->clap.mute = 0;
    for (i = 0; i < 4; i++) {
        d->smp[i].mute = 0;
        d->smp[i].playing = 0;
    }
}

X0X_COLD int drum909_read_amp(const drum909_t *d,int voice,drum909_amp_snapshot *out)
{
 if(!d||!out||(voice!=DR_BD&&voice!=DR_SD))return 0;
 const d9_bt_t *n=&d->bt[voice];
 drum909_amp_snapshot v={0};
 v.raw_level=n->amp.cur;v.target_decay_ms=n->decay;v.target_hold_ms=n->amp_hold;
 v.active=n->mute>0;v.hold_left=n->amp_hold_left;
 v.hold_active=v.active && voice==DR_BD && n->amp_hold_left>0;
 v.ramp_valid=v.active && n->amp.left>0;
 if(v.ramp_valid){
  v.ramp_start=n->amp.v0;v.ramp_end=n->amp.v1;v.ramp_samples=n->amp.t1;
  v.ramp_ratio=n->amp.r;v.ramp_left=n->amp.left;v.ramp_ticks=n->amp.k;
 }
 *out=v;return 1;
}
