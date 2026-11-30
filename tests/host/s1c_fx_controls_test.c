/* SPDX-License-Identifier: GPL-3.0-only */
/* Synth One compact FX: every effect control moves the output the right way (behaviour, not an
 * exact match). The INIT program plays one note (0.3 s) and its tail through the device part;
 * each control is rendered at a low and a high setting and a direction metric is compared. */
#include "app/s1c_part.h"
#include "dsp/s1c/s1c_front.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

enum { SR = 44100, N = SR * 2, NOTE = 128 * 103 };   /* 0.3 s, on a block edge */
static s1_dry_part part;
static _Alignas(8) uint8_t arena[S1C_ARENA_BYTES];
static float L[N], R[N];

static void render(unsigned id, float value, unsigned id2, float value2)
{
    s1_part_init(&part);
    s1_part_bind(&part, arena);
    s1c *e = &part.e;
    static const unsigned off[] = {S1C_P_DLON, S1C_P_RVON, S1C_P_PHMIX, S1C_P_PANA, S1C_P_WIDEN};
    for (unsigned i = 0; i < sizeof off / sizeof off[0]; ++i) s1c_front_set(e, off[i], 0.0f);
    s1c_front_set(e, S1C_P_BCSR, 48000.0f);
    s1c_front_set(e, 29 /* amp release */, s1c_front_clamp(29, 0.0f));
    if (id2) s1c_front_set(e, id2, value2);
    if (id2 == S1C_P_RVON) s1c_front_set(e, S1C_P_RVMIX, 0.5f);   /* audible reverb for size and lo-cut */
    s1c_front_set(e, id, value);
    s1_part_note(&part, 60, 100);
    for (unsigned at = 0; at < N; at += 128) {
        if (at == NOTE) s1_part_note(&part, 60, 0);
        unsigned frames = N - at < 128 ? N - at : 128;
        s1_part_render(&part, L + at, R + at, frames);
    }
}
static double energy(unsigned a, unsigned b)
{ double e = 0; for (unsigned i = a; i < b; ++i) e += (double)L[i] * L[i] + (double)R[i] * R[i]; return e / (b - a) + 1e-30; }
static double tail(void) { return energy(NOTE + SR / 5, N); }        /* after the dry release */
static double side(void) { double e = 0; for (unsigned i = 0; i < N; ++i) { double d = L[i] - R[i]; e += d * d; } return e / N + 1e-30; }
static double panvar(void)
{   double m = 0, v = 0; unsigned n = 0;
    for (unsigned b = 0; b + 512 <= NOTE; b += 512, ++n) { double l = 0, r = 0;
        for (unsigned i = b; i < b + 512; ++i) { l += fabs(L[i]); r += fabs(R[i]); }
        double x = (l - r) / (l + r + 1e-30); m += x; v += x * x; }
    m /= n; return v / n - m * m + 1e-30; }
static unsigned first_echo(void)   /* first sample after the dry note where the output rises again */
{   double pk = 0; for (unsigned i = 0; i < NOTE; ++i) if (fabs(L[i]) > pk) pk = fabs(L[i]);
    for (unsigned i = NOTE + SR / 50; i < N; ++i) if (fabs(L[i]) > 0.05 * pk) return i;
    return N; }

static double diff_from(const float *ref)
{ double e = 0; for (unsigned i = 0; i < N; ++i) { double d = L[i] - ref[i]; e += d * d; } return e / N + 1e-30; }

static int fails;
static void check_pitch(const char *name, int note, float expected, unsigned blocks)
{
    for (unsigned i = 0; i < blocks; ++i) s1_part_render(&part, L, R, 128);
    float actual = 0.0f;
    for (unsigned i = 0; i < S1C_VOICES; ++i)
        if (part.e.v[i].root == note) actual = part.e.v[i].osc_dt[0] * SR;
    int ok = fabsf(actual - expected) <= 0.25f;
    printf("s1c pitch %-22s %.3f Hz (expected %.3f) %s\n", name, actual, expected, ok ? "ok" : "FAIL");
    fails += !ok;
}

