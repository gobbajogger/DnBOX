/* SPDX-License-Identifier: GPL-3.0-only */
#include <stddef.h>

/* The first byte is the factory ID, family marker (255), or bank marker (254).
 * The next byte packs the label offset's high nibble and the unit's low nibble.
 * The final byte holds the label offset's low eight bits. */
enum { S1_UI_SWITCH = 8, S1_UI_DB, S1_UI_LFO, S1_UI_ROUTE, S1_UI_FILTER, S1_UI_BPM, S1_UI_WHEEL };
enum { S1_UI_GROUPS = 16, S1_UI_ARP = 14, S1_UI_SOUND = 15 };
#define S1_EDITOR_CONTROLS(GROUP, BANK, CONTROL) \
    GROUP(0, oscillators) \
    BANK(0, osc_1) \
    CONTROL(0, X0X_U_PCT, morph) \
    CONTROL(3, X0X_U_ST, tune) \
    CONTROL(5, X0X_U_PCT, level) \
    BANK(1, osc_2) \
    CONTROL(1, X0X_U_PCT, morph) \
    CONTROL(4, X0X_U_ST, tune) \
    CONTROL(6, X0X_U_PCT, level) \
    CONTROL(30, X0X_U_HZ, detune) \
    BANK(2, osc_mix) \
    CONTROL(2, X0X_U_PCT, balance) \
    CONTROL(31, X0X_U_RATIO, pitch) \
    CONTROL(146, S1_UI_SWITCH, bandlimit) \
    GROUP(1, sub_fm_noise) \
    BANK(3, sub) \
    CONTROL(7, X0X_U_PCT, level) \
    CONTROL(8, S1_UI_SWITCH, low_oct) \
    CONTROL(9, S1_UI_SWITCH, square) \
    BANK(4, fm_noise) \
    CONTROL(10, X0X_U_PCT, fm_level) \
    CONTROL(11, X0X_U_NONE, fm_depth) \
    CONTROL(12, X0X_U_PCT, noise) \
    GROUP(2, voicing) \
    BANK(5, voice) \
    CONTROL(20, S1_UI_SWITCH, mono) \
    CONTROL(120, S1_UI_SWITCH, legato) \
    CONTROL(21, X0X_U_S, glide) \
    CONTROL(148, X0X_U_ST, transpose) \
    BANK(6, tuning) \
    CONTROL(143, X0X_U_HZ, a4) \
    CONTROL(141, X0X_U_ST, bend_down) \
    CONTROL(142, X0X_U_ST, bend_up) \
    CONTROL(144, X0X_U_S, smooth) \
    GROUP(3, filter) \
    BANK(7, filter) \
    CONTROL(16, X0X_U_HZ, cutoff) \
    CONTROL(17, X0X_U_PCT, resonance) \
    CONTROL(19, X0X_U_PCT, env_depth) \
    CONTROL(115, S1_UI_FILTER, type) \
    BANK(8, filter_mix) \
    CONTROL(18, X0X_U_PCT, mix) \
    CONTROL(149, X0X_U_PCT, key_track) \
    GROUP(4, envelopes) \
    BANK(9, filter_adsr) \
    CONTROL(22, X0X_U_S, attack) \
    CONTROL(23, X0X_U_S, decay) \
    CONTROL(24, X0X_U_PCT, sustain) \
    CONTROL(25, X0X_U_S, release) \
    BANK(10, amp_adsr) \
    CONTROL(26, X0X_U_S, attack) \
    CONTROL(27, X0X_U_S, decay) \
    CONTROL(28, X0X_U_PCT, sustain) \
    CONTROL(29, X0X_U_S, release) \
    GROUP(5, lfos) \
    BANK(11, lfo_1) \
    CONTROL(13, S1_UI_LFO, shape) \
    CONTROL(14, X0X_U_PCT, amount) \
    CONTROL(15, X0X_U_HZ, rate) \
    BANK(12, lfo_2) \
    CONTROL(45, S1_UI_LFO, shape) \
    CONTROL(46, X0X_U_PCT, amount) \
    CONTROL(47, X0X_U_HZ, rate) \
    BANK(28, mod_wheel) \
    CONTROL(S1_EXTRA_MOD_ROUTE, S1_UI_WHEEL, target) \
    GROUP(6, lfo_routing) \
    BANK(13, lfo_filter) \
    CONTROL(48, S1_UI_ROUTE, cutoff) \
    CONTROL(49, S1_UI_ROUTE, resonance) \
    CONTROL(56, S1_UI_ROUTE, envelope) \
    CONTROL(52, S1_UI_ROUTE, decay) \
    BANK(14, lfo_osc) \
    CONTROL(50, S1_UI_ROUTE, balance) \
    CONTROL(55, S1_UI_ROUTE, detune) \
    CONTROL(57, S1_UI_ROUTE, pitch) \
    CONTROL(54, S1_UI_ROUTE, fm) \
    BANK(15, lfo_effects) \
    CONTROL(51, S1_UI_ROUTE, room_mix) \
    CONTROL(53, S1_UI_ROUTE, noise) \
    CONTROL(58, S1_UI_ROUTE, crush) \
    CONTROL(59, S1_UI_ROUTE, tremolo) \
    GROUP(7, output) \
    BANK(16, output) \
    CONTROL(32, X0X_U_GAIN, level) \
    CONTROL(34, X0X_U_HZ, crush_rate) \
    BANK(17, auto_pan) \
    CONTROL(35, X0X_U_PCT, amount) \
    CONTROL(36, X0X_U_HZ, rate) \
    CONTROL(121, X0X_U_PCT, width) \
    GROUP(8, room) \
    BANK(18, room) \
    CONTROL(37, S1_UI_SWITCH, on) \
    CONTROL(38, X0X_U_PCT, feedback) \
    CONTROL(39, X0X_U_HZ, high_pass) \
    CONTROL(40, X0X_U_PCT, mix) \
    GROUP(9, delay) \
    BANK(19, delay) \
    CONTROL(41, S1_UI_SWITCH, on) \
    CONTROL(42, X0X_U_PCT, feedback) \
    CONTROL(43, X0X_U_S, time) \
    CONTROL(44, X0X_U_PCT, mix) \
    BANK(20, fx_sync) \
    CONTROL(137, X0X_U_PCT, dly_track) \
    CONTROL(S1_EXTRA_TEMPO_SYNC, S1_UI_SWITCH, sync) \
    CONTROL(S1_EXTRA_SYNC_BPM, S1_UI_BPM, tempo) \
    GROUP(10, phaser) \
    BANK(21, phaser) \
    CONTROL(116, X0X_U_PCT, mix) \
    CONTROL(117, S1_UI_BPM, rate) \
    CONTROL(118, X0X_U_PCT, feedback) \
    CONTROL(119, X0X_U_HZ, width) \
    GROUP(11, main_comp) \
    BANK(22, main_comp) \
    CONTROL(122, X0X_U_NONE, ratio) \
    CONTROL(125, S1_UI_DB, threshold) \
    CONTROL(128, X0X_U_S, attack) \
    CONTROL(131, X0X_U_S, release) \
    BANK(23, main_gain) \
    CONTROL(134, X0X_U_GAIN, makeup) \
    GROUP(12, room_in_comp) \
    BANK(24, room_input) \
    CONTROL(123, X0X_U_NONE, ratio) \
    CONTROL(126, S1_UI_DB, threshold) \
    CONTROL(129, X0X_U_S, attack) \
    CONTROL(132, X0X_U_S, release) \
    BANK(25, input_gain) \
    CONTROL(135, X0X_U_GAIN, makeup) \
    GROUP(13, room_wet_comp) \
    BANK(26, room_wet) \
    CONTROL(124, X0X_U_NONE, ratio) \
    CONTROL(127, S1_UI_DB, threshold) \
    CONTROL(130, X0X_U_S, attack) \
    CONTROL(133, X0X_U_S, release) \
    BANK(27, wet_gain) \
    CONTROL(136, X0X_U_GAIN, makeup) \
    GROUP(14, arpeggiator) \
    GROUP(15, sound)


