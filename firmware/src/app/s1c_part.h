/* SPDX-License-Identifier: GPL-3.0-only */
/* Synth One part on the compact engine (dsp/s1c, option B: its own delay and reverb).
 * Same s1_part_* API as the dry voice part it replaces (X0X_S1C=1).
 * RAM: the engine core and its widen allpasses live in this struct, inside the runtime
 * backend union (no growth: checked against the Miami backend). The reverb lines and the
 * delay pool borrow the part's Chicago FX2 compact object, idle while the part plays
 * Synth One; original_runtime_retire re-initialises it before Chicago can use it again. */
#pragma once
#include "../dsp/s1c/s1c_config.h"
#include "../dsp/s1c/s1c.h"
#if X0X_SYNTHONE_PATCH
#include "s1_patch.h"
#endif

enum { S1_CORE_VOICES = S1C_VOICES, S1_PART_INIT = 0xFFFFu };

typedef struct {
    s1c e;
    uint16_t wbuf[S1C_WAP_WORDS];
#if S1C_LIVE_DELAY
    uint16_t *delay_spare;     /* second bank lent by the runtime owner */
#endif
    uint8_t *arena;            /* S1C_ARENA_BYTES, or NULL: no delay/reverb */
    uint16_t program;          /* pack program, or S1_PART_INIT */
#if S1C_LIVE_DELAY && DNBOX_DIAG_S1_SHARED_DELAY
    uint8_t delay_shared;       /* retain the loan kind across preset reloads */
#endif
#if X0X_SYNTHONE_PATCH
    float factory_rates[4];     /* before LFO, pan and delay rates are tempo-snapped */
    float mod_base;             /* exact target before temporary wheel/motion writes */
    uint8_t mod_route, mod_active; /* active wheel position + 1, or zero */
#endif
} s1_dry_part;

/* Original bitCrushSampleRate is 2048..48000 Hz. Turning up the crush
 * amount lowers the clock from the INIT value to the minimum. */
static inline float s1_part_crush_hz(float amount) { return 48000.f - 45952.f * amount; }

/* Validate and bind immutable memory; return the mapped program count or zero.
 * The device calls this once, before the engine can access any factory program. */
unsigned s1_part_set_pack(const uint8_t *, uint32_t);

void s1_part_init(s1_dry_part *part);                    /* INIT program, no effects arena */
void s1_part_bind(s1_dry_part *part, void *arena);       /* lend S1C_ARENA_BYTES (or NULL) */
#if S1C_LIVE_DELAY
void s1_part_bind_delay_spare(s1_dry_part *part, uint16_t spare[S1C_DLY_WORDS]);
#if DNBOX_DIAG_S1_SHARED_DELAY
void s1_part_bind_delay_scratch(s1_dry_part *part, uint16_t scratch[S1C_DLY_WORDS]);
#endif
#endif
int s1_part_program(s1_dry_part *part, unsigned program); /* pack program or S1_PART_INIT; 1 = loaded */
unsigned s1_part_set_split_pack(const uint8_t *, uint32_t, const uint8_t *, uint32_t);
unsigned s1_part_programs(void);                         /* programs in the mapped pack, 0 if none */
typedef struct {
    const char *name;
    unsigned first, count;       /* zero-based pack program range */
} s1_factory_bank;
unsigned s1_part_banks(void);
int s1_part_bank(unsigned bank, s1_factory_bank *out);
/* Display name of pack program n (cold path, one shared buffer): "S1 n+1" without a pack. */
const char *s1_part_program_name(unsigned program);
void s1_part_all_off(s1_dry_part *part);
#if X0X_SYNTHONE_PATCH
int s1_patch_slot(unsigned factory_id);
float s1_part_patch_value(const s1_dry_part *, unsigned slot);
void s1_part_apply_cell(s1_dry_part *, const uint8_t cell[32]);
void s1_part_set_extra(s1_dry_part *, const uint8_t extra[S1_EXTRA_BYTES], unsigned id);
void s1_part_apply_extra(s1_dry_part *, const uint8_t extra[S1_EXTRA_BYTES]);
/* 0..127 applies the wheel; a negative position restores its exact base. */
void s1_part_mod(s1_dry_part *, int position);
#endif
int s1_part_param(s1_dry_part *part, unsigned id, float value);
int s1_part_note(s1_dry_part *part, unsigned key, unsigned velocity);
int s1_part_active(const s1_dry_part *part);
/* UI observation: loudest voice's amp envelope, filter envelope, stage (0 attack,
 * 1 decay/sustain, 3 release) and gate. 0 when silent. */
/* Loudest started voice's amp (filter=0) or filter envelope: level, stage 0 idle 1 attack 2 decay 3 release. */
int s1_part_env_view(const s1_dry_part *part, unsigned filter, float *level, unsigned *stage, unsigned *key_down);
int s1_part_voice_view(const s1_dry_part *part, float *level, float *modulation, unsigned *state, unsigned *key_down);
void s1_part_render(s1_dry_part *part, float *left, float *right, unsigned frames);
