/* SPDX-License-Identifier: GPL-3.0-only */
/* Whole-engine idle/wake contract for both real Synth One owners. The runner
 * compares audio, events, meters and DSP checkpoints with silent advance off.
 * Audible assertions also reject a renderer that never wakes. */
#define main simulator_main
#include "../../host/x0x_host.c"
#undef main
#include "app/s1c_part.h"

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "%s:%d: CHECK(%s) at s1_idle_frame %llu\n", __FILE__, __LINE__, #x, \
            (unsigned long long)s1_idle_frame); exit(1); } } while (0)

static FILE *trace;
static uint64_t s1_idle_frame;
static int recording, registering = -1;
static unsigned quiet_mask;
static s1_dry_part *owner[2];
static unsigned on_count[2], off_count[2], heard[2], final_heard;
static uint64_t on_frame[2][64];

static void write_trace(const void *data, size_t bytes)
{
    if (recording) CHECK(fwrite(data, 1, bytes, trace) == bytes);
}

static unsigned owner_index(s1_dry_part *part)
{
    for (unsigned v = 0; v < 2; ++v) if (owner[v] == part) return v;
    CHECK(registering >= 0 && registering < 2 && !owner[registering]);
    owner[registering] = part;
    return (unsigned)registering;
}

void __real_s1_part_render(s1_dry_part *, float *, float *, unsigned);
void __wrap_s1_part_render(s1_dry_part *part, float *left, float *right, unsigned frames)
{
    unsigned v = owner_index(part);
    __real_s1_part_render(part, left, right, frames);
    uint32_t header[] = {0x5331524eu, v, frames};
    write_trace(header, sizeof header);
    write_trace(left, frames * sizeof *left);
    write_trace(right, frames * sizeof *right);
    for (unsigned i = 0; i < frames; ++i) {
        CHECK(isfinite(left[i]) && isfinite(right[i]));
        unsigned audible = left[i] != 0.0f || right[i] != 0.0f;
        heard[v] |= audible;
        CHECK(!(quiet_mask & (1u << v)) || !audible);
    }
}

int __real_s1_part_note(s1_dry_part *, unsigned, unsigned);
int __wrap_s1_part_note(s1_dry_part *part, unsigned key, unsigned velocity)
{
    unsigned v = owner_index(part);
    uint32_t event[] = {0x53314556u, v, key, velocity};
    write_trace(event, sizeof event);
    write_trace(&s1_idle_frame, sizeof s1_idle_frame);
    if (velocity) {
        if (on_count[v] < 64) on_frame[v][on_count[v]] = s1_idle_frame;
        ++on_count[v];
    } else ++off_count[v];
    return __real_s1_part_note(part, key, velocity);
}

static void render_block(unsigned n)
{
    int32_t samples[512];
    CHECK(n && n <= 256);
    now_ms = (uint32_t)(s1_idle_frame * 1000u / 44100u);
    engine_render(samples, n);
    uint32_t header[] = {0x53314f55u, n};
    write_trace(header, sizeof header);
    write_trace(samples, 2u * n * sizeof *samples);
    for (unsigned i = 0; i < 2u * n; ++i) {
        final_heard |= samples[i] != 0;
        CHECK(quiet_mask != 3u || !samples[i]);
    }
    for (unsigned i = 0; i < NPARTS; ++i) {
        uint16_t peak = eng_peak[i];
        write_trace(&peak, sizeof peak);
    }
    s1_idle_frame += n;
}

static void render_frames(unsigned n, unsigned quantum)
{
    while (n) {
        unsigned count = n < quantum ? n : quantum;
        render_block(count);
        n -= count;
    }
}

static void reset_heard(void)
{
    heard[0] = heard[1] = final_heard = 0;
}

static void checkpoint(const char *name)
{
    uint32_t header[] = {0x53315354u, (uint32_t)strlen(name)};
    write_trace(header, sizeof header);
    write_trace(name, strlen(name));
    write_trace(&s1_idle_frame, sizeof s1_idle_frame);
    for (unsigned v = 0; v < 2; ++v) {
        s1c state = owner[v]->e;
        /* Pointers are process-local; every pointed-to mutable effect bank is
         * written below. Keep the numerical state, including signed zeros. */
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
        write_trace(&state, sizeof state);
        write_trace(owner[v]->arena, S1C_ARENA_BYTES);
        write_trace(owner[v]->wbuf, sizeof owner[v]->wbuf);
        CHECK(owner[v]->delay_spare);
        write_trace(owner[v]->delay_spare, S1C_DLY_WORDS * sizeof(uint16_t));
    }
    write_trace(eng_scope, sizeof eng_scope);
    uint32_t scope_write = eng_scope_w;
    write_trace(&scope_write, sizeof scope_write);
    printf("checkpoint %s s1_idle_frame=%llu offset=%ld\n", name,
           (unsigned long long)s1_idle_frame, ftell(trace));
}

