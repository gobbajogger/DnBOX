/* SPDX-License-Identifier: GPL-3.0-only */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "dsp/s1c/s1c_config.h"
#include "dsp/s1c/s1c.c"
#include "dsp/s1c/s1c_front.h"
#include "app/s1c_part.h"

enum { SR = 44100, BLOCK = 128, WORDS = S1C_DLY_WORDS };
typedef struct {
    s1_dry_part owner;
    _Alignas(8) uint8_t arena[S1C_ARENA_BYTES];
    uint16_t spare[WORDS + 1];
    float left[BLOCK], right[BLOCK];
} part;

static void set(part *p, unsigned id, float value)
{
    s1c_front_set(&p->owner.e, id, value);
}

static void render(part *p, unsigned blocks)
{
    while (blocks--) s1_part_render(&p->owner, p->left, p->right, BLOCK);
}

static void start(part *p, float enabled, float seconds, float pan)
{
    memset(p, 0, sizeof *p);
    memset(p->arena, 0x55, sizeof p->arena);
    memset(p->spare, 0x55, sizeof p->spare);
    s1_part_init(&p->owner);
    set(p, TSYNC, 0.0f);
    set(p, DLON, enabled);
    set(p, DLFB, 0.0f);
    set(p, DLT, seconds);
    set(p, DLMIX, 1.0f);
    set(p, PANA, pan);
    set(p, PHMIX, 0.0f);
    set(p, RVON, 0.0f);
    set(p, WIDEN, 0.0f);
    s1_part_bind_delay_spare(&p->owner, p->spare);
    s1_part_bind(&p->owner, p->arena);
    render(p, 512);
}

static int fails;

static void check(const char *name, int ok)
{
    printf("%s %s\n", ok ? "PASS" : "FAIL", name);
    fails += !ok;
}

static int fits(const part *p, float seconds, int mono)
{
    const s1c *s = &p->owner.e;
    return s->dmono == mono &&
           (float)((s->dl[0].len - 1) * s->ddec) > 2.0f * seconds * SR &&
           (float)((s->dl[3].len - 1) * s->ddec) > seconds * SR &&
           (mono || (float)((s->dl[1].len - 1) * s->ddec) > 2.0f * seconds * SR);
}

static void enable_and_edit(part *a, part *b)
{
    start(a, 0.0f, 0.005f, 0.0f);
    start(b, 1.0f, 0.005f, 0.0f);
    const int old_stride = b->owner.e.ddec;
    uint8_t first[S1C_ARENA_BYTES];
    uint16_t second[WORDS];
    memcpy(first, b->arena, sizeof first);
    memcpy(second, b->spare, sizeof second);
    set(a, DLT, 0.08f);
    set(a, DLON, 1.0f);
    set(a, PANA, 0.65f);
    render(a, 1);
    check("live enable gives long stereo taps room before the time sweep", fits(a, 0.08f, 0));
    check("a stereo edit leaves the other owner on its short mono delay",
          fits(b, 0.005f, 1) && b->owner.e.ddec == old_stride);
    check("the first edit never writes into the second owner's banks",
          !memcmp(first, b->arena, sizeof first) && !memcmp(second, b->spare, sizeof second));
    memcpy(first, a->arena, sizeof first);
    memcpy(second, a->spare, sizeof second);
    set(b, DLT, 0.06f);
    render(b, 1);
    check("interleaving owner callbacks preserves both owners' geometry",
          fits(a, 0.08f, 0) && fits(b, 0.06f, 1));
    check("the second edit never writes into the first owner's banks",
          !memcmp(first, a->arena, sizeof first) && !memcmp(second, a->spare, sizeof second));
}

static void reload(part *p)
{
    check("preset load keeps the private spare and restores the original bank",
          s1_part_program(&p->owner, S1_PART_INIT) &&
          p->owner.e.dly_spare == (uint8_t *)p->spare &&
          p->owner.e.pool == p->arena + S1C_RVB_BYTES);
}

static void history_and_return(part *p)
{
    start(p, 1.0f, 0.005f, 0.0f);
    const int short_stride = p->owner.e.ddec;
    /* Queue a short pulse in the recent right history. The synth and its
     * input filter stay silent, so only these words can produce the echo. */
    s1c_dline *recent = &p->owner.e.dl[3];
    int at = recent->w;
    for (int j = 0; j < 64; ++j) {
        if (at == 0) at = recent->len;
        ((uint16_t *)recent->buf)[--at] = h16_put(0.25f);
    }
    set(p, DLT, 0.08f);
    render(p, 1);
    check("a ringing mono delay grows to fit its new time", fits(p, 0.08f, 1));

    /* A clear-on-resize loses every sample of the queued pulse. */
    float peak = 0.0f;
    for (unsigned i = 0; i < 45; i++) {
        render(p, 1);
        for (unsigned j = 0; j < BLOCK; j++)
            if (fabsf(p->right[j]) > peak) peak = fabsf(p->right[j]);
    }
    printf("wet peak after the resize: %.7g\n", (double)peak);
    check("queued audio remains audible after growth", peak > 0.001f);

    set(p, DLT, 0.005f);
    render(p, 2048);
    check("once silent, a short time edit regains the original decimation",
          fits(p, 0.005f, 1) && p->owner.e.ddec == short_stride);
}

static void keep_ringing_stride(part *p)
{
    start(p, 1.0f, 0.08f, 0.0f);
    s1c *s = &p->owner.e;
    const int old_stride = s->ddec;
    set(p, DLT, 0.005f);
    s->c[s1c_smap[DLT]] = s->t[DLT];   /* Time has settled while audio is still queued. */
    s1c_dline *line = &s->dl[0];
    ((uint16_t *)line->buf)[(line->w + line->len - 1) % line->len] = h16_put(0.25f);
    render(p, 1);
    check("silent outputs alone do not permit shrinking queued audio",
          s->ddec == old_stride);
}

