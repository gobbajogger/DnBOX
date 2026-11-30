/* SPDX-License-Identifier: GPL-3.0-only */
/* A regular renderer supplies real, settled note-release states. The candidate
 * loads those states unchanged and must reach the production idle path itself.
 * Compare exact audio, PCM, controls and clocks through silence and the next note. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifndef S1_TAIL_SOURCE
#define S1_TAIL_SOURCE "dsp/s1c/s1c.c"
#endif
#include S1_TAIL_SOURCE
#include "dsp/s1c/s1c_front.h"
#include "app/s1c_part.h"

extern unsigned dnbox_s1_silent_frames __attribute__((weak));
enum { BLOCK = 512, SEED_MAGIC = 0x5331544c };
typedef struct {
    s1_dry_part owner;
    _Alignas(8) uint8_t arena[S1C_ARENA_BYTES];
    uint16_t spare[S1C_DLY_WORDS];
} test_part;
static test_part part;
static FILE *trace, *seeds;
static unsigned program, dry;

static void fail(const char *reason)
{
    fprintf(stderr, "s1c idle tail: program %u dry %u: %s\n", program, dry, reason);
    exit(3);
}
static void write_exact(FILE *file, const void *p, size_t n)
{ if (fwrite(p, 1, n, file) != n) fail("write failed"); }
static void read_exact(FILE *file, void *p, size_t n)
{ if (fread(p, 1, n, file) != n) fail("read failed"); }
static unsigned advances(void)
{ return &dnbox_s1_silent_frames ? dnbox_s1_silent_frames : 0; }

/* Every mutable pointer points inside test_part. The two immutable length
 * tables belong to each executable and retain its own initialized addresses. */
static void *rebase(const void *p, uintptr_t old_base)
{
    uintptr_t u = (uintptr_t)p;
    if (!u) return NULL;
    if (u < old_base || u - old_base >= sizeof part) fail("seed pointer outside part");
    return (uint8_t *)&part + (u - old_base);
}
static void seed(int candidate)
{
    uint32_t header[4] = {SEED_MAGIC, sizeof part, program, dry};
    uintptr_t base = (uintptr_t)&part;
    if (!candidate) {
        write_exact(seeds, header, sizeof header);
        write_exact(seeds, &base, sizeof base);
        write_exact(seeds, &part, sizeof part);
        return;
    }
    const uint16_t *rv_off = part.owner.e.rv.off;
    const int16_t *wid_len = part.owner.e.wid.len;
    uint32_t got[4];
    read_exact(seeds, got, sizeof got);
    if (memcmp(header, got, sizeof got)) fail("seed layout mismatch");
    read_exact(seeds, &base, sizeof base);
    read_exact(seeds, &part, sizeof part);
    s1c *s = &part.owner.e;
    s->rv.off = rv_off; s->wid.len = wid_len;
    s->rv.m = rebase(s->rv.m, base); s->rv.e = rebase(s->rv.e, base);
    s->rv.st = rebase(s->rv.st, base); s->wid.buf = rebase(s->wid.buf, base);
    s->pool = rebase(s->pool, base); s->dly_spare = rebase(s->dly_spare, base);
    part.owner.arena = rebase(part.owner.arena, base);
    part.owner.delay_spare = rebase(part.owner.delay_spare, base);
    for (unsigned i = 0; i < 4; ++i) {
        s->dl[i].buf = rebase(s->dl[i].buf, base);
        s->dl[i].m = rebase(s->dl[i].m, base); s->dl[i].ex = rebase(s->dl[i].ex, base);
    }
}

static void clocks(void)
{
    const s1c *s = &part.owner.e;
#define CLOCK(field) write_exact(trace, &(field), sizeof(field))
    CLOCK(s->c); CLOCK(s->t); CLOCK(s->sr); CLOCK(s->port_c2); CLOCK(s->lfo);
    CLOCK(s->monof); CLOCK(s->monos); CLOCK(s->glide_c2); CLOCK(s->glide_h);
    CLOCK(s->v); CLOCK(s->held); CLOCK(s->nheld); CLOCK(s->prev_held);
    CLOCK(s->mono_prev); CLOCK(s->play_idx); CLOCK(s->last); CLOCK(s->nlast); CLOCK(s->damper); CLOCK(s->rnd);
#if DNBOX_DIAG_STEADY_VOICE
    CLOCK(s->prepared_voice);
#endif
    CLOCK(s->crush.idx); CLOCK(s->crush.n); CLOCK(s->crush.inc); CLOCK(s->ph.ph); CLOCK(s->pan_ph);
    for (unsigned c = 0; c < 2; ++c) for (unsigned q = 0; q < 4; ++q) CLOCK(s->ph.rec[c][q][0]);
    CLOCK(s->send_dly); CLOCK(s->send_rev); CLOCK(s->lfo_c2); CLOCK(s->hpk); CLOCK(s->dl_fc); CLOCK(s->hg);
    CLOCK(s->rv.bn); CLOCK(s->rv.ln); CLOCK(s->rv.w); CLOCK(s->rv.g); CLOCK(s->rv.d);
    CLOCK(s->rv.ph); CLOCK(s->rv.fb); CLOCK(s->rv.fit); CLOCK(s->rk);
    CLOCK(s->wpos); CLOCK(s->wlen); CLOCK(s->wid.w);
    for (unsigned i = 0; i < 4; ++i) {
        CLOCK(s->dl[i].len); CLOCK(s->dl[i].w); CLOCK(s->dl[i].ap);
        CLOCK(s->dl[i].ai); CLOCK(s->dl[i].bn); CLOCK(s->dl[i].stg);
    }
    CLOCK(s->dk); CLOCK(s->ddec); CLOCK(s->dmono); CLOCK(s->pool_bytes); CLOCK(s->dfmt);
    CLOCK(s->dly_dirty); CLOCK(s->dly_wait);
    for (unsigned i = 0; i < 3; ++i) for (unsigned c = 0; c < 2; ++c) CLOCK(s->cmp[i][c][3]);
#undef CLOCK
    write_exact(trace, part.arena, sizeof part.arena);
    write_exact(trace, part.owner.wbuf, sizeof part.owner.wbuf);
    write_exact(trace, part.spare, sizeof part.spare);
}