static void setup(unsigned scenario, unsigned voice)
{
    recording = 0;
    quiet_mask = 0;
    s1_idle_frame = 0;
    mi_r = mi_w = 0;
    boot();
    engine_guard_enable(0);
    engine_usb_full(0);
    CHECK(plat_cpu2_set(0) == 0); /* native worker timing has a separate harness */
    seq_stop(&seq);
    seq.bpm = 120.0f;
    for (unsigned v = 0; v < 2; ++v) {
        registering = (int)v;
        CHECK(engine_bass_select_preset(v, ORIGINAL_SOUND_SYNTHONE, 0, &proj.sound) == 0);
        for (unsigned i = 0; i < 1024 && engine_bass_preset_pending(v); ++i) render_block(256);
        CHECK(!engine_bass_preset_pending(v));
        CHECK(engine_bass_bank(v) == ORIGINAL_SOUND_SYNTHONE && owner[v]);
    }
    registering = -1;
    CHECK(owner[0] != owner[1] && !engine_bass_keys_held());
    quiet_mask = 3;
    render_frames(4096, 256);
    memset(on_count, 0, sizeof on_count);
    memset(off_count, 0, sizeof off_count);
    reset_heard();
    recording = 1;
    uint32_t header[] = {0x53314341u, scenario, voice};
    write_trace(header, sizeof header);
}

static void midi(unsigned voice, unsigned status, unsigned a, unsigned b)
{
    status |= seq.ch[TRK_BASS0 + voice];
    host_midi_put((status >> 4) | (status << 8) | (a << 16) | (b << 24));
}

static void edit(unsigned voice, unsigned id, float physical)
{
    s1_patch_value value;
    CHECK(engine_s1_patch_read(voice, id, &value));
    int slot = s1_patch_slot(id);
    unsigned position;
    if (slot >= 0) {
        const s1_patch_descriptor *d = s1_patch_at((unsigned)slot);
        position = (unsigned)((physical - d->minimum) * S1_PATCH_STEPS /
                              (d->maximum - d->minimum) + 0.5f);
    } else position = s1_extra_position(id, physical);
    CHECK(engine_s1_patch_set(voice, value.revision, id, position) == S1_EDIT_QUEUED);
    render_block(256);
    CHECK(!engine_s1_patch_pending());
}

static void cold_wake(unsigned v)
{
    setup(0, v);
    static const unsigned gaps[] = {1, 7, 8, 13, 64, 127, 255, 256, 511, 512, 1023};
    for (unsigned i = 0; i < sizeof gaps / sizeof *gaps; ++i) render_frames(gaps[i], 256);
    render_frames(16384, 256);
    CHECK(!on_count[0] && !on_count[1] && !heard[0] && !heard[1]);
    checkpoint("cold-idle");
    unsigned before = on_count[v];
    engine_bass_on_velocity(v, 48 + 7 * v, 0, 0, 100);
    CHECK(on_count[v] == before && !(engine_bass_keys_held() & (1u << v)));
    quiet_mask = 1u << (v ^ 1u);
    render_block(1);
    CHECK(on_count[v] == before + 1 && (engine_bass_keys_held() & (1u << v)));
    render_frames(255, 127);
    CHECK(heard[v] && final_heard && !heard[v ^ 1u]);
    render_frames(2048, 256);
    checkpoint("queued-key-woke");
    engine_bass_off(v);
    render_block(13);
    CHECK(!(engine_bass_keys_held() & (1u << v)) && off_count[v]);
    checkpoint("queued-key-released");
    printf("PASS owner %c cold idle and queued first-block wake\n", 'A' + v);
}

