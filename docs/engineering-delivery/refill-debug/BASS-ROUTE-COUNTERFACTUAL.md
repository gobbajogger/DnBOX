# Controlled Bass A/B route counterfactual

This test follows [the first controlled lane divergence](BASS-MIRROR-FIRST-DIVERGENCE.md). It tests a route mechanism, not a production change. Exact vendor/legacy build profile with only the existing opt-in route selector added: diagnostic ELF `d7240d19181760849dbaa9807d9133b6739ac0f11596a9bff46b62951975b1b1`. Lean stock had no selector and is not substituted into the same-image comparison.

| Pro placement | Route | e324 final-ready margin (positive is before flip) | Bytes ready at e324 | Failed DMA edges in short shot |
|---|---:|---:|---:|---:|
| #867 A / #900 B | 10 | +3.682 µs | 4,096/4,096 | 4 |
| #867 A / #900 B | 6 | +174.899 µs | 4,096/4,096 | 4 |
| #900 A / #867 B | 10 | +175.677 µs | 4,096/4,096 | 3 |
| #900 A / #867 B | 6 | −93.482 µs | 2,048/4,096 | 7 |

Each placement/route has a live SRAM strict observation and byte-identical A/A observer control in PCM, DMA and RAM. Matched accepted-event histories and compared engine and live mix state agree; live cached pan arrays are not independently snapshotted. Forward route PCM is bit-identical throughout the short output. The mirror changes PCM only after the physical miss; that post-dropout difference is not proof of a sound change.

The forward route 6 advantage of 171.217 µs includes an earlier prefix, not solely a shorter local job. The first selected sub-block is 73.780 µs shorter under 6 and starts 95.376 µs earlier in its own capture. The mirror's route 6 puts Bass B on the main core; it waits 359.734 µs for Bass A's commit before the private BREAK decode can start. This is a measured barrier on the same source order, not reason to force 6 unconditionally. Keep the decode, MIDI drain, bus commit, final-ready IRQ and last output-store timestamps separate.

**Decision:** no fixed-route patch or minute run. No missed edge recovered in the forward diagnostic; reverse got worse. The diagnostic route 10 already clears the lean stock's red e324, so recovery of the original failure is unproved. Preserve the lean baseline and require a narrowly scoped new candidate with same-work red/green evidence and both-order negative coverage. No user-facing firmware, threshold, voice, tail, buffer or latency change.
