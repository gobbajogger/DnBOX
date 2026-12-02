/* SPDX-License-Identifier: GPL-3.0-only */
#if !defined(X0X_S1C) || !X0X_S1C
#error "s1c_part.c requires -DX0X_S1C=1 so s1c.c includes s1c_config.h and provides s1c_attach"
#endif
#include "s1c_part.h"
#include "../dsp/s1c/s1c_front.h"
#include "../dsp/s1pack/s1pack.h"
#include "../../hal/fm_mac.h"
#include "../crc32_nibble.h"
#if X0X_SYNTHONE_PATCH
#include "original_sound.h"
#endif
#include <stddef.h>
#include <string.h>

#define S1C_SR 44100.0f
/* Synth One factory parameter ids (s1c uses the same numbering). */
enum { P_MONO = 20, P_BCSR = 34 };

static const uint8_t *s1_part_pack;
static uint16_t s1_part_pack_count;
static const uint8_t *s1_split_tail;
static uint32_t s1_split_at;

_Static_assert(S1C_RVB_BYTES % 4u == 0u && S1C_RVB_BYTES + 1024u <= S1C_ARENA_BYTES,
               "reverb lines leave at least 1 KiB of delay pool in the Chicago FX2 arena");

/* The four-line room uses half wet gain. Preserve the authored decay and
 * damping scale instead of extending every preset's tail by 50 percent. */
static void fit_apply(s1c *e)
{
    e->rv.fit[0] = 0.5f; e->rv.fit[1] = 1.0f; e->rv.fit[2] = 1.0f; e->dfmt = 0;
}

#if X0X_SYNTHONE_PATCH
static const uint8_t synced_rates[] = {15, 47, 36, 43};
#include "s1_mod_routes.inc"
static unsigned s1_program_mod_route(unsigned program)
{
    /* Foreign S1PK files have no app metadata and use the original default.
     * Bind the side table only to the two verified native payloads. */
    if (s1_part_pack &&
        ((s1_part_pack_count == 694u && s1pack_crc(s1_part_pack) == 0x8a4fc17bu) ||
         (s1_part_pack_count == 906u && s1pack_crc(s1_part_pack) == 0x2d5682feu))) {
        unsigned at = (unsigned)-1;
        for (unsigned i = 0; i < sizeof s1_factory_mod_routes; ++i) {
            const unsigned route = s1_factory_mod_routes[i], delta = route & 127u;
            at += delta ? delta : 127u;
            if (delta && program == at) return 2u + (route >> 7);
        }
    }
    return 1;
}
#endif

static void emit(void *context, unsigned id, float physical)
{
    s1_dry_part *part = context;
#if X0X_SYNTHONE_PATCH
    for (unsigned i = 0; i < sizeof synced_rates; ++i)
        if (id == synced_rates[i]) part->factory_rates[i] = physical;
#endif
    (void)s1c_front_set(&part->e, id, physical);
}

static void load_init(s1_dry_part *part)
{
    s1c_init(&part->e, S1C_SR, NULL);
#if X0X_SYNTHONE_PATCH
    part->mod_route = 1;
    part->mod_active = 0;
#endif
    for (unsigned i = 0; i < 150u; ++i) emit(part, i, s1c_front_init(i));
}

unsigned s1_part_set_pack(const uint8_t *p, uint32_t bytes)
{
    s1_split_tail = NULL;
    s1_part_pack = NULL;
    s1_part_pack_count = 0;
    if (!p || bytes < S1PACK_HEADER) return 0;
    unsigned n = s1pack_programs(p, bytes);
    if (!n || x0x_crc32(p + S1PACK_HEADER, s1pack_total(p) - S1PACK_HEADER) != s1pack_crc(p)) return 0;
    s1_part_pack = p;
    return s1_part_pack_count = (uint16_t)n;
}

/* The 906-program stock pack spans BREAK1 and BREAK2 flash sectors. Its full
 * checksum covers the catalog header as well as the program data. */