static void damper_and_tail(unsigned v)
{
    setup(1, v);
    edit(v, 29, .004f); /* minimum amp release: distinguish the effect tail */
    edit(v, S1_EXTRA_TEMPO_SYNC, 0.0f);
    edit(v, S1C_P_DLON, 1.0f);
    edit(v, S1C_P_DLT, .08f);
    edit(v, S1C_P_DLFB, .75f);
    edit(v, S1C_P_DLMIX, .6f);
    edit(v, S1C_P_RVON, 1.0f);
    edit(v, S1C_P_RVMIX, .5f);
    render_frames(8192, 256);
    quiet_mask = 1u << (v ^ 1u);
    midi(v, 0x90, 60 + v, 105);
    render_frames(8192, 256);
    CHECK(heard[v] && final_heard);
    midi(v, 0xb0, 64, 127);
    render_block(7);
    midi(v, 0x80, 60 + v, 0);
    render_block(1);
    CHECK(!(engine_bass_keys_held() & (1u << v)) && owner[v]->e.damper);
    reset_heard();
    render_frames(8192, 127);
    unsigned sustained = 0;
    for (unsigned i = 0; i < S1C_VOICES; ++i) sustained |= owner[v]->e.v[i].sustained;
    CHECK(sustained && s1_part_active(owner[v]) && heard[v] && final_heard);
    checkpoint("damper-holds-released-key");
    midi(v, 0xb0, 64, 0);
    reset_heard();
    render_block(13);
    CHECK(!owner[v]->e.damper && heard[v]);
    for (unsigned i = 0; i < 1024 && s1_part_active(owner[v]); ++i) render_block(64);
    CHECK(!s1_part_active(owner[v]) && !(engine_bass_keys_held() & (1u << v)));
    reset_heard();
    render_frames(4096, 127);
    CHECK(heard[v] && final_heard && !heard[v ^ 1u]);
    checkpoint("effect-tail-with-no-voices");
    printf("PASS owner %c damper, release, and audible effect tail after voices end\n", 'A' + v);
}

static void idle_arp_set(unsigned voice, unsigned field, int value)
{
    engine_arp_settings cfg;
    CHECK(engine_arp_settings_read(voice, &cfg));
    CHECK(engine_arp_set(voice, cfg.revision, field, value) == S1_EDIT_QUEUED);
    render_block(256);
}

static void arp_rest(unsigned voice, unsigned step)
{
    engine_arp_steps steps;
    CHECK(engine_arp_steps_read(voice, &steps));
    CHECK(engine_arp_step_set(voice, steps.revision, step, ARP_S_ON, 0) == S1_EDIT_QUEUED);
    render_block(256);
}

static void arp_idle_restart(unsigned v)
{
    setup(2, v);
    edit(v, 29, .004f);
    edit(v, S1C_P_DLON, 0.0f);
    edit(v, S1C_P_RVON, 0.0f);
    edit(v, S1C_P_WIDEN, 0.0f);
    idle_arp_set(v, ARP_F_MODE, ARP_SEQ);
    idle_arp_set(v, ARP_F_SPEED, 9);
    idle_arp_set(v, ARP_F_LENGTH, 4);
    idle_arp_set(v, ARP_F_GATE, 50);
    arp_rest(v, 0);
    arp_rest(v, 2);
    idle_arp_set(v, ARP_F_ON, 1);
    render_frames(16384, 127);
    CHECK(!on_count[v] && !heard[v]);
    checkpoint("arp-enabled-with-no-keys");
    const unsigned period = engine_arp_step_frames(seq_tempo(&seq), 9);
    for (unsigned pass = 0; pass < 2; ++pass) {
        unsigned before = on_count[v];
        uint64_t pressed = s1_idle_frame;
        quiet_mask = 1u << (v ^ 1u);
        reset_heard();
        midi(v, 0x90, 60 + 7 * pass, 100);
        render_block(1);
        /* Step zero is a rest: a held owner must wake later with no voice now. */
        CHECK((engine_bass_keys_held() & (1u << v)) && !s1_part_active(owner[v]));
        CHECK(on_count[v] == before);
        render_frames(4u * period, 1);
        CHECK(on_count[v] == before + 2 && heard[v] && final_heard);
        CHECK(on_frame[v][before] == pressed + period);
        CHECK(on_frame[v][before + 1] == pressed + 3u * period);
        checkpoint(pass ? "arp-restart-after-idle" : "arp-wake-after-rest");
        midi(v, 0x80, 60 + 7 * pass, 0);
        render_block(1);
        CHECK(!(engine_bass_keys_held() & (1u << v)));
        unsigned ended = on_count[v];
        render_frames(44100, 256);
        CHECK(on_count[v] == ended && !s1_part_active(owner[v]));
        quiet_mask = 3;
        reset_heard();
        render_frames(4096, 127);
        CHECK(!heard[0] && !heard[1]);
    }
    printf("PASS owner %c arp no-key idle, silent held rest, exact event frames and restart\n", 'A' + v);
}

int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    trace = fopen(argv[1], "wb");
    CHECK(trace);
    for (unsigned v = 0; v < 2; ++v) {
        cold_wake(v);
        damper_and_tail(v);
        arp_idle_restart(v);
    }
    CHECK(!fclose(trace));
    puts("s1c-idle-engine: PASS");
    return 0;
}
