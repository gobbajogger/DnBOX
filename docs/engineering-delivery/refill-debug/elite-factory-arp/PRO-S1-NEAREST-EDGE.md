# Pro S1: reduce K1/K2 quiet-edge tests to one radius comparison

The selected circular nearest edge is constant in each 1/16-turn bin for these existing K1/K2 shapes. This is distinct from the archived K1 half-turn fold: it covers the existing eighth-turn correction as well, and both K1 and K2 can use the same one-comparison test. The code changes no oscillator arithmetic, state updates, waveform outputs, or fallback. Nonpositive/unordered K1 fractions retain the half-period lattice, and unsupported kinds or steps retain the original rejection.

A directed red test verified the intervention was absent in stock. The integrated green compared 11,924,416 oracle decisions with UBSan and a one-bin mutation failed a real equivalence assertion. Whole-bank host PCM/state digests matched across 906 presets and 13 directed live edits. The vendor control relink reproduced the frozen ELF and package byte-for-byte. Candidate Pro linked 192 B smaller, with 2,152 B app flash and 320 B ordinary SRAM headroom; audio-pool sizes are unchanged.

| Wet Pro six-plus-six, both orders | Peak | Independent missed refills / 496 | Firmware late |
|---|---:|---:|---:|
| #867/#900 | 12.655 → 12.644 ms | 146 → 140 | 73 → 70 |
| #900/#867 | 12.788 → 12.846 ms | 161 → 165 | 81 → 83 |

Both arms keep the original guard. Same musical frame 204800, matched observed S1 start/end state, took +43 µs / +58 µs. Across 104 exactly matched forward six-voice S1 callbacks, four recovered deadlines and none were newly late; across 95 reverse callbacks, four became newly late and none recovered. These logical deadlines are separate from physical DMA failures. No firmware default or release setting is changed. The next comparison isolates where the frame-level direction comes from and tests interaction with the retained held-attack shortcut.

## Attribution and combined check

All six replay artifacts and every callback record matched each arm's unprofiled capture. At the same musical frame the new nearest map reduced #900 generic-loop modeled work **9.733 µs** on either core but added **107.963 µs** to #867, a preset that never uses this band-limited leaf. The surrounding generic machine code changed. This is an unintended code-generation cost, not added waveform work on #867.

I also built both changes together from the pinned base and reran the pair, rather than adding up measurements. The combination passed 906+13 host PCM/state checks and linked with 1,720 B free app flash, but stock → combined missed refills were **146 → 149** forward and **161 → 138** reverse; peaks **12.655 → 12.705 ms** and **12.788 → 12.836 ms**. The attack-only result in the reverse order was 127 misses, better than 138 combined. At frame 204800 the combination was +69/−291 µs against stock; the matched callback join confirms four net new late callbacks forward and 19 recovered reverse. These are short opt-in tests, not a sustained or all-preset result. Keep the measured attack work reduction as separate evidence; do not enable the combination or nearest map.