unsigned s1_part_set_split_pack(const uint8_t *prefix, uint32_t n, const uint8_t *tail, uint32_t m)
{
    (void)s1_part_set_pack(NULL, 0);
    if (!prefix || !tail || n != (68u * 1024u) || m != (16u * 1024u) ||
        s1pack_programs(prefix, n + m) != 906u || s1pack_total(prefix) != 85380u)
        return 0;
    uint32_t crc = x0x_crc32_upd(0xFFFFFFFFu, prefix, n);
    if (~x0x_crc32_upd(crc, tail, s1pack_total(prefix) - n) != 0x6b4fbe21u)
        return 0;
    s1_split_tail = tail;
    s1_split_at = n;
    s1_part_pack = prefix;
    return s1_part_pack_count = 906u;
}
static int s1_part_read(unsigned n, char *name, s1pack_emit_fn write, void *ctx)
{
#if DNBOX_DIAG_S1_906_SPLIT && !defined(X0X_HOST)
    return s1pack_read_split(s1_part_pack, s1_split_at, s1_split_tail, n, name, write, ctx);
#else
    return s1_split_tail ? s1pack_read_split(s1_part_pack, s1_split_at, s1_split_tail, n, name, write, ctx)
                         : s1pack_read(s1_part_pack, n, name, write, ctx);
#endif
}

unsigned s1_part_programs(void) { return s1_part_pack_count; }
unsigned s1_part_banks(void) { return s1_part_pack ? s1pack_banks(s1_part_pack) : 0; }

int s1_part_bank(unsigned bank, s1_factory_bank *out)
{
    return s1_part_pack && s1pack_bank(s1_part_pack, bank, &out->name, &out->first, &out->count);
}

const char *s1_part_program_name(unsigned program)
{
    static char name[S1PACK_NAME_MAX];
    if (program < s1_part_programs() && s1_part_read(program, name, NULL, NULL) == 0 && name[0]) return name;
    unsigned n = program + 1u, i = 0;
    char digits[6];
    name[i++] = 'S'; name[i++] = '1'; name[i++] = ' ';
    unsigned d = 0;
    do { digits[d++] = (char)('0' + n % 10u); n /= 10u; } while (n && d < sizeof digits);
    while (d) name[i++] = digits[--d];
    name[i] = 0;
    return name;
}

#if S1C_LIVE_DELAY
static int separate_from_arena(const s1_dry_part *part, const uint16_t *spare)
{
    const uintptr_t arena = (uintptr_t)part->arena, bank = (uintptr_t)spare;
    if (bank & 1u) return 0;
    if (!bank || !arena) return 1;
    return bank >= arena ? bank - arena >= S1C_ARENA_BYTES
                         : arena - bank >= S1C_DLY_WORDS * sizeof *spare;
}
#endif

static void attach(s1_dry_part *part)
{
    s1c_attach(&part->e, part->arena, part->wbuf, part->arena + S1C_RVB_BYTES, (int)(S1C_ARENA_BYTES - S1C_RVB_BYTES));
#if S1C_LIVE_DELAY
    if (separate_from_arena(part, part->delay_spare)) {
#if DNBOX_DIAG_S1_SHARED_DELAY
        if (part->delay_shared)
            s1c_attach_delay_scratch(&part->e, part->delay_spare);
        else
#endif
            s1c_attach_delay_spare(&part->e, part->delay_spare);
    }
#endif
}

int s1_part_program(s1_dry_part *part, unsigned program)
{
    s1c *e = &part->e;
    int ok = 1;
    if (program != S1_PART_INIT && program >= s1_part_programs()) { program = S1_PART_INIT; ok = 0; }
    load_init(part);
    if (program != S1_PART_INIT) {
        char name[S1PACK_NAME_MAX];
        if (s1_part_read(program, name, emit, part) < 0) { load_init(part); program = S1_PART_INIT; ok = 0; }
    }
#if X0X_SYNTHONE_PATCH
    /* App metadata is not a DSP column in historical S1PK streams. */
    part->mod_route = (uint8_t)FM1_XIP_ENTRY(s1_program_mod_route)(program);
    /* Keep the factory's original audible rates when a program starts unsynced. */
    if (!e->t[S1_EXTRA_TEMPO_SYNC])
        for (unsigned i = 0; i < sizeof synced_rates; ++i)
            part->factory_rates[i] = e->t[synced_rates[i]];
#endif
    fit_apply(e);
    /* The engine clears its voices when mono changes; a program load is not a change. */
    e->mono_prev = (uint8_t)e->t[P_MONO];
    part->program = (uint16_t)program;
    if (part->arena) attach(part);
    return ok;
}

void s1_part_init(s1_dry_part *part)
{
    memset(part, 0, sizeof *part);
    (void)s1_part_program(part, S1_PART_INIT);
}

