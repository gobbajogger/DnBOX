# Plain 0+2 pair: unlike #867 host diagnostic and native object only

Retained latest Pro #867+#900 stopped-RAM controls: lane #867 I1≈.15335,
I2≈.67179 (morph_decode multiplies by 3, yielding kind0 and kind2), BLE=0,
DET2=-2.7346, both oscillator volumes nonzero. Lane #900 BLE=1 and
kind1+2, outside the profile. Treat this as a profile lead rather than
new dynamic execution evidence. It is NOT the previous kind0 BLE edge,
endpoint, or shared control cache: both interior interpolations run,
phases remain independent, actual BLE/kind/sign selection moves off each
voice. This is neither a firmware patch nor an installed test.

plain_pair.c isolates the two waveforms, independent phase increments,
per-voice vamp/balance and per-slot mix terms. Explicit fp-contract=off,
with stock fm_mac_add argument order and two-rounding host model. Raw
unsigned phase tests must use round-to-nearest thresholds 0x7fffffc0 and
0x1ffffff0, exactly the half-ULP midpoints below .5 and .125. Original
uint→binary32 conversion is still necessary for both ramps. Replacing
thresholds with unrounded Q32 boundaries fails the first directed grid.
The correct profile passes 1,442,817 bit-for-bit output/phase probes and
4 negative admissions. No PCM, complete engine state or board parity yet.

Vendor Pi32 r3 O2 freestanding object, no link: profile body 180 bytes
versus 330 for the isolated runtime-dispatch model and 52 for admission.
See plain_pair_r3.dis. These counts are from outlined isolated bodies,
not the production inlined body, XIP savings, or measured speed. The
latest native full build cited just 84 B spare; duplicating a complete
3.2 KiB generic kernel or simply adding 232 B is not a viable shipping
path. Start with an opt-in diagnostic and extract the fallback into the
same oscillator leaf interface; never duplicate the generic voice loop
in release. Measure branch/call overhead against stock before integration.

## Suggested insertion in the active baseline, independently review first

In firmware/src/dsp/s1c/s1c.c, choose one eligible pair function after
per-frame moving-smoother and morph_cache_update (the call to
voice_run_generic at ~3850 is after those). Inspect cached decoded kinds
using exact packed-tag rules, and check BLE, mode and positive fractions
here. Pass immutable preselected pair callback to generic grouped serial
voice iteration so each slot invokes the chosen leaf without redoing
profile admission. Routing of non-grouped/worker or prepared paths stays
stock; do not let function-pointer syntax bypass S1_GENERIC_ENTRY/relocation
audits. Place both leaves in existing approved hot island, and compare
object disassembly for live spills/calls. Alternative diagnostic only:
separately compile a constant-profile clone, replacing generic code in
a test-only object, not appending a second full body to the firmware link.

Original voice_update_controls must still precede oscillator arithmetic on
every slot, with untouched LFO/RNG, sum, envelope and filter order. Admit
per-frame after smoothing, not by preset number, terminal layout or
stale mode cache; on waveform crossing k boundary, BLE edit, ±0 fraction,
nonfinite/unknown values, use unchanged generic fallback. Test moving
controls across 1/3, 2/3 and wrap; pitch bend/glide/ARP within full
arrangements, 906-preset sweep, 0/1/255/256 frames, phase wrap/Nyquist;
compare exact canonical state and use independent clean PCM oracle, not
dropped DAC. Native FP threshold proof depends on matching the emulator's
round-nearest unsigned conversion and strict model; native-target object
only proves code generation.

## Critical-path check before building a full candidate

Older SAMPLEGROUP #867(A)+#900(B) retained peak e373 mask 0x06 and #867 A
ready later in all three spans by 177.721, 123.092 and 252.210 µs. This
supports testing but is not same-image with latest packed-room-frame-noise.
Even on that old route, improving A alone by x per span shifts the choke
point to B, so total possible from that lane before accounting ordered
tail overlap is only 553.023 µs. New candidate readiness/slack must be
measured before claiming improvement. Latest unlike full baseline Pro
#867+#900 run log records a 13.114 ms peak; no paired current stage/op
window was run here.

Use same case/ELF (a7af6352…) and fixture (run.fwsc bc13943e…), capture
one same-image passive stage trace to identify latest worst callback:
actual callback entry/retire and each render span's routing mask, A/B
raw ready, ordered mixes and final tail finish. Then, same tape run
with cycle-attrib/fm1-cycle and FM1_DNBOX_OP_COST=start_tick:end_tick
via witness-mixed-observer.sh, keeping strict 360 MHz, distinct output
directory, all quality and normal guard. Check all four raw artifact
hashes against the retained ordinary run before using op counts, derive
relocation from current ELF and observed RAM, map current actual
voice_run_generic extent rather than using old e373 PC bands. Attribute
window to the pacing lane per span; on an idle worker do not assume all
CPU savings translate to deadline savings. Prior old-profile all-static/
jump/edge removal maxima were already only 518/503 µs, with hot edge
checks unavoidable. A substantive improvement needs measured wall time,
not only a smaller independent leaf.

Re-run host red/green with a disposable binary inside worker directory:
cc -O2 -std=c11 -Wall -Wextra -Werror -ffp-contract=off [-DRED_THRESHOLDS=1] plain_pair.c -o test-bin.
