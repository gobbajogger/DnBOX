# Preset-order timing: ready commits plus private BREAK overlap

The first join-then-commit prototype reduced lane spread by slowing down both. The second version commits already-ready work in the original order; it narrowed 227→127 µs but changed peak by +59/−41 µs and recovered no refills. Neither was adopted as the timing fix.

This third version does a private core-0 BREAK decode only while the peer is still working, after the local bass render. Existing ordered BREAK mix and accepted MIDI drain remain after the shared synth and drum order. Both source lanes must already qualify as held Synth One, with no pending preset switch, active/trailing ARP, or active/settling shared bus throws. Root worker abort invalidates a run; buffered BREAK descriptors are rolled back to the recorded stack mark, no live DSP is replayed. That is a diagnostic failure behavior, not a production recovery policy.

| Held order; mask | Fixed-image off → on, peak | Independent failed edges | Accepted BREAK overlaps |
| --- | ---: | ---: | ---: |
| #867/#900; 0x0A | 13.489 → 13.396 ms | same 350/462 | 286 |
| #900/#867; 0x06 | 13.718 → 13.403 ms | same 350/462 | 340 |

The same preset shares the 808 peer in both configurations. Each control/candidate pair uses the same sealed image, published existing controller, matching arm and input; each on arm had 638 admissions, zero diagnostic failures. **Peak spread falls 229 → 7 µs without penalizing either placement.** This fixes the observed peak asymmetry in this short diagnostic, not arbitrary preset pairs or the release gate. All 350 failed physical IDs remained in each pair; guard stays on. First PCM differences are halves 62 and 58, before held synth note-ons; an audio impact verdict requires the separate clean/margin and musical-context control. Reverse natural one-minute Group+Room and combined authored work are independent, not evidence for this experimental scheduler until explicitly run with it.

The candidate is being rebased into the optional shared stack after checking interaction with the authored-prefix feature. Do not select a shipping default from this result alone. Preserve the existing Bluetooth stack, ≤10.809 ms/zero guard and no latency or audible loss requirements. Reproduction: apply the earlier [first phase](lane-order-pilot.patch), then [ready prefix](ready-prefix.patch), then [BREAK overlap](ready-break.patch), with included same-image selection and scope; test harness verifies initial app DMA epoch after expected emulated boot recovery.
