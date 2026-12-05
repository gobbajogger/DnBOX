# Unlike-preset and divergent authored ARP workloads (both boards)

These are 8.5 s phase-zero exact native-image runs on the emulator, not a changed candidate. Strict witness used project-independent cadence/scorer; all rows have active Room and Delay on both synths, 909/808 11/11 triggered, nonzero 909/808/A/B/BREAK and five loops present.

| Load | Elite / Pro peak | Elite / Pro XRUN | Elite / Pro failed DMA of 669 |
| --- | --- | --- | --- |
| #867 + #900, 12 actually sounding held roots | 12.876 / 12.869 ms | 155 / 155 | 309 / 308 |
| #35 + #38, different authored ARP | 12.046 / 12.068 ms | 7 / 9 | 14 / 18 |

All runs guard once. The authored fixture held six MIDI inputs per lane and both ARPs fired; do not infer 12 continuously sounding voices. #35+#38 B is mono; terminal held roots are 66 and 44, and both have independently observed FX settings. A/A passive and unobserved runs match complete DAC, DMA, RAM and NOR on both board images. Zero exact whole-branch state matches among 391 Elite / 389 Pro typed pre-dispatch and backend observations of #35+#38; this is a strong negative for full-lane reuse, not evidence against matching some pure coefficient operands. Both #657+#900 and #867+#900 cost about 2.1 ms beyond the release bar and cannot use held-twin reuse.

Unlike Room v2 reanalysis (same archived trace, not a new run): even with zero modeled transfer, the strict ordering-aware credited window is only 75.681 µs on the worst callback and 20.059–88.385 µs across all 21 near-worst callbacks; 3 µs/tile gives 27.681 µs worst, 8 µs/tile zero. The optimistic geometric upper bound remains 1.211182 ms on worst, so even it cannot close the 2.075 ms gap. Neither is a measured speedup. Park this as a primary fix and prioritize reducing repeated arithmetic in the actual generic Synth One sample kernels.

Complete result hashes are in results.json. No Nightly or quality changes.
