/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <stdint.h>
#include "../dsp/x0x_param.h"

/* Ordinary SMK-37 Elite and Pro builds enable this dry INIT patch interface.
 * X0X_SYNTHONE_PATCH=0 omits these 13 fields. The separate rate reducer
 * uses the ordinary bass engine controls in both configurations.
 * Stable Synth One factory IDs; performance wheels belong to a separate API.
 * Storage slots are in descriptor order and must never be reordered. Existing
 * OS11 INIT and historical eight-control cells use no bits in this range. */
enum { S1_PATCH_FIRST_BYTE = 8, S1_PATCH_COUNT = 13, S1_PATCH_STEPS = 127 };
#define S1_PATCH_MASK (((UINT32_C(1) << S1_PATCH_COUNT) - 1) << S1_PATCH_FIRST_BYTE)
#if X0X_S1C
/* Two independent banks of three existing 32-byte sound rows. The marker
 * makes older readers reject a patch whose added controls they cannot restore. */
enum { S1_EXTRA_FIRST_ROW = 4, S1_EXTRA_BYTES = 96 };
enum { S1_EXTRA_SYNC_BPM = 64, S1_EXTRA_TEMPO_SYNC = 139, S1_EXTRA_MOD_ROUTE = 150 };
/* Stored route positions: OFF, the original app's three destinations, then
 * continuous editor controls. Append new choices; never reorder stored ones. */
enum { S1_MOD_ROUTES = 62, S1_MOD_CRUSH_ROUTE = 29, S1_EXTRA_MOD_BYTE = 33 };
int s1_mod_target(unsigned route); /* native factory ID, or -1 for OFF/invalid */
#define S1_EXTRA_MASK (UINT32_C(1) << 31)
#define S1_EXTRA_OFFSET(voice) (S1_EXTRA_FIRST_ROW * 32u + (voice) * S1_EXTRA_BYTES)
int s1_extra_index(unsigned factory_id);
unsigned s1_extra_steps(unsigned factory_id);
unsigned s1_extra_position(unsigned factory_id, float physical);
int s1_extra_valid(const uint8_t extra[S1_EXTRA_BYTES]);
#else
#define S1_EXTRA_MASK UINT32_C(0)
#endif

typedef struct {
    const char *label;
    float minimum, maximum;
    uint8_t factory_id, unit;
} s1_patch_descriptor;

typedef struct {
    uint32_t revision;
    unsigned preset;
    float physical; /* applied DSP target; the exact INIT value before an edit */
    uint8_t position;      /* editable position, including a pending edit */
    uint8_t note_locked;   /* temporary sequencer patch owns the heard value */
} s1_patch_value;

/* Whole audible patch from a single render boundary. Values are in the same
 * order as s1_patch_at(), including the untouched factory precision. */
typedef struct {
    uint32_t revision;
    unsigned preset;
    uint8_t note_locked;
    float physical[S1_PATCH_COUNT];
} s1_patch_snapshot;

const s1_patch_descriptor *s1_patch_at(unsigned index);
float s1_patch_physical(const s1_patch_descriptor *, unsigned position);
/* Value for the firmware's unit_value formatter. Uses real seconds and Hz. */
static inline float s1_patch_display(const s1_patch_descriptor *d, float physical)
{ return d->unit == X0X_U_PCT ? physical * 100.f : physical; }
