# What differs from the archived 12.887 ms dual #827 run?

**Historical reference:** Pro packed oscillator build; ELF `1adb2958555d3bb0051d951a8a7831c4683bc369f01a397c5360a008cf3d4712`. Archived result **12.887 ms**, **304/669 failed DMA refills**, 152 XRUNs, guard 1. [Archived scores and build notes](../s1-combined-20261202/dual-arrangement/pair-657-900/kind0-dispatch-tag/packed/README.md). Its profile audit proves the permanent SRAM alias was active. It was not a zero-dropout pass.

**Current comparison:** combined relocation repair with direct cold K0 leaf. [SRAM proof and recent score](SRAM-REPAIR.md). Original recent run 14.719 ms. The following phase-only rerun uses the same repaired ELF, staged image and project; a single uninterrupted arm and 1,620 actual SRAM renderer entries were observed. The archived tape uses Play at 3550/3600 ms, six direct-note pairs at 4400–4415 ms, strict 360 MHz and an 8,500 ms guest shot. That exact host tape and duration on the current image gave **14.720 ms**, **352/669 failed DMA refills**, 176 XRUNs, guard 1. See [phase-only score](full-sram-827-archive-timing.json). The changed guest timing does not explain the remaining ~1.83 ms gap. These numbers compare exact host inputs and a verified execution domain, not identical application state or the old executable.

## Confirmed source differences

1. The old [kind-0 predecode](../s1-combined-20261202/dual-arrangement/pair-657-900/kind0-dispatch-tag/k0-kind-tag.patch) plus [packed follow-up](../s1-combined-20261202/dual-arrangement/pair-657-900/kind0-dispatch-tag/packed/packed-after-kind-tag.patch) encodes the positive band-limited kind-0 case as tag 7 during the cache update. The copied oscillator body recognizes it inline, checks a conservative integer quiet window, and skips **both** edge corrections when quiet. On ordinary edge positions it can use the specialized one-edge correction; the old full implementation had real native gains on dual #827 but increased failures on authored dual #900.
2. The current exact cold K0 leaf gets into `shape_morph` through an explicit flash entry even when the parent voice runs from SRAM. It avoids the generic pair loop but does not have packed dispatch or the early kind-0 quiet skip; it calls the ordinary edge-correction code. The normal current integer edge predicate deliberately rejects kind 0. The known current phase capture verified both #827 oscillators on both lanes have the pertinent positive kind-0 input, so this is a concrete difference on the workload, not a dead source option. A controlled backport of only the old quiet branch, and ideally the actual old executable, are needed to separate this cost from the other differences. No measured attribution of the 1.83 ms gap yet.
3. Old Room used the direct-state experiment; current uses ordered modulation tiles/dependency gates and local decimator state. The old/native stack and current code placement, worker flags and app/pool fits are also different. Those differences remain candidates to isolate; their presence does not establish a runtime loss.

The old ELF fingerprint, final NOR/PCM/DMA/RAM fingerprints and source-patch recipes are archived. A rebuild must reproduce them before being called the archived run. Keep the same controller and guard safety rules in either image. Do not silently substitute the first flash-fallback result or claim a direct comparison with the exact old executable.

## Additional current verified SRAM screens

Both unlike #657/#900 arrangements also pass the live-SRAM admission in the repaired combined build. Forward is **14.079 ms**, 351 independent missed refills and 176 XRUNs; reversed is **14.069 ms**, 352 and 176. Both activate the load guard. They are not passes and are not the dual #827 reference.

[Forward receipt](full-sram-v2-657-900.json) · [Reversed receipt](full-sram-v2-900-657.json)

## Exact archived executable recovery and controlled quiet-path result

The old Pro executable was reproduced byte-for-byte from the archived source and patch chain. On the current strict runner, using the archival project, controller, staged NOR and tape, the old run reproduced **12.887 ms**, **304/669 DMA failures**, **152 XRUNs**, guard **1**. Archived ELF, boot NOR, raw DMA, PCM and terminal RAM SHA-256 all matched. SRAM admission independently observed **2,845** entries at the old physical SRAM PC. The old result is therefore reproducible, not a timing-model guess. [Exact old replay](archived-packed-827-exact-image.json).

| Same old tape and 8.5-second SRAM window | Peak | Failed DMA | XRUN | Guard |
| --- | ---: | ---: | ---: | ---: |
| Exact archived packed build | 12.887 ms | 304/669 | 152 | 1 |
| Current repaired opt-in build | 14.720 ms | 352/669 | 176 | 1 |
| Current + just the restored quiet-phase path | 13.048 ms | 315/669 | 158 | 1 |

The [quiet-only patch](archived-k0-quiet.patch) uses the archived conservative phase guard. It leaves the current cold helper for noisy edges and leaves the generic tags unchanged. It does not restore the older packed dispatcher, one-edge correction, or `ROOM_DIRECT_STATE`. Under the archived tape, this isolated candidate wins **1.672 ms** and **37** failed physical refill IDs, adds no new IDs, and reaches within **0.161 ms** and **11 failed refills** of the old packed build. PCM matches the current control until after the first control failed refill (control first failed 320; first differing PCM half 322). Same fixture/tape and verified SRAM on all arms; still analyze shifted physical arm epochs independently of logical event state. The unchanged release gate fails; current qualification of the unlike and no-admission cases is pending. This patch is recorded as a candidate, not enabled in the shared profile yet.

[Quiet candidate replay](full-sram-827-archived-quiet.json) · [Repaired current control](full-sram-827-archive-timing.json).


## Unlike / non-admitting qualification: not a universal gain

All six arms passed the live SRAM gate, and each control/candidate pair received identical staged MIDI. The positive #657 route improves in either lane order. However, the generic-wide insertion is not safe to integrate as-is:

| Current repaired Pro scene | Peak control → quiet-branch candidate | Independent misses | Control-first miss → first differing PCM half |
| --- | ---: | ---: | ---: |
| #657/#900 | 14.079 → 12.812 ms | 351 → 310 (41 recovered, no new physical IDs) | before half 820 |
| #900/#657 | 14.069 → 13.136 ms | 352 → 338 (14 recovered, no new physical IDs) | 725 → 727 |
| #867/#900 | 12.713 → 12.818 ms | **269 → 319** (73 new, 23 recovered physical IDs) | 725 → 741 |

The latter is a repeatable issue to understand, not grounds to hide the positive results or to enable the variant globally. Pre-miss PCM has not shown a difference in these paired captures; bytes after independent DMA failure do not by themselves indicate a synthesis change. Observe actual waveform admission and productive core service on the late #867/#900 callback and isolate the check to the existing K0-only leaf to avoid adding work to every generic oscillator. That code path is separate from the accepted cold K0 helper. The flag remains off in the shared candidate.

[Both unlike orders and fallback guard](archived-k0-quiet-cross-tests.json)
