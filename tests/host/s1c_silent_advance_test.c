/* SPDX-License-Identifier: GPL-3.0-only */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "dsp/s1c/s1c_config.h"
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

static void sample(FILE *out, test_part *p, unsigned n)
{
    float left[BLOCK], right[BLOCK];
    s1_part_render(&p->owner, left, right, n);
    s1c state = p->owner.e;
    state.rv.off = NULL;
    state.rv.m = state.rv.e = NULL;
    state.rv.st = NULL;
    state.wid.buf = NULL;
    state.wid.len = NULL;
    state.pool = state.dly_spare = NULL;
    for (unsigned d = 0; d < 4; ++d) {
        state.dl[d].buf = NULL;
        state.dl[d].m = state.dl[d].ex = NULL;
    }
    if (fwrite(left, sizeof *left, n, out) != n || fwrite(right, sizeof *right, n, out) != n ||
        !fwrite(&state, sizeof state, 1, out) || !fwrite(p->arena, sizeof p->arena, 1, out) ||
        !fwrite(p->owner.wbuf, sizeof p->owner.wbuf, 1, out) || !fwrite(p->spare, sizeof p->spare, 1, out)) exit(2);
}

#if S1C_SILENT_ADVANCE
/* Exercise the actual guard separately from the exact cold-path snapshots.
 * No normal float, live buffer, or active note may be discarded. */
static void subnormal_guards(test_part *p)
{
    float left[BLOCK], right[BLOCK];
    s1c *s = &p->owner.e;
    if (!s1_part_program(&p->owner, S1_PART_INIT)) exit(2);
    s1_part_render(&p->owner, left, right, BLOCK);
    float *fields[80];
    unsigned count = 0;
#define FIELD(x) fields[count++] = &(x)
    FIELD(s->crush.v);
    for (unsigned c = 0; c < 2; ++c) {
        for (unsigned i = 0; i < 5; ++i) FIELD(s->dlp[c][i]);
        for (unsigned i = 0; i < 2; ++i) FIELD(s->hp_y[c][i]);
        for (unsigned i = 0; i < 3; ++i)
            for (unsigned j = 0; j < 3; ++j) FIELD(s->cmp[i][c][j]);
        FIELD(s->ra[c]); FIELD(s->r0[c]); FIELD(s->r1[c]);
        FIELD(s->da[c]); FIELD(s->d0[c]); FIELD(s->d1[c]);
        for (unsigned q = 0; q < 4; ++q)
            for (unsigned j = 1; j < 3; ++j) FIELD(s->ph.rec[c][q][j]);
        FIELD(s->ph.out[c]);
    }
    for (unsigned i = 0; i < 4; ++i) {
        FIELD(s->rv.lp[i]);
        if (i != 2 && (i != 1 || !s->dmono)) FIELD(s->dl[i].prev);
    }
#undef FIELD
    const s1c blank = *s;
    const float c2 = s->port_c2, c1 = 1.0f - c2;
    static const uint32_t tiny[] = {1, 0x80000001u, 0x007fffffu, 0x807fffffu};
    for (unsigned i = 0; i < count; ++i) for (unsigned j = 0; j < 4; ++j) {
        *s = blank;
        memcpy(fields[i], &tiny[j], sizeof(float));
        unsigned before = dnbox_s1_silent_frames;
        s1_part_render(&p->owner, left, right, BLOCK);
        if (dnbox_s1_silent_frames != before + BLOCK || *fields[i] != 0.0f) {
            fprintf(stderr, "subnormal idle miss: field %u bits %08x\n", i, tiny[j]);
            exit(5);
        }
        for (unsigned f = 0; f < BLOCK; ++f)
            if (left[f] != 0.0f || right[f] != 0.0f) exit(6);
    }
    static const uint32_t live[] = {
        0x00800000u, 0x80800000u, 0x3f800000u, 0xbf800000u,
        0x7f800000u, 0xff800000u, 0x7fc00001u
    };
    for (unsigned i = 0; i < count; ++i) for (unsigned j = 0; j < 7; ++j) {
        *s = blank;
        /* A tiny earlier field must remain intact if a later field rejects. */
        s->crush.v = (s1c_fb){.u = 1}.f;
        memcpy(fields[i], &live[j], sizeof(float));
        s1c before = *s;
        if (silent_eligible(s, c1, c2, BLOCK) || memcmp(s, &before, sizeof before)) {
            fprintf(stderr, "live state admitted or changed: field %u bits %08x\n", i, live[j]);
            exit(7);
        }
    }
    for (unsigned trial = 0; trial < 9; ++trial) {
        *s = blank;
        s->hp_y[0][0] = (s1c_fb){.u = 1}.f;
        if (trial == 0) s->dl[0].buf[0] = h16_put(1.0f);
        if (trial == 1) { s->rv.m[0] = 75; s->rv.e[0] = 0; }
        if (trial == 2) s->wid.buf[0] = h16_put(1.0f);
        if (trial == 3) s->rv.st[0] = 1;
        if (trial == 4) s->nheld = 1;
        if (trial == 5) s->nlast = 1;
        if (trial == 6) s->v[0].stage = 1;
        if (trial == 7) s->dly_dirty = 1;
        if (trial == 8) s->ph.out[0] = -0.0f;
        s1c before = *s;
        if (silent_eligible(s, c1, c2, BLOCK) || memcmp(s, &before, sizeof before)) exit(8);
        s->dl[0].buf[0] = 0;
        s->rv.m[0] = 0; s->rv.e[0] = -128;
        s->wid.buf[0] = 0; s->rv.st[0] = 0;
    }
    /* Phaser recurrence slot zero is not read by its DSP helper. */
    *s = blank;
    s->hp_y[0][0] = (s1c_fb){.u = 1}.f;
    s->ph.rec[0][0][0] = 0.125f;
    s1_part_render(&p->owner, left, right, BLOCK);
    if (s->ph.rec[0][0][0] != 0.125f) exit(9);
    fprintf(stderr, "subnormal guard: %u fields, %u tiny admissions, %u normal/nonfinite rejections, 9 live gates\n",
            count, 4 * count, 7 * count);
}
#endif

