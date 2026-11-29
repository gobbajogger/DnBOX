/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "app/s1c_part.h"

extern void candidate_s1c_render(s1c *, float *, float *, unsigned);
#if S1C_VOICE_WORKER
extern uint8_t candidate_s1c_worker_allowed;
extern volatile unsigned s1c_worker_stats[3], candidate_s1c_worker_stats[3];
static int fail_job;
int plat_cpu2_run(void (*job)(uint32_t), uint32_t n)
{
    if (!fail_job) job(n);
    return 1;
}
int plat_cpu2_busy(void) { return 0; }
int plat_cpu2_wait(void) { return fail_job ? -1 : 0; }
void plat_cpu2_sync(void) {}
uint32_t plat_ticks24(void) { return 0; }
#endif

enum { CUT = 16, FENV = 19, MONO = 20, FS = 24, FTYPE = 115, MAX_FRAMES = 32 };
static s1_dry_part part, before, expected;
_Alignas(16) static uint8_t arena[S1C_ARENA_BYTES], saved[S1C_ARENA_BYTES], want[S1C_ARENA_BYTES];

static void compare(unsigned n)
{
    float ref[2][MAX_FRAMES], got[2][MAX_FRAMES];
    assert(n <= MAX_FRAMES);
    memcpy(&before, &part, sizeof part);
    memcpy(saved, arena, sizeof arena);
    s1c_render(&part.e, ref[0], ref[1], n);
    memcpy(&expected, &part, sizeof part);
    memcpy(want, arena, sizeof arena);
    memcpy(&part, &before, sizeof part);
    memcpy(arena, saved, sizeof arena);
    candidate_s1c_render(&part.e, got[0], got[1], n);
    for (unsigned ch = 0; ch < 2; ++ch)
        assert(!memcmp(ref[ch], got[ch], n * sizeof(float)));
    assert(!memcmp(&expected, &part, sizeof part));
    assert(!memcmp(want, arena, sizeof arena));
}

static void sentinels(s1c_voice *v, int i)
{
    v->kA = 10.f + i;
    v->kfb = 20.f + i;
    v->ka1 = 30.f + i;
    v->ka4 = 40.f + i;
    v->ka5 = 50.f + i;
}

static void filter_case(int filter)
{
    assert(s1_part_program(&part, S1_PART_INIT));
    s1c_set(&part.e, MONO, 0.f);
    s1c_set(&part.e, FS, .5f);
    s1c_set(&part.e, FENV, .75f);
    s1c_set(&part.e, CUT, 2000.f);
    s1c_set(&part.e, FTYPE, (float)filter);
    part.e.port_c2 = 0.f;
    compare(1);
    for (int i = 0; i < S1C_VOICES; ++i) s1_part_note(&part, 40 + i, 100);
    for (int i = 0; i < S1C_VOICES; ++i) {
        s1c_voice *v = &part.e.v[i];
        assert(v->stage == 1 && v->root >= 0);
        /* The first three post-step words are +0, +0 and -0. The last
         * three are positive and distinct while using the same controls. */
        v->gate = i == 2 ? -0.f : 0.f;
        v->ef.y = i < 3 ? v->gate : .125f * i;
        v->ea.prev = v->ef.prev = v->gate;
        v->ea.mode = v->ef.mode = S1U_E_REL;
        v->ea.a = v->ef.a = .5f;
        v->kc = 1;
        sentinels(v, i);
    }
    compare(1);
    for (int i = 0; i < S1C_VOICES; ++i) {
        s1c_voice *v = &part.e.v[i];
        if (i < 3) assert(v->fenv == 0.f && !!signbit(v->fenv) == (i == 2));
        else assert(v->fenv == .0625f * i);
        if (filter == 0)
            assert(v->ka1 == 30.f + i && v->ka4 == 40.f + i && v->ka5 == 50.f + i);
        else
            assert(v->kA == 10.f + i && v->kfb == 20.f + i);
        v->kc = i + 1;
    }
    part.e.port_c2 = .5f;
    s1c_set(&part.e, CUT, 2500.f);
    compare(1);
    compare(3);
    compare(MAX_FRAMES);
    s1c_set(&part.e, MONO, 1.f);
    compare(1);
    s1_part_note(&part, 80, 94);
    compare(17);
}

#if S1C_VOICE_WORKER
static void suffix_noise_case(unsigned mask)
{
    enum { NOISEV = 12, COMPACT_NOISEV = 8 };
    assert(s1_part_program(&part, S1_PART_INIT));
    s1c_set(&part.e, MONO, 0.f);
    compare(1);
    for (int i = 0; i < S1C_VOICES; ++i) s1_part_note(&part, 42 + i, 100);
    unsigned live = S1C_VOICES - 2;
    for (unsigned j = 0; j < 2; ++j) {
        s1c_voice *v = &part.e.v[S1C_VOICES - 2 + j];
        assert(v->stage && v->root >= 0);
        if (mask & (1u << j)) {
            ++live;
        } else {
            v->stage = 2;
            v->amp = 0.f;
        }
    }
    /* Exactly zero on frame zero, then nonzero on each remaining frame. */
    part.e.port_c2 = .5f;
    part.e.c[COMPACT_NOISEV] = -1.f;
    s1c_set(&part.e, NOISEV, 1.f);
    uint32_t want_rng = part.e.rnd;
    for (unsigned i = 0; i < (MAX_FRAMES - 1) * live; ++i)
        want_rng = 1664525u * want_rng + 1013904223u;
    unsigned jobs = candidate_s1c_worker_stats[0];
    compare(MAX_FRAMES);
    assert(candidate_s1c_worker_stats[0] == jobs + 1 && part.e.rnd == want_rng);
    part.e.port_c2 = 0.f;
    s1c_set(&part.e, NOISEV, -0.f);
    compare(MAX_FRAMES);
    assert(part.e.rnd == want_rng);
}
#endif

int main(int argc, char **argv)
{
    static uint8_t pack[262144];
    assert(argc == 2);
    FILE *fp = fopen(argv[1], "rb");
    assert(fp);
    size_t bytes = fread(pack, 1, sizeof pack, fp);
    assert(!ferror(fp) && fgetc(fp) == EOF);
    fclose(fp);
    unsigned count = s1_part_set_pack(pack, bytes);
    assert(count);
    s1_part_init(&part);
    s1_part_bind(&part, arena);
#if S1C_VOICE_WORKER
    s1c_worker_allowed = candidate_s1c_worker_allowed = 1;
#endif
    for (unsigned p = 0; p < count; ++p) {
        assert(s1_part_program(&part, p));
        for (int i = 0; i < S1C_VOICES; ++i) s1_part_note(&part, 46 + i * 4, 90 + i);
        compare(17);
    }
    for (int ft = 0; ft < 3; ++ft) filter_case(ft);
#if S1C_VOICE_WORKER
    for (unsigned mask = 0; mask < 4; ++mask) suffix_noise_case(mask);
    fail_job = 1;
    filter_case(0);
    assert(s1c_worker_stats[0] > 0 && s1c_worker_stats[1] == 1);
    for (unsigned k = 0; k < 3; ++k)
        assert(s1c_worker_stats[k] == candidate_s1c_worker_stats[k]);
#endif
    printf("%u programs and targeted INIT filter cases matched in stereo, part and arena.\n", count);
}
