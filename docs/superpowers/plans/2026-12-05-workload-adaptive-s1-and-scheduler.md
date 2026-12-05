# Workload-adaptive Synth One and scheduler implementation plan

> **For agentic workers:** Use Superpowers test-driven development, systematic debugging, and verification before completion. Use subagent-driven development or executing-plans for each independently testable task. Keep DSP and scheduling changes separate until each has a verified before/after result.

**Goal:** Get full-arrangement playback to zero dropouts in both Bass placements by using the cheaper exact Synth One path only when the current workload benefits, then balancing the remaining work across both cores.

**Architecture:** Select each lane's rendering path after the existing smoothing/control preparation, once for an unchanged span, not by factory preset ID. Retain the full renderer as the reference and immediate fallback. Separately, keep the present scheduler in charge while an offline shadow model compares measured starts, private work, ordered mix, and actual deadlines for legal alternatives. A route change must beat stock on independent refill evidence, not just a peak.

**Tech stack:** DnBOX C firmware, the pinned JieLi/AC79 build, strict Pro/Elite emulator, exact raw DMA scorer, Python receipt/provenance checks, host C differential oracles.

## Constraints and evidence

- Keep the 10.809 ms release target; 11.605 ms is the physical flip interval, not a substitute. Zero audible dropouts, zero independent DMA misses, zero firmware XRUNs and zero guard activation. Report these separately. Preserve synthesis, 6+6 voices, FX, tails, ordering, buffers, latency, limits, and existing Bluetooth controller. No hardware writes or defaults before qualification.
- Start from firmware source `313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2` and the corrected runner `673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e`. Freeze controller, image lineage, project, note/parameter tape, musical frame and board within each comparison. Test both orders. Cross-board claims also require same-timestamp input order.
- In #863/#637, voice-body costs follow the preset (3.609/3.837 modeled ms) across cores. Bass B starts 0.72–0.78 ms after A because it follows the 808 on its core; B's actual mix wait is at most 4 µs. Do not spend the next iteration removing that wait or assuming equal work means equal time.
- The standalone oscillator K2 edge check reduced missed refills on both boards and orders across #863/#637 and #715/#859; saves do not combine automatically. The triangle variant regressed unrelated presets by increasing generic work even where its intended shortcut did not help. An isolated route swap saved 461 µs without recovering any refills, and the same strategy hurt one reversed near-deadline workload. Never force a preset-based route.

## 1. First deliver the adaptive S1 kernel

**Files:** `firmware/src/dsp/s1c/s1c.c`, the existing host differential harness, and `adaptive-k1.h` / `test-k1.c` as the leaf oracle. Keep feature flag default off.

- [x] Prove safe positive-K1 quiet-edge phase and sample math in isolation (5,483,520 comparisons); preserve fallback input when controls move, the epoch changes, or the exact edge check disallows the shortcut.
- [ ] Use the existing moving-smoother scan to select the oscillator implementation at span entry. Admit finite positive kind-1 fraction only with the same exact waveform/controls for the span; use the existing BLEP fallback on edge hits. Keep non-admitted K0/K2 and worker state on the original path. Do not duplicate the whole generic renderer or bake in preset IDs. Audit target ELF, SRAM use, and dormant code generation.
- [ ] Measure dispatch savings, not just the cached middle value. The latter is only about 8 µs per busy oscillator. Test #863/#637 as positive, #867/#827 as only a proposed non-admitting witness until branch counts confirm it, and #867/#900 to expose one admitted lane/order. Require actual runtime branch counts, both orders, and no new inactive-path slowdown. Keep a same-layout off control as well as clean stock.
- [ ] If it wins, stack only with independently verified K2; measure combined vs each individual comparator. If the leaf gains are too small, use scoped voice attribution to remove repeated FM/control work in both lanes before another cosmetic code change. No approximation or state skipping without a separate sound and state proof.

## 2. Adapt placement only with evidence

**Files:** `firmware/src/app/engine.c` plan and cost capture; passive emulator benchmark code; `adaptive_shadow.py` / `adaptive_provenance.py`. Do not change production dispatch until the on-target test passes.

- [x] Verify the shadow pilot on three held-out route experiments and 25 offline checks. The captured alternatives missed all three target refills; the pilot retains stock. This proves safe rejection, not faster playback.
- [ ] Collect legal route 6/10 observations from stable 256-frame, pre-guard dual-S1 workloads. Key by live voice/envelope occupancy, synthesis path flags, FX, drum and BREAK work, parameter/transport generation, and board/lease/worker mode. Keep separate private work and ordered mix observations by actual core. Do not use smoothed cost from an idle or different-voice span as heavy-onset evidence.
- [ ] Use independent matching repeats and held-out pairs. Require permitted jobs, adequate measured alternate headroom, unguarded valid state and no independent DMA miss; retain the existing 1/16 margin and stock fallback whenever the context changes or evidence is stale. No production exploration or hysteresis relaxation.
- [ ] Run same-firmware off/on for both Bass positions, with one measured intervention first. Confirm which original logical work moved at each newly failing physical ID, while still counting every physical failure. Compare actual number of on-time refills, state/audio parity and the first bottleneck. Only then try the combined renderer+planner.

## 3. Prove coverage in parallel, not after the fact

- [x] Queue all 906 as 1,812 resumable 8.5-second diagnostic rows (453 unlike pairs, two placements and two boards). Keep completed, valid-load and rejected rows distinct. Do not say this covers every pair combination or that a planned row passed.
- [x] Build both stock-compatible S1-STRESS-MAX project orientations; all 128 edited values per scene survived reload, pack unchanged. Native first short validation is queued, not a claim of maximum.
- [ ] Verify actual branch admission and full load, then run one-minute stress on the worst independently observed cases. Include direct six voices, fast stereo Delay, distinct waveform/FM paths, and separate authored ARP, BP/HP, release/retrigger and parameter-transition stages. Chicago requires a separate S1+Chicago pair because there are two bass lanes. Keep #715/#859 for later refill behavior and #111/#810 for recovery sensitivity; the latter is not presumed to use band-limited K2.
- [ ] Before enabling any default: full approved matrix, both boards/orders, sound/state parity and independently witnessed 0 missed refills, 0 dropouts/guard/XRUNs, ≤10.809 ms. Check reserve/map and review all new or moved failures against pinned receipts; no Nightly, main, force-push or physical-device action during this diagnostic work.

## References

The linked evidence and tests are on draft PR #1038: [Bass launch/mix trace](../../engineering-delivery/refill-debug/wet-bank-manifest/BASS-START-AND-COMMIT.md), [native generic work](../../engineering-delivery/refill-debug/wet-bank-manifest/PAIR2-WET-COST.md), [K2 cross-board recovery](../../engineering-delivery/refill-debug/wet-bank-manifest/PAIR10-K2-CROSSBOARD.md), [adaptive S1 leaf](../../engineering-delivery/refill-debug/wet-bank-manifest/ADAPTIVE-S1-K1.md), [shadow scheduler](../../engineering-delivery/refill-debug/wet-bank-manifest/ADAPTIVE-SCHEDULER-SHADOW.md), [synthetic stress](../../engineering-delivery/refill-debug/wet-bank-manifest/S1-STRESS-MAX.md), [full-bank queue](../../engineering-delivery/refill-debug/wet-bank-manifest/WHOLE-BANK-QUEUE.md).
