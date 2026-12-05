# Full original-onset dual-#827 replay, both board images

Diagnostic emulator-only branch, not a firmware optimization or release. 8.5 seconds, phase zero, original held MIDI note arrivals, explicit oracle window starts before onset and stays enabled through the shot. Full arrangement with both kits, BREAK, six notes per lane and lane FX. The emulator substitutes B's raw backend PCM and exact independently owned state after checking A/B equality; the comparator and state/PCM transfer are free in this experiment.

| Board | Peak audio refill | Firmware XRUN | Independent DMA failures | Guard |
| --- | ---: | ---: | ---: | ---: |
| Pro | 9.389 ms | 0 | 0 / 669 | 0 |
| Elite | 9.389 ms | 0 | 0 / 669 | 0 |

922 actual B backend substitutions on each model. The two shots emit 671 stereo halves, strict cadence (33,423,360 ticks per period), no active bank writes, and byte-identical stereo PCM SHA-256 `1945bde4065db806865fdad12a641b27285e17f5ca88d9acbd62de03cc5a9e05`. NOR unchanged against input images. Strict raw DMA SHA-256 Pro `054b8b442c9b6d29fe2f980ed566c19b2bea9e67111ebfc7bc3f052c81555b6f`, Elite `cda230587071583b2eff854c4104e76fc08866ee2f698d95822855f323e5643d`. Native Pro ELF `a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a`, Elite `b425f96eaac59b45a0de213bc6500e930f888eb79b15ab60afc51d89bd172342`, modified emulator `a55d7c6d391f1e3605e53fc487f2da3aead1d84942c5295ad41b07106f741826`.

Matched Pro test with both real L/R backends on the experimental route: 467/467 exact leaf prestate, poststate and raw PCM; whole run 14.677 ms, 176 XRUN, 352/669 failed DMA and guard. Use this only as leaf-state evidence; it is not an independent full-quality audio oracle. Equality of Elite/Pro oracle PCM is not whole-arrangement parity against a trusted independent reference. Check actual cost, fit and charged timing, continuous typed state and exact event placement, non-twin and live-edit fallback, and sustained 24 s qualification before considering a firmware candidate. Unlike pairs and authored ARP are deliberately not supported.

The strict scorer and window-counter tools are in the parent checkpoint. Build/run scripts here use the established pinned testbench layout.
