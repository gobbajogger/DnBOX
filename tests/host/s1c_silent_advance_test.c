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
    for (unsigned trial = 0; trial < 5; ++trial) {
        if (!s1_part_program(&p.owner, 517)) return 2;
        sample(out, &p, 256);
        if (trial == 0) ((uint16_t *)p.owner.e.dl[0].buf)[0] = h16_put(1.0f);
        if (trial == 1) p.owner.e.rv.m[0] = 75;
        if (trial == 2) p.owner.wbuf[0] = h16_put(1.0f);
        if (trial == 3) p.owner.e.cmp[1][0][1] = -2.0f;
        if (trial == 4) p.owner.e.crush.v = 0.5f;
        unsigned hits = &dnbox_s1_silent_frames ? dnbox_s1_silent_frames : 0;
        sample(out, &p, 512);
        if (&dnbox_s1_silent_frames && dnbox_s1_silent_frames != hits) return 3;
    }
    unsigned advanced = &dnbox_s1_silent_frames ? dnbox_s1_silent_frames : 0;
    fprintf(stderr, "exact silent advance frames: %u\n", advanced);
    if (fclose(out)) return 2;
    return advanced < strtoul(argv[3], NULL, 10);
}