void s1_part_bind(s1_dry_part *part, void *arena)
{
    part->arena = (uint8_t *)arena;
    if (arena) attach(part);
}

#if S1C_LIVE_DELAY
void s1_part_bind_delay_spare(s1_dry_part *part, uint16_t spare[S1C_DLY_WORDS])
{
    if (
#if DNBOX_DIAG_S1_SHARED_DELAY
        !part->delay_shared &&
#endif
        spare == part->delay_spare) return;
    if (!separate_from_arena(part, spare)) return;
    if (!part->arena || s1c_attach_delay_spare(&part->e, spare)) {
        part->delay_spare = spare;
#if DNBOX_DIAG_S1_SHARED_DELAY
        part->delay_shared = 0;
#endif
    }
}
#if DNBOX_DIAG_S1_SHARED_DELAY
void s1_part_bind_delay_scratch(s1_dry_part *part, uint16_t scratch[S1C_DLY_WORDS])
{
    if (!separate_from_arena(part, scratch)) return;
    if (!part->arena || s1c_attach_delay_scratch(&part->e, scratch)) {
        part->delay_spare = scratch;
        part->delay_shared = scratch != NULL;
    }
}
#endif
#endif

void s1_part_all_off(s1_dry_part *part)
{
    s1c_stop_all(&part->e);
    FM1_XIP_ENTRY(s1c_set)(&part->e, S1C_P_PB, 8192.0f);
}

#if X0X_SYNTHONE_PATCH
static const uint8_t mod_targets[S1_MOD_ROUTES] = {
    255,16,15,47,0,1,2,5,6,7,10,11,12,14,17,18,19,21,22,23,24,25,26,27,28,29,
    30,31,32,34,35,36,38,39,40,42,43,44,46,116,117,118,119,121,
    122,123,124,125,126,127,128,129,130,131,132,133,134,135,136,137,144,149
};

int s1_mod_target(unsigned route)
{ return route && route < S1_MOD_ROUTES ? mod_targets[route] : -1; }

void s1_part_mod(s1_dry_part *part, int position)
{
    const int id = s1_mod_target(part->mod_route);
    if (id < 0) return;
    if (position < 0) {
        if (part->mod_active) (void)s1c_front_set(&part->e, (unsigned)id, part->mod_base);
        part->mod_active = 0;
        return;
    }
    if (position > 127) return;
    if (!part->mod_active) part->mod_base = part->e.t[id];
    part->mod_active = (uint8_t)(position + 1);
    s1c_front_mod(&part->e, (unsigned)id, (unsigned)position);
}

/* Linear 7-bit edits across the original physical domains. The INIT preset
 * retains its exact unquantized values. Storage order must never change. */
static const s1_patch_descriptor patch_parameters[S1_PATCH_COUNT] = {
    {"OSC BALANCE", 0, 1, 2, X0X_U_PCT},
    {"OSC 1 LEVEL", 0, 1, 5, X0X_U_PCT},
    {"CUTOFF", 64, 22050, 16, X0X_U_HZ},
    {"RESONANCE", 0, .98f, 17, X0X_U_PCT},
    {"FILTER ENV", 0, 1.2f, 19, X0X_U_PCT},
    {"FILTER ATTACK", .0005f, 2, 22, X0X_U_S},
    {"FILTER DECAY", .005f, 2, 23, X0X_U_S},
    {"FILTER SUSTAIN", 0, 1, 24, X0X_U_PCT},
    {"FILTER RELEASE", 0, 2, 25, X0X_U_S},
    {"AMP ATTACK", .0005f, 2, 26, X0X_U_S},
    {"AMP DECAY", .005f, 2, 27, X0X_U_S},
    {"AMP SUSTAIN", 0, 1, 28, X0X_U_PCT},
    {"AMP RELEASE", .004f, 2, 29, X0X_U_S},
};

const s1_patch_descriptor *s1_patch_at(unsigned slot)
{ return slot < S1_PATCH_COUNT ? &patch_parameters[slot] : NULL; }

int s1_patch_slot(unsigned id)
{
    for (unsigned i = 0; i < S1_PATCH_COUNT; ++i)
        if (patch_parameters[i].factory_id == id) return (int)i;
    return -1;
}

