/* SPDX-License-Identifier: GPL-3.0-only */
/* Production physical scanner, command queue, MIDI, DSP and project storage.
 * Host ADC/storage substitutes do not assert device timing or hardware behavior. */
#define main simulator_main
#include "../../host/x0x_host.c"
#undef main
#include <math.h>
#include "app/s1c_part.h"

/* Observe the real owner at the public wheel entry; all work remains real. */
static s1_dry_part *wheel_part;
void __real_s1_part_mod(s1_dry_part *, int);
void __wrap_s1_part_mod(s1_dry_part *part, int position)
{ wheel_part = part; __real_s1_part_mod(part, position); }

static struct { uint32_t frames; int32_t wheel[2]; uint16_t wheel_mod_seq; } fm1_in;
static int clamp(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }
uint8_t smk_clip_mode_on(void) { return 0; }
#include "smk_wheels.inc"

static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); exit(1); } } while (0)
/* Stable public route field and choices; the first three preserve the app. */
enum { MOD_ROUTE = 150, MOD_OFF = 0, MOD_CUTOFF = 1, MOD_LFO1 = 2, MOD_LFO2 = 3, MOD_BALANCE = 6 };
static void audio(void) { int32_t pcm[512]; engine_render(pcm, 256); }
static void settle(void) { for (unsigned n = 0; n < 12; ++n) audio(); }
static s1_patch_value patch(unsigned voice, unsigned id)
{ s1_patch_value v; CHECK(engine_s1_patch_read(voice, id, &v)); return v; }
static void physical(int mod)
{ fm1_in.frames += 400; fm1_in.wheel[0] = 550; fm1_in.wheel[1] = mod; ++fm1_in.wheel_mod_seq; smk_wheels(); }
static void midi(unsigned source, unsigned voice, unsigned value)
{
    unsigned status = 0xb0u | (2u + voice);
    min_q[mi_w++ % MQ] = (status >> 4) | (source << 4) | (status << 8) | (1u << 16) | (value << 24);
    audio();
}
static void select_init(unsigned voice)
{
    CHECK(engine_bass_select_preset((int)voice, ORIGINAL_SOUND_SYNTHONE, 0, &proj.sound) == 0);
    settle();
    CHECK(!engine_bass_preset_pending((int)voice));
}
static void edit(unsigned voice, unsigned id, unsigned position)
{
    s1_patch_value before = patch(voice, id);
    CHECK(engine_s1_patch_set(voice, before.revision, id, position) == S1_EDIT_QUEUED);
    CHECK(patch(voice, id).physical == before.physical);
    audio();
    if (patch(voice, id).position != position)
        fprintf(stderr, "edit id=%u got position=%u physical=%g expected position=%u\n",
                id, patch(voice, id).position, patch(voice, id).physical, position);
    CHECK(patch(voice, id).position == position);
}
static void close_to(float actual, float want)
{
    if (fabsf(actual - want) > 0.00002f * (fabsf(want) + 1.0f))
        fprintf(stderr, "actual %.9g expected %.9g\n", actual, want);
    CHECK(fabsf(actual - want) <= 0.00002f * (fabsf(want) + 1.0f));
}

