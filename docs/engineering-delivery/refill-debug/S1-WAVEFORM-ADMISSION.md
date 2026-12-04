# Which current waveform path could recover the packed-tag gain?

[Prior A/B audit](S1-PRIOR-AB.md) identified a real, local dual-#827 effect and several losses from applying the entire packed dispatcher. The benchmark now records which generic oscillator inputs an **unchanged** firmware actually supplies, by physical lane and core. The potentially interesting historical tag 7 is the conjunction of generic path, BLE on, raw kind 0 (triangle→square) and positive morph fraction. A recorded input meeting that condition is **not** evidence that a packed-tag implementation ran, or that the old benefit came exclusively from the leaf.

## Strict parity and initial path evidence

The original controller and rooted MIDI workload were unchanged. Each observer run matched raw DMA, PCM, terminal RAM, route trace, staged firmware and NOR against its unobserved run. Mode flags and both current kind/fraction pairs are read through the actual s1c argument on entries to `voice_run_generic`, not a terminal sample or preset-name guess. Independently count actual entries to the baseline's noinline band-limited fallback `shape_morph`; these counts include any band-limited kind that reaches it.

| Pro diagnostic scene and measured window | Generic entries/lane | K0+BLE-positive branch-eligible inputs per oscillator | Actual fallback entries C0 / C1 |
| --- | ---: | --- | ---: |
| A #867, B #900; e218 final subspan | 256 | Neither lane: 0/256 on all four | 0 / 54 |
| A #900, B #867; e218 final subspan | 256 | Neither lane: 0/256 on all four | 54 / 0 |
| A #827, B #827; wider interval around e218 | 512 | Both lanes, both oscillators: 512/512 | 6,144 / 6,144 |

Here #867 has K0+K2 **with band-limiting off**; #900 has K1+K2 **with band-limiting on**. Both observed #827 oscillators supply band-limited positive K0 inputs, and the generic fallback actually runs on every main oscillator for the six participating voices per lane across the captured 512 frames (6×2×512 per core). A specialized positive K0 path cannot close today's #867/#900 gap, and the common cold fallback must not get slower. This is an admission result, not a measured savings result. Compare both unlike #657/#900 orders and authored #900 too; do not enable based on two identical presets.

[Forward receipt](voice-meta-forward-receipt.json) · [Reverse receipt](voice-meta-reverse-receipt.json) · [Dual #827 receipt](voice-meta-827-receipt.json)

## Reproduce

On the same restored Pro ELF, layer [passive-voice-meta.patch](passive-voice-meta.patch) after the [instruction scope observer](passive-op-scope.patch). [Device layout assertion source](voice-layout.c) gives the offsets: current fractions `0x7cc`, kinds `0x7d4`, mode `0x7e0`; confirm against the exact compiled layout. Actual lane state argument addresses are `0x01c62188` and `0x01c63668`. Scope map pins the original generic entry `0x02006d3a` and fallback entry `0x02066a12`. The public strict observer binary used for these runs has SHA-256 `ca5941efcd3cf506203db56253b855265cf5d49206119543e8fb23e4c67b9f2d`. No production firmware instrumentation or logging was added.

Run control and observer, with `DNBOX_TIMING_MAP` pointed to [forward map](meta-forward.map), [reverse map](meta-reverse.map) or [wider #827 window](meta-heavier.map) for the observer only. The candidate #827 project was a fresh direct-MIDI held fixture (payload SHA-256 `deb2448b90586516bd5e00c60163950e0daaa0993ee4b3bb4234500cb5c7171d`), not the historical source/build credited with the earlier win. Run `python3 voice_meta_report.py BASE OBSERVED`; the parser verifies six artifacts and every generic entry, including unknown-lane and invalid-shape rejection. Four unit tests passed.