float s1_patch_physical(const s1_patch_descriptor *d, unsigned position)
{
    if (position >= S1_PATCH_STEPS) return d->maximum;
    return d->minimum + (d->maximum - d->minimum) * ((float)position / S1_PATCH_STEPS);
}

float s1_part_patch_value(const s1_dry_part *part, unsigned slot)
{
    return slot < S1_PATCH_COUNT ? part->e.t[patch_parameters[slot].factory_id] : 0.0f;
}

void s1_part_apply_cell(s1_dry_part *part, const uint8_t cell[32])
{
    uint32_t mask = original_sound_edit_mask(cell);
    for (unsigned i = 0; i < S1_PATCH_COUNT; ++i) {
        unsigned byte = S1_PATCH_FIRST_BYTE + i;
        if (mask & (UINT32_C(1) << byte))
            (void)s1c_front_set(&part->e, patch_parameters[i].factory_id, s1_patch_physical(&patch_parameters[i], cell[byte]));
    }
}

/* Arp, pitch-wheel input and Crush Rate have their own live edit paths.
 * Three original IDs are unused by the source signal path. */
int s1_extra_index(unsigned id)
{
    if (id == S1_EXTRA_MOD_ROUTE) return S1_EXTRA_MOD_BYTE;
    if (id == S1_EXTRA_SYNC_BPM) return S1_EXTRA_BYTES - 1;
    if (id < 60) return id == 33 || id == S1C_P_BCSR ? -1 : (int)id;
    if (id < 115 || id >= 150 || id == 138 || id == 140 || id == 145 || id == 147)
        return -1;
    return (int)id - 55;
}

static float s1_extra_bound(unsigned id, int upper)
{
    return s1c_front_clamp(id, upper ? 0x1p127f : -0x1p127f);
}

unsigned s1_extra_steps(unsigned id)
{
    if (id == S1_EXTRA_MOD_ROUTE) return S1_MOD_ROUTES - 1u;
    if (s1_extra_index(id) < 0) return 0;
    /* The wheel catalog already identifies every continuous patch field.
     * Tempo is continuous too, but retains its dedicated clock control. */
    if (id == S1_EXTRA_SYNC_BPM) return S1_PATCH_STEPS;
    for (unsigned route = 1; route < S1_MOD_ROUTES; ++route)
        if (mod_targets[route] == id) return S1_PATCH_STEPS;
    return (unsigned)(s1_extra_bound(id, 1) - s1_extra_bound(id, 0));
}

unsigned s1_extra_position(unsigned id, float physical)
{
    if (id == S1_EXTRA_MOD_ROUTE) return (unsigned)physical;
    const float minimum = s1_extra_bound(id, 0), maximum = s1_extra_bound(id, 1);
    return (unsigned)((physical - minimum) * (float)s1_extra_steps(id) / (maximum - minimum) + .5f);
}

static void s1_part_set_position(s1_dry_part *part, unsigned id, unsigned position)
{
    if (id == S1_EXTRA_MOD_ROUTE) {
        part->mod_route = (uint8_t)position;
        part->mod_active = 0;
        return;
    }
    const float minimum = s1_extra_bound(id, 0), maximum = s1_extra_bound(id, 1);
    const unsigned steps = s1_extra_steps(id);
    const float value = steps == S1_PATCH_STEPS
        ? minimum + (maximum - minimum) * ((float)position / (float)S1_PATCH_STEPS)
        : minimum + (float)position;
    (void)s1c_front_set(&part->e, id, value);
}

static unsigned s1_extra_id(unsigned index)
{
    if (index == S1_EXTRA_MOD_BYTE) return S1_EXTRA_MOD_ROUTE;
    if (index < 60) return index;
    return index == S1_EXTRA_BYTES - 1 ? S1_EXTRA_SYNC_BPM : index + 55;
}

int s1_extra_valid(const uint8_t extra[S1_EXTRA_BYTES])
{
    int edited = 0;
    for (unsigned i = 0; i < S1_EXTRA_BYTES; ++i) {
        if (!extra[i]) continue;
        const unsigned id = s1_extra_id(i), steps = s1_extra_steps(id);
        if (!steps || s1_patch_slot(id) >= 0 || (unsigned)extra[i] > steps + 1u) return 0;
        edited = 1;
    }
    return edited;
}