int main(int argc, char **argv)
{
    CHECK(argc == 2);
    unsigned voice = (unsigned)atoi(argv[1]), peer = voice ^ 1u;
    CHECK(voice < 2);
    load_force = 0; boot(); settle();
    select_init(voice); select_init(peer);
    seq.ch[PART_909] = 9; seq.ch[PART_808] = 10; seq.ch[PART_BRK] = 11;
    seq.ch[PART_303A] = 2; seq.ch[PART_303B] = 3;
    ui.view = V_PART; ui.part = (uint8_t)(PART_303A + voice);
    sound_t old_sound = proj.sound;
    float original_cut = patch(voice, 16).physical, peer_cut = patch(peer, 16).physical;
    physical(615); audio();
    CHECK(patch(voice, 16).physical == original_cut);
    /* App CC1 is q/127, then cutoff = 3*120*(7600/120)^(1-q/127), clamped.
     * A no-op mod path, reversed direction or linear knob law fails this. */
    physical(485); audio();
    close_to(patch(voice, 16).physical, 360.0f);
    CHECK(patch(peer, 16).physical == peer_cut);
    CHECK(!memcmp(&old_sound, &proj.sound, sizeof old_sound));
    CHECK(patch(voice, MOD_ROUTE).position == MOD_CUTOFF);
    CHECK(engine_bass_mod_param((int)voice) >= 0);
    physical(615); audio();
    close_to(patch(voice, 16).physical, 22050.0f);
    for (unsigned source = 0; source < 3; ++source) {
        midi(source, voice, 127); close_to(patch(voice, 16).physical, 360.0f);
        midi(source, voice, 64); close_to(patch(voice, 16).physical, 2818.5493f);
        midi(source, voice, 0); close_to(patch(voice, 16).physical, 22050.0f);
    }
    CHECK(!memcmp(&old_sound, &proj.sound, sizeof old_sound));

    edit(voice, 139, 0); /* INIT starts with tempo sync enabled. */
    edit(voice, MOD_ROUTE, MOD_LFO1);
    CHECK(patch(peer, MOD_ROUTE).position == MOD_CUTOFF);
    float lfo_before = patch(voice, 15).physical;
    audio(); CHECK(patch(voice, 15).physical == lfo_before);
    for (unsigned source = 0; source < 3; ++source) {
        midi(source, voice, 0); close_to(patch(voice, 15).physical, 0.00052083333f);
        midi(source, voice, 64); close_to(patch(voice, 15).physical, 14.422597f);
        midi(source, voice, 127); close_to(patch(voice, 15).physical, 80.0f);
    }
    edit(voice, 139, 1);
    edit(voice, 64, 76); /* 120.087 BPM, below the original 80-Hz endpoint rounding edge. */
    float bpm = patch(voice, 64).physical;
    midi(0, voice, 0); close_to(patch(voice, 15).physical, bpm / 1920.0f);
    midi(0, voice, 64); close_to(patch(voice, 15).physical, bpm / 60.0f);
    midi(0, voice, 127); close_to(patch(voice, 15).physical, bpm * 0.4f);
    edit(voice, 139, 0);
    float peer_lfo = patch(peer, 47).physical;
    edit(voice, MOD_ROUTE, MOD_LFO2);
    midi(0, voice, 127); close_to(patch(voice, 47).physical, 80.0f);
    CHECK(patch(peer, 47).physical == peer_lfo);

    edit(voice, MOD_ROUTE, MOD_BALANCE);
    CHECK(patch(voice, 2).physical == 0.5f);
    midi(0, voice, 0); close_to(patch(voice, 2).physical, 0.0f);
    physical(485); audio(); close_to(patch(voice, 2).physical, 1.0f);
    CHECK(patch(peer, 2).physical == 0.5f);
    edit(voice, 2, 32); /* A real knob edit takes back the heard target. */
    CHECK(engine_bass_mod_value((int)voice, engine_bass_mod_param((int)voice)) < 0);
    physical(485); audio(); close_to(patch(voice, 2).physical, 32.0f / 127.0f);
    physical(615); audio(); close_to(patch(voice, 2).physical, 0.0f);

    /* A saved extension edit cannot hide the current wheel value from the
     * editor; its next relative turn must start at the heard position. */
    edit(voice, MOD_ROUTE, 12); /* noise volume, native ID12 */
    edit(voice, 12, 32);
    midi(0, voice, 127);
    close_to(patch(voice, 12).physical, 0.25f);
    CHECK(patch(voice, 12).position == 127);
    /* CRUSH RATE is the sole native target with a legacy R_ENG knob. Its
     * direction is the inverse of physical Hz and must follow the heard value. */
    pref_t crush = PR(R_ENG, T_303, voice, ORIGINAL_SYNTHONE_CRUSH);
    edit(voice, MOD_ROUTE, 29);
    midi(0, voice, 37);
    CHECK(pref_get(crush) == 90);
    close_to(wheel_part->e.t[34], 2048.0f + 45952.0f * 37.0f / 127.0f);
    pref_set(crush, 91);
    CHECK(pref_get(crush) == 91); /* queued ownership changes atomically */
    audio();
    CHECK(engine_bass_mod_value((int)voice, engine_bass_mod_param((int)voice)) < 0);
    close_to(wheel_part->e.t[34], s1_part_crush_hz(91.0f / 127.0f));
    edit(voice, 12, 64); /* unrelated editor movement cannot reclaim the clock */
    close_to(wheel_part->e.t[34], s1_part_crush_hz(91.0f / 127.0f));
    edit(voice, MOD_ROUTE, MOD_BALANCE);

    edit(voice, MOD_ROUTE, MOD_OFF);
    float before_off = patch(voice, 2).physical;
    midi(0, voice, 127); physical(485); audio();
    CHECK(patch(voice, 2).physical == before_off && engine_bass_mod_param((int)voice) < 0);
    edit(voice, MOD_ROUTE, MOD_LFO2);
    sound_t saved = proj.sound;
    CHECK(engine_bass_sound_validate(&saved) == 0);
    CHECK(project_save() == 0);
    select_init(voice);
    CHECK(patch(voice, MOD_ROUTE).position == MOD_CUTOFF);
    CHECK(patch(voice, 16).physical == original_cut); /* held wheel never touches new preset */
    physical(485); audio(); CHECK(patch(voice, 16).physical == original_cut);
    CHECK(project_load() == 0);
    engine_apply_sound(&proj.sound); audio();
    CHECK(!memcmp(&saved, &proj.sound, sizeof saved));
    CHECK(patch(voice, MOD_ROUTE).position == MOD_LFO2 && patch(peer, MOD_ROUTE).position == MOD_CUTOFF);
    midi(0, voice, 127); close_to(patch(voice, 47).physical, 80.0f);
    CHECK(!memcmp(&saved, &proj.sound, sizeof saved));

    /* Old untouched 32-byte cells remain byte-identical and use the preset route.
     * Invalid metadata is refused before it can become a native DSP index. */
    engine_project_hold(1);
    proj.sound = old_sound;
    engine_apply_sound(&proj.sound);
    engine_project_release(); audio();
    CHECK(!memcmp(&old_sound, &proj.sound, sizeof old_sound));
    CHECK(patch(voice, MOD_ROUTE).position == MOD_CUTOFF);
    CHECK(engine_bass_mod_value((int)voice, engine_bass_mod_param((int)voice)) < 0);
    s1_patch_value owner = patch(voice, MOD_ROUTE);
    CHECK(engine_s1_patch_set(voice, owner.revision, MOD_ROUTE, 255) == S1_EDIT_REJECTED);
    CHECK(engine_s1_patch_set(peer, owner.revision, MOD_ROUTE, MOD_OFF) == S1_EDIT_REJECTED);
    saved.v[T_303][voice][25] |= 0x80;
    ((uint8_t *)s1_sound_extra(&saved, voice))[33] = 255;
    CHECK(engine_bass_sound_validate(&saved) == -9);

    /* Real scanner REC creates a serializable wheel lane; playback changes the
     * current route, then stop/clear restore the live wheel or a taking-over knob. */
    edit(voice, MOD_ROUTE, MOD_BALANCE);
    memset(proj.arr.lane, 0, sizeof proj.arr.lane);
    seq.clk_src = SEQ_CLK_AUTO; ui.rec = 1; seq_start(&seq); settle();
    physical(615); audio();
    for (unsigned move = 0; move < 8; ++move) {
        physical(move & 1 ? 550 : 485);
        for (unsigned n = 0; n < 24; ++n) audio();
    }
    physical(615); audio(); ui.rec = 0;
    int mod = engine_bass_mod_param((int)voice), part = PART_303A + (int)voice;
    int lane = motion_find(proj.arr.lane, seq.ppat[part], part, T_303, (int)voice, mod);
    CHECK(lane >= 0);
    int recorded = 0, heard = 0;
    for (unsigned n = 0; n < NSTEPS; ++n)
        recorded |= proj.arr.lane[lane].val[n] != MOT_NONE && proj.arr.lane[lane].val[n] > 64;
    CHECK(recorded);
    for (unsigned n = 0; n < 500; ++n) { audio(); heard |= patch(voice, 2).physical > 0.5f; }
    CHECK(heard);
    seq_stop(&seq); settle();
    close_to(patch(voice, 2).physical, 0.0f);
    lane_t recorded_lane = proj.arr.lane[lane];
    CHECK(project_save() == 0);
    engine_motion_clear(lane); audio();
    edit(voice, MOD_ROUTE, MOD_OFF);
    CHECK(project_load() == 0);
    engine_apply_sound(&proj.sound); audio();
    CHECK(patch(voice, MOD_ROUTE).position == MOD_BALANCE);
    CHECK(!memcmp(&recorded_lane, &proj.arr.lane[lane], sizeof recorded_lane));
    seq_start(&seq); settle();
    heard = 0;
    for (unsigned n = 0; n < 500; ++n) { audio(); heard |= patch(voice, 2).physical > 0.5f; }
    CHECK(heard);
    edit(voice, 2, 32);
    for (unsigned n = 0; n < 8; ++n) {
        audio(); close_to(patch(voice, 2).physical, 32.0f / 127.0f);
    }
    engine_motion_clear(lane); audio();
    CHECK(!proj.arr.lane[lane].used);
    close_to(patch(voice, 2).physical, 32.0f / 127.0f);
    seq_stop(&seq); settle();

    /* The same legacy knob must stop the virtual wheel lane's current ramp. */
    edit(voice, MOD_ROUTE, 29);
    proj.arr.lane[lane] = recorded_lane;
    seq_start(&seq); settle();
    for (unsigned n = 0; n < 50; ++n) audio();
    int heard_crush = (int)((48000.0f - wheel_part->e.t[34]) * (127.0f / 45952.0f) + .5f);
    CHECK(pref_get(crush) == heard_crush);
    pref_set(crush, 47);
    CHECK(pref_get(crush) == 47);
    for (unsigned n = 0; n < 8; ++n) {
        audio(); close_to(wheel_part->e.t[34], s1_part_crush_hz(47.0f / 127.0f));
    }
    engine_motion_clear(lane); audio();
    close_to(wheel_part->e.t[34], s1_part_crush_hz(47.0f / 127.0f));
    seq_stop(&seq); settle();

    /* Turning routing OFF during a gesture must not record parameter -1/255. */
    physical(485); audio();
    ui.rec = 1; seq_start(&seq); settle();
    edit(voice, MOD_ROUTE, MOD_OFF);
    lane_t before_off_lanes[NLANE];
    memcpy(before_off_lanes, proj.arr.lane, sizeof before_off_lanes);
    physical(550); audio();
    CHECK(!memcmp(before_off_lanes, proj.arr.lane, sizeof before_off_lanes));
    physical(615); audio();
    CHECK(!memcmp(before_off_lanes, proj.arr.lane, sizeof before_off_lanes));
    ui.rec = 0; seq_stop(&seq); settle();
    printf("PASS Synth One mod routing part=%u checks=%u physical/MIDI/preset/custom/OFF/knob/project/legacy/invalid/REC/playback/stop/clear\n",voice,checks);
    return 0;
}