#define S1_EDITOR_LABELS(LABEL) \
    LABEL(oscillators, "OSCILLATORS") \
    LABEL(osc_1, "OSC 1") \
    LABEL(morph, "MORPH") \
    LABEL(tune, "TUNE") \
    LABEL(level, "LEVEL") \
    LABEL(osc_2, "OSC 2") \
    LABEL(detune, "DETUNE") \
    LABEL(osc_mix, "OSC MIX") \
    LABEL(balance, "BALANCE") \
    LABEL(pitch, "PITCH") \
    LABEL(bandlimit, "BANDLIMIT") \
    LABEL(sub_fm_noise, "SUB FM NOISE") \
    LABEL(sub, "SUB") \
    LABEL(low_oct, "LOW OCT") \
    LABEL(square, "SQUARE") \
    LABEL(fm_noise, "FM / NOISE") \
    LABEL(fm_level, "FM LEVEL") \
    LABEL(fm_depth, "FM DEPTH") \
    LABEL(noise, "NOISE") \
    LABEL(voicing, "VOICING") \
    LABEL(voice, "VOICE") \
    LABEL(mono, "MONO") \
    LABEL(legato, "LEGATO") \
    LABEL(glide, "GLIDE") \
    LABEL(transpose, "TRANSPOSE") \
    LABEL(tuning, "TUNING") \
    LABEL(a4, "A4") \
    LABEL(bend_down, "BEND DOWN") \
    LABEL(bend_up, "BEND UP") \
    LABEL(smooth, "SMOOTH") \
    LABEL(filter, "FILTER") \
    LABEL(cutoff, "CUTOFF") \
    LABEL(resonance, "RESONANCE") \
    LABEL(env_depth, "ENV DEPTH") \
    LABEL(type, "TYPE") \
    LABEL(filter_mix, "FILTER MIX") \
    LABEL(mix, "MIX") \
    LABEL(key_track, "KEY TRACK") \
    LABEL(envelopes, "ENVELOPES") \
    LABEL(filter_adsr, "FILTER ADSR") \
    LABEL(attack, "ATTACK") \
    LABEL(decay, "DECAY") \
    LABEL(sustain, "SUSTAIN") \
    LABEL(release, "RELEASE") \
    LABEL(amp_adsr, "AMP ADSR") \
    LABEL(lfos, "MODULATION") \
    LABEL(lfo_1, "LFO 1") \
    LABEL(shape, "SHAPE") \
    LABEL(amount, "AMOUNT") \
    LABEL(rate, "RATE") \
    LABEL(lfo_2, "LFO 2") \
    LABEL(lfo_routing, "LFO ROUTING") \
    LABEL(lfo_filter, "LFO FILTER") \
    LABEL(envelope, "ENVELOPE") \
    LABEL(lfo_osc, "LFO OSC") \
    LABEL(fm, "FM") \
    LABEL(lfo_effects, "LFO EFFECTS") \
    LABEL(room_mix, "ROOM MIX") \
    LABEL(crush, "CRUSH") \
    LABEL(tremolo, "TREMOLO") \
    LABEL(mod_wheel, "MOD WHEEL") \
    LABEL(target, "TARGET") \
    LABEL(output, "OUTPUT") \
    LABEL(crush_rate, "CRUSH RATE") \
    LABEL(auto_pan, "AUTO PAN") \
    LABEL(width, "WIDTH") \
    LABEL(room, "ROOM") \
    LABEL(on, "ON") \
    LABEL(feedback, "FEEDBACK") \
    LABEL(high_pass, "HIGH PASS") \
    LABEL(delay, "DELAY") \
    LABEL(time, "TIME") \
    LABEL(fx_sync, "FX SYNC") \
    LABEL(dly_track, "FILTER TRK") \
    LABEL(sync, "SYNC") \
    LABEL(tempo, "TEMPO") \
    LABEL(phaser, "PHASER") \
    LABEL(main_comp, "MAIN COMP") \
    LABEL(ratio, "RATIO") \
    LABEL(threshold, "THRESHOLD") \
    LABEL(main_gain, "MAIN GAIN") \
    LABEL(makeup, "MAKEUP") \
    LABEL(room_in_comp, "ROOM IN COMP") \
    LABEL(room_input, "ROOM IN CMP") \
    LABEL(input_gain, "INPUT GAIN") \
    LABEL(room_wet_comp, "ROOM WET COMP") \
    LABEL(room_wet, "ROOM WET CP") \
    LABEL(wet_gain, "WET GAIN") \
    LABEL(arpeggiator, "ARPEGGIATOR") \
    LABEL(sound, "SOUND")