static void s1_part_sync_rates(s1_dry_part *part, const uint8_t extra[S1_EXTRA_BYTES])
{
    for (unsigned i = 0; i < sizeof synced_rates; ++i) {
        const unsigned id = synced_rates[i];
        if (extra[id]) s1_part_set_position(part, id, extra[id] - 1u);
        else (void)s1c_front_set(&part->e, id, part->factory_rates[i]);
    }
}

void s1_part_set_extra(s1_dry_part *part, const uint8_t extra[S1_EXTRA_BYTES], unsigned id)
{
    s1_part_set_position(part, id, extra[s1_extra_index(id)] - 1u);
    if (id == S1_EXTRA_TEMPO_SYNC || id == S1_EXTRA_SYNC_BPM)
        s1_part_sync_rates(part, extra);
}

void s1_part_apply_extra(s1_dry_part *part, const uint8_t extra[S1_EXTRA_BYTES])
{
    for (unsigned i = 0; i < S1_EXTRA_BYTES; ++i)
        if (extra[i]) s1_part_set_position(part, s1_extra_id(i), extra[i] - 1u);
    if (extra[S1_EXTRA_TEMPO_SYNC - 55] || extra[S1_EXTRA_BYTES - 1])
        s1_part_sync_rates(part, extra);
}
#endif

int s1_part_param(s1_dry_part *part, unsigned id, float value)
{
    if (id > 2 || !(value >= 0.0f && value <= 1.0f)) return 0;
    if (id == 2) {
        /* The edited clock replaces the program's own (0 = 48 kHz, no crush). */
        (void)s1c_front_set(&part->e, P_BCSR, s1_part_crush_hz(value));
        return 1;
    }
    if (id == 0) {
        float bend = value < 0.5f ? value * 16384.0f : 8192.0f + (value - 0.5f) * 16382.0f;
        FM1_XIP_ENTRY(s1c_set)(&part->e, S1C_P_PB, (float)(unsigned)(bend + 0.5f));
        return 1;
    }
    FM1_XIP_ENTRY(s1c_damper)(&part->e, value >= 0.5f);
    return 1;
}

int s1_part_note(s1_dry_part *part, unsigned key, unsigned velocity)
{
    if (key > 127 || velocity > 127) return 0;
    if (velocity) s1c_start(&part->e, (int)key, (int)velocity);
    else s1c_stop(&part->e, (int)key);
    return 1;
}

int s1_part_active(const s1_dry_part *part)
{
    for (unsigned i = 0; i < S1C_VOICES; ++i)
        if (part->e.v[i].root != -1 && part->e.v[i].stage) return 1;
    return 0;
}

/* Loudest sounding voice (amp envelope), or -1; key_down: gate held and not by the damper. */
static int loudest(const s1_dry_part *part, unsigned *key_down)
{
    int sel = -1;
    for (unsigned i = 0; i < S1C_VOICES; ++i) {
        const s1c_voice *v = &part->e.v[i];
        if (v->root != -1 && v->stage && (sel < 0 || v->ea.y > part->e.v[sel].ea.y)) sel = (int)i;
    }
    if (sel >= 0) *key_down = part->e.v[sel].stage == 1 && !part->e.v[sel].sustained;
    return sel;
}

int s1_part_voice_view(const s1_dry_part *part, float *level, float *modulation, unsigned *state, unsigned *key_down)
{
    int sel = loudest(part, key_down);
    if (sel < 0) return 0;
    const s1c_voice *v = &part->e.v[sel];
    *level = v->amp;
    *modulation = v->fenv;
    *state = v->stage == 2 ? 3u : v->ea.mode == 1 ? 0u : 1u;
    return 1;
}

int s1_part_env_view(const s1_dry_part *part, unsigned filter, float *level, unsigned *stage, unsigned *key_down)
{
    int sel = loudest(part, key_down);
    if (sel < 0) return 0;
    const s1c_env *e = filter ? &part->e.v[sel].ef : &part->e.v[sel].ea;
    *level = e->y;
    *stage = e->mode;            /* E_CLEAR 0, E_ATK 1, E_DEC 2, E_REL 3 */
    return 1;
}

void s1_part_render(s1_dry_part *part, float *left, float *right, unsigned frames)
{
    if (!frames) return;
    if (!part->arena) {
        memset(left, 0, frames * sizeof *left);
        memset(right, 0, frames * sizeof *right);
        return;
    }
    FM1_RENDER_ENTRY(s1c_render)(&part->e, left, right, frames);
}
