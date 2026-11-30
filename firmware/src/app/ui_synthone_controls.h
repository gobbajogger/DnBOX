/* SPDX-License-Identifier: GPL-3.0-only */
/* Catalog records hold the factory ID, the label length and unit in two
 * nibbles, and a terminated label.
 * Group rows use id 255. The list holds offsets into the catalog so an open
 * group can reuse the regular parameter list without larger UI buffers. */
enum { S1_UI_SWITCH = 8, S1_UI_DB, S1_UI_LFO, S1_UI_ROUTE, S1_UI_FILTER, S1_UI_BPM };
#define S1_EDITOR_CONTROLS(GROUP, CONTROL) \
    GROUP(0, "OSCILLATORS") \
    CONTROL(0, X0X_U_PCT, "OSC 1 MORPH") \
    CONTROL(1, X0X_U_PCT, "OSC 2 MORPH") \
    CONTROL(2, X0X_U_PCT, "BALANCE") \
    CONTROL(3, X0X_U_ST, "OSC 1 TUNE") \
    CONTROL(4, X0X_U_ST, "OSC 2 TUNE") \
    CONTROL(5, X0X_U_PCT, "OSC 1 LEVEL") \
    CONTROL(6, X0X_U_PCT, "OSC 2 LEVEL") \
    CONTROL(30, X0X_U_HZ, "OSC 2 DETUNE") \
    CONTROL(31, X0X_U_RATIO, "PITCH SCALE") \
    CONTROL(146, S1_UI_SWITCH, "BAND LIMIT") \
    GROUP(1, "SUB FM NOISE") \
    CONTROL(7, X0X_U_PCT, "SUB LEVEL") \
    CONTROL(8, S1_UI_SWITCH, "LOW OCTAVE") \
    CONTROL(9, S1_UI_SWITCH, "SQUARE SUB") \
    CONTROL(10, X0X_U_PCT, "FM LEVEL") \
    CONTROL(11, X0X_U_NONE, "FM DEPTH") \
    CONTROL(12, X0X_U_PCT, "NOISE LEVEL") \
    GROUP(2, "VOICING") \
    CONTROL(20, S1_UI_SWITCH, "MONO") \
    CONTROL(120, S1_UI_SWITCH, "LEGATO") \
    CONTROL(21, X0X_U_S, "GLIDE") \
    CONTROL(148, X0X_U_ST, "TRANSPOSE") \
    CONTROL(143, X0X_U_HZ, "A4 TUNING") \
    CONTROL(141, X0X_U_ST, "BEND DOWN") \
    CONTROL(142, X0X_U_ST, "BEND UP") \
    CONTROL(144, X0X_U_S, "SMOOTH TIME") \
    GROUP(3, "FILTER") \
    CONTROL(115, S1_UI_FILTER, "TYPE") \
    CONTROL(16, X0X_U_HZ, "CUTOFF") \
    CONTROL(17, X0X_U_PCT, "RESONANCE") \
    CONTROL(18, X0X_U_PCT, "MIX") \
    CONTROL(19, X0X_U_PCT, "ENVELOPE") \
    CONTROL(149, X0X_U_PCT, "KEY TRACK") \
    GROUP(4, "ENVELOPES") \
    CONTROL(22, X0X_U_S, "FILTER ATTACK") \
    CONTROL(23, X0X_U_S, "FILTER DECAY") \
    CONTROL(24, X0X_U_PCT, "FILTER SUSTAIN") \
    CONTROL(25, X0X_U_S, "FILTER RELEASE") \
    CONTROL(26, X0X_U_S, "AMP ATTACK") \
    CONTROL(27, X0X_U_S, "AMP DECAY") \
    CONTROL(28, X0X_U_PCT, "AMP SUSTAIN") \
    CONTROL(29, X0X_U_S, "AMP RELEASE") \
    GROUP(5, "LFOS") \
    CONTROL(13, S1_UI_LFO, "LFO 1 SHAPE") \
    CONTROL(14, X0X_U_PCT, "LFO 1 AMOUNT") \
    CONTROL(15, X0X_U_HZ, "LFO 1 RATE") \
    CONTROL(45, S1_UI_LFO, "LFO 2 SHAPE") \
    CONTROL(46, X0X_U_PCT, "LFO 2 AMOUNT") \
    CONTROL(47, X0X_U_HZ, "LFO 2 RATE") \
    GROUP(6, "LFO ROUTING") \
    CONTROL(48, S1_UI_ROUTE, "CUTOFF") \
    CONTROL(49, S1_UI_ROUTE, "RESONANCE") \
    CONTROL(50, S1_UI_ROUTE, "OSC BALANCE") \
    CONTROL(51, S1_UI_ROUTE, "ROOM MIX") \
    CONTROL(52, S1_UI_ROUTE, "DECAY") \
    CONTROL(53, S1_UI_ROUTE, "NOISE") \
    CONTROL(54, S1_UI_ROUTE, "FM") \
    CONTROL(55, S1_UI_ROUTE, "DETUNE") \
    CONTROL(56, S1_UI_ROUTE, "FILTER ENV") \
    CONTROL(57, S1_UI_ROUTE, "PITCH") \
    CONTROL(58, S1_UI_ROUTE, "CRUSH") \
    CONTROL(59, S1_UI_ROUTE, "TREMOLO") \
    GROUP(7, "OUTPUT") \
    CONTROL(32, X0X_U_GAIN, "LEVEL") \
    CONTROL(34, X0X_U_HZ, "CRUSH RATE") \
    CONTROL(35, X0X_U_PCT, "PAN AMOUNT") \
    CONTROL(36, X0X_U_HZ, "PAN RATE") \
    CONTROL(121, X0X_U_PCT, "WIDTH") \
    GROUP(8, "ROOM") \
    CONTROL(37, S1_UI_SWITCH, "ON") \
    CONTROL(38, X0X_U_PCT, "FEEDBACK") \
    CONTROL(39, X0X_U_HZ, "HIGH PASS") \
    CONTROL(40, X0X_U_PCT, "MIX") \
    GROUP(9, "DELAY") \
    CONTROL(41, S1_UI_SWITCH, "ON") \
    CONTROL(42, X0X_U_PCT, "FEEDBACK") \
    CONTROL(43, X0X_U_S, "TIME") \
    CONTROL(44, X0X_U_PCT, "MIX") \
    CONTROL(137, X0X_U_PCT, "FILTER TRACK") \
    CONTROL(S1_EXTRA_TEMPO_SYNC, S1_UI_SWITCH, "TEMPO SYNC") \
    CONTROL(S1_EXTRA_SYNC_BPM, S1_UI_BPM, "FX SYNC TEMPO") \
    GROUP(10, "PHASER") \
    CONTROL(116, X0X_U_PCT, "MIX") \
    CONTROL(117, S1_UI_BPM, "RATE") \
    CONTROL(118, X0X_U_PCT, "FEEDBACK") \
    CONTROL(119, X0X_U_HZ, "NOTCH WIDTH") \
    GROUP(11, "MAIN COMP") \
    CONTROL(122, X0X_U_NONE, "RATIO") \
    CONTROL(125, S1_UI_DB, "THRESHOLD") \
    CONTROL(128, X0X_U_S, "ATTACK") \
    CONTROL(131, X0X_U_S, "RELEASE") \
    CONTROL(134, X0X_U_GAIN, "MAKEUP") \
    GROUP(12, "ROOM IN COMP") \
    CONTROL(123, X0X_U_NONE, "RATIO") \
    CONTROL(126, S1_UI_DB, "THRESHOLD") \
    CONTROL(129, X0X_U_S, "ATTACK") \
    CONTROL(132, X0X_U_S, "RELEASE") \
    CONTROL(135, X0X_U_GAIN, "MAKEUP") \
    GROUP(13, "ROOM WET COMP") \
    CONTROL(124, X0X_U_NONE, "RATIO") \
    CONTROL(127, S1_UI_DB, "THRESHOLD") \
    CONTROL(130, X0X_U_S, "ATTACK") \
    CONTROL(133, X0X_U_S, "RELEASE") \
    CONTROL(136, X0X_U_GAIN, "MAKEUP")