static void check_pitch_controls(void)
{
    enum { DETUNE = 31, BEND_DOWN = 141, BEND_UP = 142, TUNING = 143 };
    s1_part_init(&part);
    s1_part_bind(&part, arena);
    s1_part_note(&part, 69, 100);
    check_pitch("default A4", 69, 440.0f, 768);
    s1c_front_set(&part.e, TUNING, 470.0f);
    check_pitch("held A4 retunes", 69, 470.0f, 1);

    s1c_front_set(&part.e, BEND_DOWN, -12.0f);
    s1c_front_set(&part.e, BEND_UP, 7.0f);
    s1_part_param(&part, 0, 0.0f);
    check_pitch("lower bend limit", 69, 235.0f, 1);
    s1_part_param(&part, 0, 1.0f);
    check_pitch("upper bend limit", 69, 470.0f * exp2f(7.0f / 12.0f), 1);
    s1c_front_set(&part.e, BEND_UP, 12.0f);
    check_pitch("held bend range edit", 69, 940.0f, 1);

    s1c_front_set(&part.e, DETUNE, 1.25f);
    s1_part_note(&part, 57, 100);
    check_pitch("new note during bend", 57, 587.5f, 768);
    s1_part_param(&part, 0, 0.5f);
    check_pitch("center keeps detune", 57, 293.75f, 1);
    s1_part_param(&part, 0, 1.0f);
    s1_part_all_off(&part);
    s1_part_note(&part, 57, 100);
    check_pitch("all off centers bend", 57, 293.75f, 1);
    if (part.e.t[DETUNE] != 1.25f) {
        puts("s1c pitch detune target changed by pitch bend FAIL");
        ++fails;
    }
}

static void check_damper(const char *name, int ok)
{
    printf("s1c damper %-28s %s\n", name, ok ? "ok" : "FAIL");
    fails += !ok;
}

static int note_gated(int note)
{
    for (unsigned i = 0; i < S1C_VOICES; ++i)
        if (part.e.v[i].root == note && part.e.v[i].stage == 1) return 1;
    return 0;
}

static int sounding_key_down(void)
{
    float level, modulation;
    unsigned state, down = 0;
    return s1_part_voice_view(&part, &level, &modulation, &state, &down) && down;
}

static void check_damper_notes(void)
{
    s1_part_init(&part);
    s1_part_bind(&part, arena);
    s1c_front_set(&part.e, 20, 1.0f);  /* Mono */
    s1_part_render(&part, L, R, 1);
    s1_part_param(&part, 1, 1.0f);
    s1_part_note(&part, 60, 100);
    s1_part_note(&part, 60, 0);
    check_damper("mono release sustains", note_gated(60) && !sounding_key_down());
    s1_part_note(&part, 62, 100);
    check_damper("mono next key is physical", note_gated(62) && sounding_key_down());
    s1_part_param(&part, 1, 0.0f);
    check_damper("mono pedal lift keeps key", note_gated(62));
    s1_part_note(&part, 62, 0);
    check_damper("mono no released-key fallback", !note_gated(60) && !note_gated(62));

    s1_part_param(&part, 1, 1.0f);
    s1_part_note(&part, 60, 100);
    s1_part_note(&part, 62, 100);
    s1_part_note(&part, 62, 0);
    check_damper("mono falls back to held key", note_gated(60) && sounding_key_down());
    s1_part_note(&part, 60, 0);
    s1_part_param(&part, 1, 0.0f);
    check_damper("mono lift releases final key", !note_gated(60) && !note_gated(62));

    s1_part_init(&part);
    s1_part_bind(&part, arena);
    s1_part_param(&part, 1, 1.0f);
    s1_part_note(&part, 60, 100);
    s1_part_note(&part, 60, 0);
    for (int note = 61; note <= 60 + S1C_VOICES; ++note)
        s1_part_note(&part, (unsigned)note, 100);
    check_damper("poly voice really stolen", !note_gated(60) && note_gated(60 + S1C_VOICES));
    s1_part_note(&part, 61, 0);
    s1_part_param(&part, 1, 0.0f);
    check_damper("poly lift releases only own", !note_gated(61) && note_gated(60 + S1C_VOICES));
}