static void restore_mono(part *p)
{
    start(p, 1.0f, 0.04f, 0.6f);
    const int stereo_stride = p->owner.e.ddec;
    set(p, PANA, 0.0f);
    render(p, 2048);
    check("centered autopan restores compact mono geometry after silence",
          fits(p, 0.04f, 1) && p->owner.e.ddec < stereo_stride);
}

static void reuse_banks(part *p)
{
    start(p, 1.0f, 0.005f, 0.0f);
    s1c *s = &p->owner.e;
    uint8_t *home = p->arena + S1C_RVB_BYTES;
    check("initial partition clears the entire lent delay pool", home[2 * WORDS - 1] == 0);
    set(p, DLT, 0.08f);
    render(p, 1);
    check("the first resize switches to the lent bank", s->pool == (uint8_t *)p->spare);
    s1_part_bind_delay_spare(&p->owner, p->spare);
    check("repeated lending preserves the two distinct banks", s->dly_spare == home);
    s1_part_bind_delay_spare(&p->owner, p->spare + 1);
    check("a partially overlapping bank is rejected",
          s->dly_spare == home && p->owner.delay_spare == p->spare);
    set(p, DLT, 0.5f);
    render(p, 1);
    check("a second resize can reuse the original bank", s->pool == home && fits(p, 0.5f, 1));
}

static void invalid_delay(part *p)
{
    start(p, 1.0f, 0.005f, 0.0f);
    s1c *s = &p->owner.e;
    const float valid_time = s->t[DLT];
    const float invalid[] = {NAN, INFINITY, -1.0f, 1.0e30f};
    for (unsigned i = 0; i < sizeof invalid / sizeof invalid[0]; ++i)
        s1c_set(s, DLT, invalid[i]);
    check("invalid direct delay times are ignored", s->t[DLT] == valid_time);
    s1c_set(s, DLT, INFINITY);
    render(p, 1);
    check("an invalid live delay edit leaves the admitted geometry usable", fits(p, 0.005f, 1));

    float init[150];
    memcpy(init, s->t, sizeof init);
    init[DLT] = NAN;
    s1c_init(s, SR, init);
    s1c_attach(s, p->arena, p->owner.wbuf, p->arena + S1C_RVB_BYTES, 2 * WORDS);
    render(p, 1);
    check("invalid initial delay time bypasses the delay", s->ddec < 0 && isfinite(p->left[0]));

    uint8_t short_pool[32];
    memset(short_pool, 0x55, sizeof short_pool);
    s1c_set(s, DLT, valid_time);
    render(p, 1);
    check("a valid time edit recovers from an invalid initial time", fits(p, 0.005f, 1));
    s1c_attach(s, p->arena, p->owner.wbuf, short_pool, sizeof short_pool);
    render(p, 1);
    check("an undersized pool bypasses the delay without writing it",
          s->ddec < 0 && short_pool[0] == 0x55 && short_pool[31] == 0x55 && isfinite(p->left[0]));
    s1c_attach(s, p->arena, p->owner.wbuf, NULL, 2 * WORDS);
    render(p, 1);
    check("an absent pool bypasses the delay", s->ddec < 0 && isfinite(p->left[0]));
}

static void recover_multiple_delay_targets(part *p)
{
    start(p, 1.0f, 0.005f, 0.0f);
    s1c *s = &p->owner.e;
    float init[150];
    memcpy(init, s->t, sizeof init);
    init[DLT] = init[DLMIX] = NAN;

    for (unsigned mix_first = 0; mix_first < 2; ++mix_first) {
        s1c_init(s, SR, init);
        s1c_attach(s, p->arena, p->owner.wbuf, p->arena + S1C_RVB_BYTES, 2 * WORDS);
        render(p, 1);
        check("two invalid initial targets bypass the delay", s->ddec < 0 && isfinite(p->left[0]));

        if (mix_first) s1c_set(s, DLMIX, 0.5f);
        s1c_set(s, DLT, 0.005f);
        if (!mix_first) s1c_set(s, DLMIX, 0.5f);
        render(p, 1);
        int finite = 1;
        for (unsigned j = 0; j < BLOCK; ++j)
            finite &= isfinite(p->left[j]) && isfinite(p->right[j]);
        check(mix_first ? "mix-then-time recovers both delay targets"
                        : "time-then-mix recovers both delay targets",
              finite && fits(p, 0.005f, 1) && P(DLT) > 0.0f && P(DLMIX) > 0.0f);
    }
}

static void keep_valid_smoothing(part *p)
{
    start(p, 1.0f, 0.005f, 0.0f);
    s1c *s = &p->owner.e;
    const float time = P(DLT), mix = P(DLMIX);
    s1c_set(s, DLT, 0.08f);
    s1c_set(s, DLMIX, 0.5f);
    check("valid time and mix edits retain the smoothed starting values",
          P(DLT) == time && P(DLMIX) == mix);
    render(p, 1);
    check("valid time and mix continue to glide after the edit",
          P(DLT) > time && P(DLT) < 0.08f && P(DLMIX) < mix && P(DLMIX) > 0.5f);
}

int main(void)
{
    static part a, b;
    enable_and_edit(&a, &b);
    reload(&a);
    history_and_return(&a);
    restore_mono(&b);
    keep_ringing_stride(&a);
    reuse_banks(&b);
    invalid_delay(&a);
    recover_multiple_delay_targets(&a);
    keep_valid_smoothing(&b);
    return fails != 0;
}