#define S1_GROUP_MEMBER(index, label) struct { uint8_t id, size_unit; char name[sizeof(label)]; } g##index;
#define S1_CONTROL_MEMBER(id, unit, label) struct { uint8_t id_, size_unit; char name[sizeof(label)]; } f##id;
#define S1_LABEL_FITS(id, label) _Static_assert(sizeof(label) <= 15, "Synth One label length");
#define S1_CONTROL_FITS(id, unit, label) S1_LABEL_FITS(id, label) \
    _Static_assert(unit <= 15, "Synth One label unit");
S1_EDITOR_CONTROLS(S1_LABEL_FITS, S1_CONTROL_FITS)
#undef S1_LABEL_FITS
#undef S1_CONTROL_FITS
#define S1_GROUP_RECORD(index, label) {255, sizeof(label) << 4, label},
#define S1_CONTROL_RECORD(id, unit, label) {id, (sizeof(label) << 4) | (unit), label},
static const struct {
    S1_EDITOR_CONTROLS(S1_GROUP_MEMBER, S1_CONTROL_MEMBER)
} s1_editor_controls
#if X0X_FITTAB_IN_APP
__attribute__((section(".app_tail.synthone_editor")))
#endif
= {
    S1_EDITOR_CONTROLS(S1_GROUP_RECORD, S1_CONTROL_RECORD)
};
#undef S1_GROUP_MEMBER
#undef S1_CONTROL_MEMBER
#undef S1_GROUP_RECORD
#undef S1_CONTROL_RECORD
#undef S1_EDITOR_CONTROLS