static int32_t pcm(float x, float scale)
{
    x = x > 1.0f ? 1.0f : x < -1.0f ? -1.0f : x;
    return (int32_t)(x * scale);
}
static unsigned sample(unsigned n, int record, int silent)
{
    float left[BLOCK], right[BLOCK];
    int32_t converted[BLOCK][4];
    s1_part_render(&part.owner, left, right, n);
    unsigned heard = 0;
    for (unsigned i = 0; i < n; ++i) heard |= left[i] != 0.0f || right[i] != 0.0f;
    if (silent && heard) fail("settled output is nonzero");
    if (!record) return heard;
    unsigned audible = 0;
    for (unsigned i = 0; i < n; ++i) {
        converted[i][0] = pcm(left[i], 4194304.0f); converted[i][1] = pcm(right[i], 4194304.0f);
        converted[i][2] = pcm(left[i], 8388608.0f); converted[i][3] = pcm(right[i], 8388608.0f);
        audible |= converted[i][0] != 0 || converted[i][1] != 0;
    }
    write_exact(trace, &n, sizeof n);
    write_exact(trace, left, n * sizeof *left); write_exact(trace, right, n * sizeof *right);
    write_exact(trace, converted, n * sizeof *converted);
    clocks();
    return audible;
}
static void render_frames(unsigned frames)
{
    while (frames) {
        unsigned n = frames < BLOCK ? frames : BLOCK;
        sample(n, 0, 0); frames -= n;
    }
}

int main(int argc, char **argv)
{
    if (argc != 5) return 2;
    int candidate = atoi(argv[4]);
    static uint8_t factory[131072];
    FILE *pack = fopen(argv[1], "rb");
    trace = fopen(argv[2], "wb"); seeds = fopen(argv[3], candidate ? "rb" : "wb");
    if (!pack || !trace || !seeds) return 2;
    if (!s1_part_set_pack(factory, fread(factory, 1, sizeof factory, pack))) return 2;
    fclose(pack);
    s1_part_init(&part.owner); s1_part_bind_delay_spare(&part.owner, part.spare); s1_part_bind(&part.owner, part.arena);
    const unsigned programs[] = {S1_PART_INIT, 0, 517};
    const unsigned sizes[] = {1, 2, 3, 7, 127, 256, 511, 512};
    unsigned misses = 0, total_advanced = 0, woke = 0;
    for (unsigned p = 0; p < 3; ++p) for (dry = 0; dry < 2; ++dry) {
        program = programs[p];
        if (!s1_part_program(&part.owner, program)) return 2;
        if (!candidate) {
            if (dry) {
                const unsigned ids[] = {DLON, DLMIX, RVON, RVMIX, PHMIX, PANA, WIDEN};
                for (unsigned i = 0; i < sizeof ids / sizeof *ids; ++i) s1c_front_set(&part.owner.e, ids[i], 0.0f);
            }
            render_frames(44100); s1c_start(&part.owner.e, 60, 100);
            render_frames(22050); s1c_stop(&part.owner.e, 60); render_frames(1323000);
            /* Unused words must neither block idle nor be normalized. */
            for (unsigned c = 0; c < 2; ++c) for (unsigned q = 0; q < 4; ++q)
                part.owner.e.ph.rec[c][q][0] = 100.0f + (float)(c * 4u + q);
        }
        seed(candidate);
        if (part.owner.e.nheld || part.owner.e.nlast) fail("settled note ownership remains");
        for (unsigned i = 0; i < S1C_VOICES; ++i) if (part.owner.e.v[i].stage) fail("settled voice remains");
        unsigned before = advances();
        for (unsigned i = 0; i < 48; ++i) sample(sizes[i % 8], 1, 1);
        unsigned advanced = advances() - before;
        total_advanced += advanced;
        if (candidate && !advanced) { ++misses; fprintf(stderr, "post-tail idle missed program %u dry %u\n", program, dry); }
        s1c_start(&part.owner.e, 67, 111); before = advances();
        unsigned heard = 0;
        for (unsigned i = 0; i < 128; ++i) heard |= sample(sizes[i % 8], 1, 0);
        if (!heard) fail("following note is inaudible");
        ++woke;
        if (advances() != before) fail("held note advanced silently");
        s1c_stop(&part.owner.e, 67);
        for (unsigned i = 0; i < 128; ++i) sample(sizes[i % 8], 1, 0);
    }
    fprintf(stderr, "post-tail idle/wake: 6 cases, %u idle misses, %u audible wakes, %u advanced frames\n", misses, woke, total_advanced);
    if (fclose(trace) || fclose(seeds)) return 2;
    return misses ? 5 : 0;
}
