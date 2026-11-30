/* SPDX-License-Identifier: GPL-3.0-only */
/* Compare every idle/wake snapshot with the ordinary, unshortened renderer.
 * The candidate must actually take the shortcut on every cold factory patch. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "dsp/s1c/s1c.c"
#include "dsp/s1c/s1c_front.h"
#include "app/s1c_part.h"

extern unsigned dnbox_s1_silent_frames __attribute__((weak));
enum { BLOCK = 512 };
typedef struct {
    s1_dry_part owner;
    _Alignas(8) uint8_t arena[S1C_ARENA_BYTES];
    uint16_t spare[S1C_DLY_WORDS];
} test_part;
static test_part part;
static unsigned program, serial;
static FILE *trace;

static uint64_t hash(const void *ptr, size_t n)
{
    const uint8_t *p = ptr;
    uint64_t h = UINT64_C(14695981039346656037);
    while (n--) h = (h ^ *p++) * UINT64_C(1099511628211);
    return h;
}

static unsigned advances(void)
{ return &dnbox_s1_silent_frames ? dnbox_s1_silent_frames : 0; }

static unsigned sample(unsigned frames, int silent)
{
    float left[BLOCK], right[BLOCK];
    s1_part_render(&part.owner, left, right, frames);
    unsigned heard = 0;
    for (unsigned i = 0; i < frames; ++i) heard |= left[i] != 0.0f || right[i] != 0.0f;
    if (silent && heard) {
        fprintf(stderr, "nonzero idle output: program %u block %u\n", program, serial);
        exit(3);
    }
    s1c state = part.owner.e;
    state.rv.off = NULL;
    state.rv.m = state.rv.e = NULL;
    state.rv.st = NULL;
    state.wid.buf = NULL;
    state.wid.len = NULL;
    state.pool = state.dly_spare = NULL;
    for (unsigned i = 0; i < 4; ++i) {
        state.dl[i].buf = NULL;
        state.dl[i].m = state.dl[i].ex = NULL;
    }
    fprintf(trace, "%u %u %u %016llx %016llx %016llx %016llx %016llx %016llx\n",
        program, serial++, frames,
        (unsigned long long)hash(left, frames * sizeof *left),
        (unsigned long long)hash(right, frames * sizeof *right),
        (unsigned long long)hash(&state, sizeof state),
        (unsigned long long)hash(part.arena, sizeof part.arena),
        (unsigned long long)hash(part.owner.wbuf, sizeof part.owner.wbuf),
        (unsigned long long)hash(part.spare, sizeof part.spare));
    return heard;
}

static void directed(unsigned require_idle)
{
    /* Real phaser recurrences preserve signed zeros. Try every sign pattern
     * across the nine independently used history/feedback words per channel. */
    program = S1_PART_INIT;
    for (unsigned signs = 0; signs < 512; ++signs) {
        serial = 100000u + signs * 16u;
        if (!s1_part_program(&part.owner, program)) exit(2);
        s1c *s = &part.owner.e;
        s1c_front_set(s, PHMIX, signs & 1u ? 1.0f : 0.5f);
        s1c_front_set(s, PANA, 1.0f);
        s1c_front_set(s, PHRATE, signs & 2u ? 20.0f : 0.0f);
        s1c_front_set(s, PHW, signs & 4u ? 1000.0f : 0.0f);
        s1c_front_set(s, PHFB, signs & 8u ? 0.95f : 0.0f);
        s1c_front_set(s, FTYPE, signs & 16u ? 1.0f : 0.0f);
        s1c_front_set(s, LRVMIX, (float)((signs >> 5) & 3u));
        s1c_front_set(s, MVOL, signs & 128u ? 2.0f : 0.0f);
        /* Zero port coefficient is supported by the renderer; it exposes the
         * exact control endpoints instead of asymptotic smoothing values. */
        s->port_c2 = 0.0f;
        sample(512, 1);
        s->pan_ph = 0.25f; /* The real pan helper emits left -0 at full depth. */
        s->ph.ph = signs & 256u ? TWO_PI : 0.0f;
        for (unsigned c = 0; c < 2; ++c) {
            s->ph.out[c] = signs & 256u ? -0.0f : 0.0f;
            for (unsigned q = 0; q < 4; ++q) for (unsigned j = 1; j < 3; ++j)
                s->ph.rec[c][q][j] = signs & (1u << (2u * q + j - 1u)) ? -0.0f : 0.0f;
        }
        unsigned before = advances();
        sample(1, 1); sample(2, 1); sample(3, 1); sample(511, 1);
        if (require_idle && advances() == before) exit(5);
        s1c_front_set(s, PANA, 0.0f);
        s1c_front_set(s, PHMIX, 0.0f);
        sample(127, 1);
        s1c_front_set(s, PHMIX, 0.5f);
        s1c_front_set(s, BCSR, 2048.0f);
        sample(256, 1);
        s1_part_note(&part.owner, 67, 100);
        sample(512, 0);
    }
}

int main(int argc, char **argv)
{
    if (argc != 4) return 2;
    static uint8_t factory[131072];
    FILE *pack = fopen(argv[1], "rb");
    trace = fopen(argv[2], "w");
    if (!pack || !trace) return 2;
    unsigned count = s1_part_set_pack(factory, fread(factory, 1, sizeof factory, pack));
    fclose(pack);
    if (!count) return 2;
    s1_part_init(&part.owner);
    s1_part_bind_delay_spare(&part.owner, part.spare);
    s1_part_bind(&part.owner, part.arena);
    static const unsigned blocks[] = {1, 7, 8, 13, 64, 127, 256, 511, 512};
    unsigned missed = 0, woke = 0;
    for (unsigned p = 0; p <= count; ++p) {
        program = p == count ? S1_PART_INIT : p;
        serial = 0;
        if (!s1_part_program(&part.owner, program)) return 2;
        /* Initialize the delay layout and feedback coefficients normally. */
        sample(512, 1);
        unsigned before = advances();
        for (unsigned i = 0; i < 18; ++i) sample(blocks[i % 9], 1);
        if (atoi(argv[3]) && advances() == before) {
            if (missed < 8) fprintf(stderr, "idle path missed program %u: %s\n",
                                     program, s1_part_program_name(program));
            ++missed;
        }
        s1_part_note(&part.owner, 60, 100);
        unsigned sounding = advances(), heard = 0;
        for (unsigned i = 0; i < 18; ++i) heard |= sample(blocks[i % 9], 0);
        if (advances() != sounding) return 4;
        woke += heard != 0;
        s1c_damper(&part.owner.e, 1);
        s1_part_note(&part.owner, 60, 0);
        for (unsigned i = 0; i < 9; ++i) sample(blocks[i], 0);
        s1c_damper(&part.owner.e, 0);
        for (unsigned i = 0; i < 18; ++i) sample(blocks[i % 9], 0);
        s1_part_note(&part.owner, 67, 111);
        for (unsigned i = 0; i < 9; ++i) sample(blocks[i], 0);
        s1_part_note(&part.owner, 67, 0);
    }
    fprintf(stderr, "factory idle/wake: %u patches, %u idle misses, %u audible wakes, %u skipped frames\n",
            count + 1, missed, woke, advances());
    directed((unsigned)atoi(argv[3]));
    fprintf(stderr, "directed idle/wake: 512 signed-zero and control-boundary cases\n");
    if (!woke || fclose(trace)) return 2;
    return missed != 0;
}
