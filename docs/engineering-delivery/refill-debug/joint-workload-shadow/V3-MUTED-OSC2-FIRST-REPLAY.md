# V3 muted oscillator 2: first matched 396 MHz replay

In the native candidate, the generic Synth One renderer advances oscillator 2's unsigned phase but skips waveform math only when both current and target volume are exact positive zero, the original left accumulator is finite and normal, and the relevant oscillator/amplitude/balance state is in bounds. Noncanonical or ambiguous inputs retain the stock path. This is an opt-in experiment; no firmware defaults or hardware changed.

Root independently ran 500,465 directed bit-exact PCM/phase/state cases and the 906-preset bank plus 16 live-edit cases, including unmute. The 906 and live-edit digests matched the unmodified V3 host build on each run. Host verification is not measured playback timing.

## 8.5-second Pro forward replay at 396 MHz

Both arms used the same exact 396 MHz helper, authenticated fixture, MIDI tape, 11.605333 ms independent audio flip interval, six live voices per Synth One lane #715/#859, two active drums and BREAK, wet Delay and Room. The Pro V3 ELF SHA-256 is `617c096f54a4afeb78ed062eb90454f87dab6cd691ad7286cee995e52007c97f`; candidate ELF `7e5f65ae6209a33a789459092b3c363f663edfa9e6eee7089a84cf7ff2e7aa53`. The candidate run used staged FWSC `58c5679fd2f215b16979cf24c307c02aaac0fd6f940917a1dfc1f3e1f99191ab`.

| Metric | V3 | V3 + OSC2 shortcut |
| --- | ---: | ---: |
| Peak refill time | 12.254 ms | 11.448 ms |
| Independent failed flips | 137/671 | 0/671 |
| Firmware-late callbacks | 69 | 0 |
| Guard activated | 1 | 1 |
| First fully wet callback, logical frame 186368 | 11.776 ms | 10.989 ms |
| Valid bytes before physical flip 365 | 2,048 | 4,096 |

Both arms have identical captured PCM for the first 749,568 bytes. The first PCM difference is at physical edge 367, where the control half was partial and the candidate complete. Captures do not prove clean DSP equality after this alignment change. The first wet callback is still 180 µs over the engineering limit; peak is 639 µs over and guard is not removed.

The native candidate links on both boards; no mirrored or Elite timing is credited here. Complete the mirrored and dormant paths, and record the actual relocated phase-only bypass instruction (linked Pro 0x02007854, expected permanent-SRAM alias 0x01c0f6d4) in a matching bounded opcode capture. A smaller callback by itself is not a measured generic-loop percentage. Do not promote or combine with an unverified scheduler.
