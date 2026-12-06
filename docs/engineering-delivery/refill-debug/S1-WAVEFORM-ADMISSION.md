> **Execution mode correction:** all of the recent short A/B timing below and the forward minute are flash fallback, not a comparison to the old SRAM baseline. The [SRAM admission workflow](BASELINE-QUALIFICATION.md) explains the boot fault and rejects this mode for SRAM comparisons.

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


## Unlike input follow-up

In the wider capture, #657 supplied the positive band-limited triangle→square input on **both oscillators in 594/594 observed generic entries**, whether #657 was on A or B. #900 supplied none (666/619 entries per oscillator), as expected from the other unlike case. These two input observations matched all six strict artifacts against their own unobserved companions. Thus #657/#900 is an actual unlike test of the leaf, not simply a test where the new branch can't run.

[Receipt #657/#900](voice-meta-657-900-receipt.json) · [Receipt #900/#657](voice-meta-900-657-receipt.json)

## Exact cold-leaf screen

The new [isolated leaf patch](cold-k0-leaf.patch) specializes positive kind 0 inside the **already existing** noinline band-limited helper. It avoids the generic temporary pair loop without changing the original triangle, square or BLEP evaluation and ordered blend. No cached tag or new branch is introduced in the generic voice renderer. A host UBSan fixture passed **4,209,400 bitwise leaf cases** and **5,966,080 bitwise output + phase cases**, including edge neighborhoods, wrapping, zero/negative/unordered blend and other kinds. Native Pro test ELF `3fae3f715aa901f9d9522c7077ea6eebc795716c656846eee84ee8c394e88f64`; active flags differ only in `DNBOX_DIAG_S1_COLD_K0_LEAF=1`. Image grows 176 B, leaving 1,352 B app flash, no change to static SRAM or pool. `voice_run_generic` and `run_job` both have identical native bytes and addresses. The original cold body itself grew, so overall placement is not byte-identical.

| Current short Pro scene | Peak control → isolated leaf | Independent missed refills | Audio |
| --- | ---: | ---: | --- |
| dual #827 | 16.505 → 15.422 ms | 352 → 352, identical failed IDs | Full PCM exact |
| A #657 / B #900 | 16.301 → 15.301 ms | 351 → 351, identical failed IDs | Full PCM exact |
| A #900 / B #657 | 16.338 → 15.367 ms | 351 → 351, identical failed IDs | Full PCM exact |

XRUNs and guard are unchanged (176 and 1 in these saturated cases). The boot DMA arms moved by ~11.65 µs, so this is a repeatable **peak-time screen** on three workloads with the same observed audio and no increase in misses, not a claim of exact per-event schedule equivalence, a repaired refill, or a passing playback build. The direct helper and authored fallback checks below close this short-screen promotion gate. They do not qualify playback.

The baseline #827 `shape_morph` probe independently matched six artifacts. Over the captured 512 output frames it measured **2.800479 ms** of worker service in 6,144 matched calls, with zero modeled XIP stalls and an accounting difference of 4,915 ticks (0.061%). That is an observed cost in a defined span, not a full-refill peak or a saving to extrapolate.

[Three-case screen](cold-k0-three-screen.json) · [Baseline helper receipt](op-scope-827-shape.json) · [Scope map](op-827-shape.map)


### Direct helper check and authored ARP fallback

The independent observer matched all six artifacts against each firmware's own control. In the same relative capture window, shifted by the measured arm delta, there were **6,144 completed C1 helper calls** with both images. Modeled worker service fell **2.800479→1.760231 ms** (**1.040248 ms**, about 37%). No modeled XIP stall ticks occurred in those scopes. This local service reduction and the full-refill peak reduction are correlated evidence, **not additive savings**. The observed window spans 512 rendered frames; don't bill its entire local saving to every 256-frame subspan.

The authored dual #900 fallback scored **13.931→13.852 ms**, **348→348 independent misses (identical physical IDs)**, XRUN **174→174**, guard **1→1**, and byte-identical full PCM. Terminal records on both lanes verified program index 899, enabled authored ARP SEQ (mode 3), six held notes, fired flag and clock, with matching state fields across both arms. In both arms the requested selector ran the normal fallback (zero V3 commit admissions and zero experimental BREAK overlaps); [the scorer](score-arp-fallback.py) requires that, rather than misrepresenting this scenario as a V3-admitted run.

The isolated helper and flag are now included in the **shared opt-in combined candidate in draft #1038**. Stock profiles and hardware are unchanged. This is a verified meaningful work reduction, but the short tests remain over **10.809 ms** and still miss refills. A matched one-minute run on unlike presets, broader phase/live-edit coverage, and both models remain necessary before release.

[Four-case screen](cold-k0-four-screen.json) · [Candidate helper receipt](op-scope-827-k0-shape.json) · [ARP terminal witness](cold-k0-authored-arp-state.json) · [Host proof](cold-k0-host-proof.sh) (pass original and patched `s1c.c`).