#if X0X_FITTAB_IN_APP
#define S1_EDITOR_TAIL __attribute__((section(".app_tail.synthone_editor")))
#else
#define S1_EDITOR_TAIL
#endif

#define S1_LABEL_MEMBER(name, label) char text_##name[sizeof(label)];
#define S1_LABEL_VALUE(name, label) label,
static const struct s1_editor_label_table {
    S1_EDITOR_LABELS(S1_LABEL_MEMBER)
} s1_editor_labels S1_EDITOR_TAIL = {
    S1_EDITOR_LABELS(S1_LABEL_VALUE)
};
#undef S1_LABEL_MEMBER
#undef S1_LABEL_VALUE
#undef S1_EDITOR_LABELS
_Static_assert(sizeof(s1_editor_labels) <= 4096, "Synth One labels must fit a 12-bit offset");

#define S1_MARKER_CHECK(index, name)
#define S1_CONTROL_CHECK(id, unit, name) \
    _Static_assert((id) < 254 && (unit) <= 15, "Synth One control record");
S1_EDITOR_CONTROLS(S1_MARKER_CHECK, S1_MARKER_CHECK, S1_CONTROL_CHECK)
#undef S1_MARKER_CHECK
#undef S1_CONTROL_CHECK

#define S1_LABEL_OFFSET(name) offsetof(struct s1_editor_label_table, text_##name)
#define S1_RECORD(id, unit, name) \
    {id, ((S1_LABEL_OFFSET(name) >> 8) << 4) | (unit), S1_LABEL_OFFSET(name) & 0xffu},
