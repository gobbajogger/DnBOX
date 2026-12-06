# Rejected: combined envelope split and #867 oscillator specialization

A is the exact, previously built Pro fixed64-only diagnostic (not the published or natural stock build). B uses the same donor + hot/ordinary-XIP envelope split and opt-in profile leaf. Both use the identical 8.5 s phase-zero project/tape and strict 360 MHz testbench. Both verified 12 actually sounding held voices, full Delay and Room each lane, 11/11 kits, five BREAK loops and corresponding nonzero meters, no NOR writes.

- Peak: **12.832 → 12.916 ms** (+84 µs).
- Firmware XRUNs: **154 → 163**.
- Failed independent DMA edges: **308 → 326 / 669**.
- Guard: **1 → 1**.
- Exact admitted native leaf calls **568,320** on core 0, zero on core 1; absolute XIP leaf and compiled callsite counts agree. Cold envelope transitions and general fallback called 12 each in observed window.

Captured DAC equal before the first DMA failure; because both have failures, their entire captured DAC is not a sound oracle. 294 differing common halves include 18 both-DMA-complete later halves; no exact full-arrangement parity claim. Relative initial DMA arm phase changed and the two modifications were combined; isolate envelope geometry from waveform leaf and native placement, not speculation. Do not publish, enable by default, or present as a speed gain. See complete receipt.