int main(int argc, char **argv)
{
    if (argc != 4) return 2;
    FILE *pack = fopen(argv[1], "rb"), *out = fopen(argv[2], "wb");
    static uint8_t factory[65536];
    if (!pack || !out || !s1_part_set_pack(factory, fread(factory, 1, sizeof factory, pack))) return 2;
    fclose(pack);
    static test_part p;
    s1_part_init(&p.owner);
    s1_part_bind_delay_spare(&p.owner, p.spare);
    s1_part_bind(&p.owner, p.arena);
    static const unsigned blocks[] = {1, 7, 8, 13, 64, 127, 256, 511, 512};
    static const unsigned presets[] = {517, 606, 20, S1_PART_INIT};
    for (unsigned k = 0; k < sizeof presets / sizeof *presets; ++k) {
        if (!s1_part_program(&p.owner, presets[k])) return 2;
        for (unsigned i = 0; i < 242; ++i) {
            if (i == 120) for (unsigned j = 0; j < 6; ++j) s1c_start(&p.owner.e, 48 + 4 * j, 100);
            if (i == 160) for (unsigned j = 0; j < 6; ++j) s1c_stop(&p.owner.e, 48 + 4 * j);
            if (i == 180) s1c_front_set(&p.owner.e, DLT, 0.8f);
            if (i == 204) s1c_front_set(&p.owner.e, PANA, 0.375f);
            sample(out, &p, blocks[i % (sizeof blocks / sizeof *blocks)]);
        }
    }
    for (unsigned trial = 0; trial < 8; ++trial) {
        if (!s1_part_program(&p.owner, 517)) return 2;
        sample(out, &p, 256);
        if (trial == 0) ((uint16_t *)p.owner.e.dl[0].buf)[0] = h16_put(1.0f);
        if (trial == 1) {
            p.owner.e.rv.m[0] = 75;
            p.owner.e.rv.e[0] = 0; /* A live block, not masked stale mantissas. */
        }
        if (trial == 2) p.owner.wbuf[0] = h16_put(1.0f);
        if (trial == 3) p.owner.e.cmp[1][0][1] = -2.0f;
        if (trial == 4) p.owner.e.crush.v = 0.5f;
        if (trial == 5) p.owner.e.ph.rec[0][1][1] = 0.25f;
        if (trial == 6) p.owner.e.hp_y[0][0] = 0.125f;
        if (trial == 7) p.owner.e.dlp[1][2] = 0.0625f;
        unsigned hits = &dnbox_s1_silent_frames ? dnbox_s1_silent_frames : 0;
        sample(out, &p, 512);
        if (&dnbox_s1_silent_frames && dnbox_s1_silent_frames != hits) return 3;
    }
#if S1C_SILENT_ADVANCE
    /* Force the fixed-control branch with a live LFO route. Comparing the
     * crusher's counters to the ordinary tick loop catches hoisting a
     * modulated rate, even when both output buffers are silent. */
    for (unsigned route = 0; route <= 3; ++route) {
        if (!s1_part_program(&p.owner, S1_PART_INIT)) return 2;
        float left[256], right[256];
        s1_part_render(&p.owner, left, right, 256);
        s1c *s = &p.owner.e;
        s->t[LBC] = (float)route;
        s->c[s1c_smap[L1A]] = 0.75f;
        s->c[s1c_smap[L2A]] = 0.5f;
        s->c[s1c_smap[BCSR]] = 4200.0f;
        const float step1 = 0.015625f, step2 = 0.0078125f;
        s1c ref = *s;
        for (unsigned f = 0; f < 256; ++f) {
            s1u_lfo_tick(&ref.lfo[0], step1, (int)P(L1I), P(L1A), s->lfo_c2);
            s1u_lfo_tick(&ref.lfo[1], step2, (int)P(L2I), P(L2A), s->lfo_c2);
            if ((f & 7) == 0) {
                float bsr = log2f(P(BCSR)) + 4.0f * lfo01(&ref, P(LBC));
                s1u_crush_clock(&ref.crush, clampf(exp2f(bsr), 2048.0f, 48000.0f), s->sr);
            }
            s1u_crush_run(&ref.crush, 0.0f);
        }
        silent_advance(s, left, right, 256, 1.0f, 0.0f, step1, step2, NULL, 0);
        if (memcmp(&s->crush, &ref.crush, sizeof ref.crush)) {
            fprintf(stderr, "quiet crusher counters diverged for LFO route %u\n", route);
            return 10;
        }
    }
#endif
    /* Reverb writes silence by marking an exponent, retaining old mantissas.
     * Those masked bytes cannot become sound and must not pin the full DSP on. */
    if (!s1_part_program(&p.owner, 517)) return 2;
    sample(out, &p, 256);
    memset(p.owner.e.rv.m, 75, p.owner.e.rv.off[4]);
    memset(p.owner.e.rv.e, 0x80, p.owner.e.rv.off[4] / 16u);
    unsigned masked_hits = &dnbox_s1_silent_frames ? dnbox_s1_silent_frames : 0;
    sample(out, &p, 512);
    if (&dnbox_s1_silent_frames && dnbox_s1_silent_frames != masked_hits + 512) return 4;
    unsigned advanced = &dnbox_s1_silent_frames ? dnbox_s1_silent_frames : 0;
    fprintf(stderr, "exact silent advance frames: %u\n", advanced);
#if S1C_SILENT_ADVANCE
    subnormal_guards(&p);
#endif
    if (fclose(out)) return 2;
    return advanced < strtoul(argv[3], NULL, 10);
}