#define S1_GROUP_RECORD(index, name) S1_RECORD(255, 0, name)
#define S1_BANK_RECORD(index, name) S1_RECORD(254, 0, name)
static const uint8_t s1_editor_controls[][3] S1_EDITOR_TAIL = {
    S1_EDITOR_CONTROLS(S1_GROUP_RECORD, S1_BANK_RECORD, S1_RECORD)
};
#undef S1_LABEL_OFFSET
#undef S1_RECORD
#undef S1_GROUP_RECORD
#undef S1_BANK_RECORD

#define S1_FAMILY_INDEX(index, name) S1_EDITOR_FAMILY_##index,
#define S1_BANK_INDEX(index, name) S1_EDITOR_BANK_##index,
#define S1_CONTROL_INDEX(id, unit, name) S1_EDITOR_CONTROL_##id,
enum {
    S1_EDITOR_CONTROLS(S1_FAMILY_INDEX, S1_BANK_INDEX, S1_CONTROL_INDEX)
    S1_EDITOR_ROWS
};
#undef S1_FAMILY_INDEX
#undef S1_BANK_INDEX
#undef S1_CONTROL_INDEX

#define S1_FAMILY_ROW(index, name) [index] = S1_EDITOR_FAMILY_##index,
#define S1_SKIP_BANK(index, name)
#define S1_SKIP_CONTROL(id, unit, name)
static const uint8_t s1_editor_family_rows[] S1_EDITOR_TAIL = {
    S1_EDITOR_CONTROLS(S1_FAMILY_ROW, S1_SKIP_BANK, S1_SKIP_CONTROL)
};
#undef S1_FAMILY_ROW
#undef S1_SKIP_BANK

/* Absolute controller pages and local family banks share this catalog. */
#define S1_PAGE_GROUP(index, name) S1_PAGE_GROUP_##index,
#define S1_PAGE_BANK(index, name) S1_PAGE_BANK_##index,
enum { S1_EDITOR_CONTROLS(S1_PAGE_GROUP, S1_PAGE_BANK, S1_SKIP_CONTROL) };
#undef S1_PAGE_GROUP
#undef S1_PAGE_BANK
#define S1_PAGE_START(index, name) [index] = S1_PAGE_GROUP_##index - (index) + ((index)==S1_UI_SOUND ? 2*X0X_ARP_HOOKS : 0),
#define S1_SKIP_BANK(index, name)
static const uint8_t s1_editor_first_page[] S1_EDITOR_TAIL = {
    S1_EDITOR_CONTROLS(S1_PAGE_START, S1_SKIP_BANK, S1_SKIP_CONTROL)
};
#undef S1_PAGE_START
#undef S1_SKIP_BANK
#undef S1_SKIP_CONTROL
#undef S1_EDITOR_CONTROLS
#undef S1_EDITOR_TAIL
_Static_assert(S1_EDITOR_ROWS <= UINT8_MAX + 1u, "Synth One rows must fit the UI index");
_Static_assert(sizeof s1_editor_family_rows == S1_UI_GROUPS, "Synth One family index size");
_Static_assert(sizeof s1_editor_first_page == S1_UI_GROUPS, "Synth One page index size");
_Static_assert((S1_UI_GROUPS & (S1_UI_GROUPS - 1u)) == 0, "Synth One family wrap size");

static const char *s1_editor_name(const uint8_t *row)
{
    unsigned offset = ((row[1] & 0xf0u) << 4) | row[2];
    return (const char *)&s1_editor_labels + offset;
}
