# Pro working baseline: V3-P0-LLVM-BT-ENGINES

Start new Pro work from the [combined LLVM + native Bluetooth source checkpoint](LLVM-NATIVE-BT-COMBINED-BUILD.md) at `41ce6953fa458bcaccc576f46a7c5f5e06eabd31`. This is the one **Pro working baseline**, not release approval. The previous vendor/legacy V3-P0 build is a historical comparison only.

This pin includes both S1 optimizations, the Chicago, Miami and 909 changes, and the earlier V3-P0 DSP changes. The newer native WL82 Bluetooth stack is linked. The separate legacy controller is absent. The direct K0 oscillator shortcut remains out pending the investigation of its later Bass B peak.

| 396 MHz Pro, 8.5 s, radio off | Firmware peak | Missed refills | Firmware late | Guard |
| --- | ---: | ---: | ---: | ---: |
| Six-voice S1 #827 on Bass A + Miami, both drum kits, BREAK, full effects | 10.680 ms | 0 / 689 | 0 | 0 |
| Same arrangement, S1 on Bass B | 10.785 ms | 0 / 689 | 0 | 0 |

The same workloads on historical V3-P0 produced peaks of 11.101 and 11.093 ms, with the guard active. The new peaks are the firmware's linked timer counters; independent DMA verifies refill outcomes, not a relocated per-callback trace. No virtual flash writes occurred. No active-radio performance, other presets, full minute, Elite, physical performance, or release-default change is claimed.

- Pro ELF SHA-256: `214061fd550e8f48653b111d4e376f5e7c1f00cfa8989c64d3c94071920d5e47`
- Pro FWSC SHA-256: `9a9c631dfa039e0047a810d3a662cc4f5561bdbb8509aaba4a996bb2bbba3c04`
- Flags SHA-256: `cca05959d095934fbc6e3d5ff00228cf397d0e6b2ed94a47ab2a2b75b57ad218`
