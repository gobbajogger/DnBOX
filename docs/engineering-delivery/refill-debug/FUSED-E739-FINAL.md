# Fused K0 #867/#900: verified e739 regression and rejected repair

The original oscillator optimization stays off. The isolated guard rearrangement also stays off. Both same-input passive replay PCM prefixes (1,619,968 bytes each) match their corresponding unobserved images exactly. Raw DMA rows match through e788 (stock) and e789 (fused), beyond the measured e739 window. Independent root verification reproduced the causal receipt from the existing artifacts without rerunning the emulator.

Normalize each window to its own previous bank flip. The first core-1 synth stretch starts 7.295 µs later, uses 35.776 µs more peer service, and propagates a later start into the second stretch. The second starts 35.395 µs later, uses 35.407 µs more peer service, and finishes 70.650 µs later. Core 0 publishes the dependency stage before the last generic rendering in both arms, so the additional critical synth window is not idle waiting at that join. Subsequent FX wall time changes only 0.052 µs. The late synth completion leaves 31.696 µs for final drain versus 100.731 µs in stock. Stock readies all 4,096 bytes; fused readies 3,588. The trace does not yet split the extra synth cost between specific oscillator instructions and layout or other generated-code effects.

| Pro #867/#900 arm | Edge 739 valid bytes | Failed deadlines (of 1,074) | Peak |
| --- | ---: | ---: | ---: |
| Stock | 4,096 | 260 | 12.650 ms |
| Fused K0 | 3,588 | 270 | 12.662 ms |
| Reordered K1/K2 guard | 3,960 | 281 | 12.693 ms |

The rearrangement patch is relative to the fused guard, not the stock source. It rearranges `intedge_quiet`, unlike the earlier second-path fallback patch. It passed 4,209,400 bitwise waveform and 5,966,080 output/phase cases, SRAM admission, bounds, and copied-code closure, but did not pass the same first-miss regression check. It fit at 2,072 B XIP free and 8,880 B usable pool margin. Failure is timing, not capacity. No defaults, source promotion, audio-quality claim, device write or release. Use the next work round to find a larger common load reduction, not to run this guard layout again.

[Patch](preserve-k1-k2.patch) · [Timing and screen receipt](fused-e739-final.json)
