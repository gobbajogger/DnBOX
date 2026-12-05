/* Compare exact rendered PCM across the same production-engine inputs. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "dsp/s1c/s1c_config.h"
#include "dsp/s1c/s1c.c"
#if !DNBOX_DIAG_S1_GLIDE_FIXED
static unsigned s1c_glide_fixed_frames;
#endif
#include "dsp/s1c/s1c_front.h"
#include "app/s1c_part.h"
#include <assert.h>
#include <stddef.h>

extern unsigned dnbox_s1_silent_frames;
int plat_cpu2_run(void (*fn)(uint32_t), uint32_t arg) {(void)fn;(void)arg;return 0;}
int plat_cpu2_wait(void) {return 0;}
int plat_cpu2_busy(void) {return 0;}
void plat_cpu2_sync(void) {}
uint32_t plat_ticks24(void) {return 0;}
static s1_dry_part owner;
static unsigned kind0_tag_seen;
static _Alignas(8) uint8_t arena[S1C_ARENA_BYTES];
static uint16_t spare[S1C_DLY_WORDS];

static unsigned spans, admitted, moving, mono_frames;

static void capture(FILE *out, unsigned n)
{
    s1c *s = &owner.e;
    float l[256], r[256];
    const float c2 = s->port_c2, c1 = 1.0f - c2;
    const float g = s->c[s1c_smap[GLIDE]];
    const float gn = fm_mac_add(c1 * s->t[GLIDE], c2, g);
    const float mn = (1.0f - s->glide_c2) * s->monof + s->glide_c2 * s->monos;
    const int fixed = s->t[MONO] == 0.0f && !s->mono_prev && g == s->glide_h &&
                      !memcmp(&g, &gn, 4) && !memcmp(&mn, &s->monos, 4);
    const unsigned before = s1c_glide_fixed_frames;
    s1c_render(s, l, r, n);
    const unsigned hit = s1c_glide_fixed_frames - before;
#if DNBOX_DIAG_S1_GLIDE_FIXED
    assert(hit == (fixed ? n : 0));
#endif
    admitted += hit;
    moving += !fixed && n != 0;
    mono_frames += s->mono_prev ? n : 0;
    ++spans;
    const float words[] = {s->c[s1c_smap[GLIDE]], s->glide_h, s->glide_c2, s->monos, s->monof, s->port_c2};
    assert(fwrite(words, sizeof words, 1, out) == 1);
    assert(fwrite(&s->mono_prev, sizeof s->mono_prev, 1, out) == 1);
    assert(fwrite(s->v, sizeof s->v, 1, out) == 1);
    assert(fwrite(&s->rnd, sizeof s->rnd, 1, out) == 1);
    assert(fwrite(s->lfo, sizeof s->lfo, 1, out) == 1);
    assert(fwrite(l, sizeof *l, n, out) == n);
    assert(fwrite(r, sizeof *r, n, out) == n);
}

int main(int argc,char **argv)
{
    assert(argc == 3);
    FILE *packfile = fopen(argv[1], "rb"), *out = fopen(argv[2], "wb");
    static uint8_t pack[100000];
    assert(packfile && out);
    assert(s1_part_set_pack(pack, fread(pack, 1, sizeof pack, packfile)) == 906);
    fclose(packfile);
    s1_part_init(&owner);
    s1_part_bind_delay_spare(&owner, spare);
    s1_part_bind(&owner, arena);
    const unsigned programs[] = {626, 826, 899};
    for (unsigned j=0; j < 3; ++j) {
        s1c *s = &owner.e;
        s1_part_all_off(&owner);
        assert(s1_part_program(&owner, programs[j]));
        s1c_set(s, GLIDE, 0.095f);
        s1c_set(s, PORT, 0.01f);
        s1c_set(s, MONO, 1.0f);
        capture(out, 1);
        assert(s->mono_prev == 1);
        s1c_start(s, 48, 101);
        capture(out, 255);
        s1c_start(s, 69, 79);
        capture(out, 1);
        assert(s->monof != s->monos);
        s1c_set(s, MONO, 0.0f);
        capture(out, 1);
        assert(s->mono_prev == 0);
        s1c_start(s, 52, 103);
        s1c_set(s, GLIDE, 0.001f);
        capture(out, 0);
        capture(out, 255);
        s1c_set(s, PORT, 0.002f);
        capture(out, 1);
        s1c_set(s, A4, 438.75f);
        capture(out, 256);
        s1c_set(s, GLIDE, 0.0f);
        s->c[s1c_smap[GLIDE]] = 0.0f;
        s->glide_h = -0.0f;
        s->glide_c2 = 0.0f;
        s->monos = s->monof;
        capture(out, 0);
        capture(out, 1);
        capture(out, 255);
        capture(out, 256);
        s1c_set(s, MONO, 1.0f);
        capture(out, 1);
        s1c_start(s, 57, 92);
        s1c_start(s, 64, 108);
        capture(out, 255);
        s1c_stop(s, 64);
        capture(out, 1);
        s1c_stop(s, 57);
        capture(out, 256);
        assert(s->mono_prev == 1);
        s1c_set(s, MONO, 0.0f);
        capture(out, 1);
        assert(s->mono_prev == 0);
        s1c_start(s, 55, 96);
        capture(out, 256);
    }
#if DNBOX_DIAG_S1_GLIDE_FIXED
    assert(admitted >= 3u * 512u);
#endif
    assert(moving && mono_frames);
    fprintf(stderr,"spans=%u admitted_frames=%u nonfixed_spans=%u mono_frames=%u\n",spans,admitted,moving,mono_frames);
    return fclose(out) != 0;
}