static void check(const char *name, double lo, double hi, int up)
{
    int ok = up ? hi > lo * 1.05 : hi < lo * 0.95;
    printf("s1c fx control %-16s low %.3g high %.3g (%s) %s\n", name, lo, hi, up ? "up" : "down", ok ? "ok" : "FAIL");
    fails += !ok;
}

int main(void)
{
    static float ref[N];
    double a, b;
    render(S1C_P_RVMIX, 0.1f, S1C_P_RVON, 1.0f); a = tail(); render(S1C_P_RVMIX, 0.8f, S1C_P_RVON, 1.0f); b = tail(); check("reverb mix", a, b, 1);
    render(S1C_P_RVFB, 0.5f, S1C_P_RVON, 1.0f); a = tail(); render(S1C_P_RVFB, 0.95f, S1C_P_RVON, 1.0f); b = tail(); check("reverb size", a, b, 1);
    render(S1C_P_RVHP, 80.0f, S1C_P_RVON, 1.0f); a = tail(); render(S1C_P_RVHP, 2000.0f, S1C_P_RVON, 1.0f); b = tail(); check("reverb lo-cut", a, b, 0);
    render(S1C_P_DLMIX, 0.1f, S1C_P_DLON, 1.0f); a = tail(); render(S1C_P_DLMIX, 0.8f, S1C_P_DLON, 1.0f); b = tail(); check("delay mix", a, b, 1);
    render(S1C_P_DLFB, 0.1f, S1C_P_DLON, 1.0f); a = tail(); render(S1C_P_DLFB, 0.8f, S1C_P_DLON, 1.0f); b = tail(); check("delay feedback", a, b, 1);
    render(S1C_P_DLT, 0.1f, S1C_P_DLON, 1.0f); a = first_echo(); render(S1C_P_DLT, 0.4f, S1C_P_DLON, 1.0f); b = first_echo(); check("delay time", a, b, 1);
    render(S1C_P_PHMIX, 0.0f, 0, 0); memcpy(ref, L, sizeof ref);
    render(S1C_P_PHMIX, 0.3f, 0, 0); a = diff_from(ref); render(S1C_P_PHMIX, 1.0f, 0, 0); b = diff_from(ref); check("phaser mix", a, b, 1);
    render(S1C_P_BCSR, 48000.0f, 0, 0); memcpy(ref, L, sizeof ref);
    render(S1C_P_BCSR, 16000.0f, 0, 0); a = diff_from(ref); render(S1C_P_BCSR, 3000.0f, 0, 0); b = diff_from(ref); check("crush (clock down)", a, b, 1);
    render(S1C_P_WIDEN, 0.1f, 0, 0); a = side(); render(S1C_P_WIDEN, 1.0f, 0, 0); b = side(); check("widen", a, b, 1);
    render(S1C_P_PANA, 0.1f, S1C_P_PANF, 4.0f); a = panvar(); render(S1C_P_PANA, 1.0f, S1C_P_PANF, 4.0f); b = panvar(); check("auto-pan amount", a, b, 1);
    render(S1C_P_MVOL, 0.3f, 0, 0); a = energy(0, NOTE); render(S1C_P_MVOL, 1.2f, 0, 0); b = energy(0, NOTE); check("master volume", a, b, 1);
    check_pitch_controls();
    check_damper_notes();
    printf("s1c controls: %d failed\n", fails);
    return fails != 0;
}
