# DnBOX Full-Arrangement Real-Time Playback Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Use the full applicable Superpowers workflow, including systematic debugging, test-driven development, independent code review, and verification before completion. Every Work thread passes these requirements down to its subagents.

**Goal:** Qualify the realistic complete arrangement for uninterrupted real-time playback on SMK-37 Pro and Elite, both lane orders, without reducing sound or work to make the numbers pass.

**Architecture:** Use one named pinned A/B baseline per board/workload, with one separate historical reference. Attribute what actually delayed each bank, independently optimize the expensive work in two nonoverlapping Work threads, and combine only verified wins through one integration owner.

**Tech Stack:** [Pinned PI32v2 LLVM + native WL82 Bluetooth together](../../FIRMWARE-DEPENDENCIES.md), AC79 SDK V1.2.14, strict emulator with independent DMA and actual SRAM execution gates, host bank tests. JieLi 20260730.1 and the prior controller are historical only.

**Spec:** [SRAM benchmark qualification](../../engineering-delivery/refill-debug/BASELINE-QUALIFICATION.md) and the acceptance criteria below. Current evidence: [first misses in both orders](../../engineering-delivery/refill-debug/SRAM-MINUTE-FIRST-MISS.md), [fused K0 decision](../../engineering-delivery/refill-debug/FUSED-K0-SCREEN.md), [stress harness](../../engineering-delivery/refill-debug/s1-path-test/).

## Global constraints

- Qualify both legal arrangements in both placements on Pro and Elite: **dual Synth One** with six sounding voices per lane, and **Synth One + live Chicago** with six sounding S1 voices and Chicago on the other lane. Both families retain Delay, Room, full 808 and 909, BREAKs and tails. Authored ARP, transport and live edits get additional cases. The firmware has [two bass slots](../../../firmware/src/seq/pattern.h#L17) and [one backend per slot](../../../firmware/src/app/original_runtime.h#L18-L23); a third simultaneous live synth would be a separate capability, not a fixture edit. No PSRAM, extra buffering or latency, weaker thresholds, shorter tails or lowered voice count to pass. Do not change controller or toolchain in a DSP A/B.
- Use the repository's actual fit gate: nonnegative XIP free bytes and at least 512 B of usable pool margin, without crossing app, static RAM, stack, controller, or protected-code bounds. The retired 1,024 B and 8 KiB fixed floors do not apply. In ordinary builds the pool reservation is 0 B; the optional Bluetooth canary reserves its own region only in that diagnostic build. Use usable pool margin, not raw free space, to score fit. Do not accept fallback-to-flash, reset, or an ambiguous DMA witness as an SRAM result.
- Stop when the agreed qualifying matrix passes, not when a peak drops or a single preset passes. For each final row require clean audio continuity, 0 independent missed refills, 0 firmware XRUNs, 0 guard interventions, and peak at most 10.809 ms. Record these separately. Emulator evidence does not imply completed hardware signoff.
- No hardware writes, production changes, publishing, force-pushes, or GitHub Actions. The root is sole integration writer on draft PR #1038. Work threads and their focused subagents work in owned isolated locations. They verify the computer, checkout, tools and fixture hashes before use.

## Review focus

- A renamed or rebuilt image masquerades as a baseline; two runs with different musical work are compared.
- Copying to RAM is mistaken for actual SRAM execution; boot reset or missing trace is silently accepted.
- Observers shift output, or a shorter replay is treated as identical beyond its proven common prefix.
- A faster peak hides new deadline failures, audio instability, lost tails or guard engagement.
- Two individually good changes do not compose when run together or with lane order reversed.

## 1. Pin the baseline and finish the current handoffs

**Owner:** root integration. Current regression thread owns e739 attribution; current voice thread owns its isolated experiment.

- [ ] For each current A/B record source commit, effective compiler/linker arguments and ordered overrides, ELF and package hashes, emulator, controller, toolchain, arrangement and preset order, exact MIDI tape, guest duration and clock. Record which backend and fast paths actually execute. A nominal flags file is not the effective build. Verify inputs before a build or replay. Preserve the historical 12.887 ms dual #827 result as a separate reference, never silently pick it as another current baseline. The recovered vendor/legacy stock-split Pro ELF begins `78d78c27`; it is historical, not interchangeable with the required pair. Freeze a verified combined-profile baseline on each board before comparing new candidates.
- [ ] Run `run-sram-gated.sh` and `score_sram_baseline.py`, with `score-minute-sram.py` for the pinned minute tape. Verify live relocated PC, one uninterrupted DMA epoch, zero resets/writes, accepted input events and complete bank coverage. The archived 14.113/14.107 ms minute controls remain valid only for their exact historical profile; do not rerun them unless a pinned input or test question changes.
- [ ] Accept the e739 trace only where the short observer capture matches its unobserved PCM and DMA prefix through the scoped buffer, hold/release state and preceding buffer fingerprint. Keep fused K0 disabled unless the cause is fixed and the negative tests pass. Treat changed failure IDs after a prior miss as leads requiring matching musical work, not self-proving regressions or recoveries.
- [ ] Read each Work thread's exact commands, logs, and open issues. Mark each result accepted as evidence, failed, or narrowly blocked. Do not wait for one optimization implementation to finish if the handoff already gives a concrete architectural blocker.

## 2. Split full-arrangement diagnosis into two accountable Work threads

**Owners:** two new visible Work threads after the current handoffs. Use parallel subagents for separable evidence capture and review; one owner per patch.

- [ ] **Voice and wet effects:** own `firmware/src/dsp/s1c/` analysis. Measure actual generic/prepared voice, oscillator/FM, filter/control, and independent Delay/Room/Phaser work on the first miss and a dense steady miss, in each lane order. Check admission when editing, octave and filter/BLE changes, and compare exclusive cost rather than adding nested spans.
- [ ] **Arrangement and deadline:** own `firmware/src/app/engine.c` and callback/worker handoff analysis. Measure drums, BREAKs, Chicago, mixer/output and waiting separately against the same timeline. Establish which core or final write is actually late. Keep scheduler-only ideas only if they demonstrate useful time on the critical path without extra latency or loss of work.
- [ ] Each thread returns at least one cost table or a measured blocker, exact matched window evidence, the predicted savings for its single best next change, and a falsifier. No duplicate emulator runs. Do not change code solely to improve an aggregate counter or chase a preset-specific exception.

## 3. Prove, screen and integrate changes one at a time

Use the [fast optimization workflow](../../engineering-delivery/refill-debug/FAST-OPTIMIZATION-WORKFLOW.md) as the operational entry point for new experiments. Before a build, check archived duplicates and bind the effective source/build and reusable input kit. Before emulator work, reserve output capacity using the [storage layout](../../engineering-delivery/refill-debug/REPLAY-STORAGE.md). Use the shortest exact two-placement replay that contains the implicated block, and require its automatic paired verdict before a full minute. Record measured phase time and only credit exposed deadline work; no warm-start claims until strict A/A parity. The root works directly with scoped Dot agents for this effort.

- [ ] For each hypothesis write or reuse a focused red test or failing performance witness. Exercise both the intended path and an excluded or transition path. Test K0/K1/K2 edge boundaries, FM and filter modes as applicable. Use `s1-path-test/run-bank.sh` for the 906-preset PCM/state and 13 live-edit host comparisons. If intentionally non-bit-exact, check audibility on clean matched playback; never use post-dropout PCM to judge the sound.
- [ ] Build isolated candidates. Check vendor link, flash and pool reserves, SRAM control-transfer audit, then short matched emulator A/Bs on both unlike orders, including #867/#900 as a negative screen. Count failures and guard separately from timing, identify any new real late-buffer case and reproduce its cause. Do not extend an already failed short experiment to a full minute.
- [ ] Promote a candidate to the integration branch only after independent spec/code review and verified gain without a repeatable harmful case. A neutral row is not a failure. A material improvement on only one path is worthwhile if it does not tax other paths. A lower peak by itself does not excuse new confirmed late buffers or audible damage.
- [ ] Stack each proven change onto the single integrated candidate so savings do not remain on separate branches. Rebuild, rerun dependent checks and same-work comparisons for the combined candidate, and attribute any new regression before keeping that combination. Update draft #1038 with the exact commits, results and one next action.

## 4. Escalate if small wins cannot meet the deadline

- [ ] Recompute critical-path headroom from the latest combined candidate. If the same dominant stage remains red after two distinct measured changes, stop retrying near-duplicate flags. Propose a structural change (e.g. sharing repeated per-voice work safely over a span or restructuring independent wet work), with a native fit estimate, state/phase invariants, and a falsifiable prototype.
- [ ] Use Superpowers brainstorming and writing-plans before implementing a structural rewrite. Require the prototype to beat the same limiting cases and preserve generic/edge fallbacks, live edits and authored behavior. No permanent change unless the small tests show that it is worth the broader qualification.

## 5. Run the complete acceptance matrix

- [ ] Run the [committed 182-case matrix](../../engineering-delivery/s1-combined-20261202/dual-arrangement/dsp-followup/release-matrix/known-cases.json) (SHA-256 `e2098be934955629c37eeee2c9612faea245e16e3b6be48ca6cf8898be4ef353`) and all [explicit companion cases](2026-12-04-dnbox-full-arrangement-companion.json) on the same final candidate for each board. The base matrix's 8.5 s/24 s rows do not cover the reverse #900/#867 or any 60-second row. Freeze the companion project and tape inputs and attach matching proof receipts; a missing case, fixture pin, or admission proof is not a pass. Include one-minute changing load, unlike presets and reversed order, full wet/kit/BREAK work and live Chicago in its dedicated mixed-engine family, authored ARP, note stealing, sustain/live edits, explicit full tails, and concurrent services. Confirm actual sounding voice counts. Run directed positives and fallbacks, and retain the 906-preset bank correctness check; neither substitutes for the final native-emulator arrangement.
- [ ] Audit audio continuity separately from DMA metrics and repeatability. Use the original setup and full tails. Record independent verified DMA, firmware XRUNs, guard and worst peak. Require every pinned acceptance row to pass, then report hardware verification separately; do not publish or touch a device.

## S1 high-load coverage priorities

The [whole-bank native screen](../../engineering-delivery/s1-combined-20261202/dual-arrangement/whole-bank-cost/results.md) and [observed structural coverage](../../engineering-delivery/s1-combined-20261202/dual-arrangement/coverage/README.md) establish priorities, not interchangeable baselines. Keep the #867/#900 negative comparison. Also cover historically expensive #867/#827 and #867/#657 in both orders; #656/#627 in both wet placements; the independently hard #627 single-S1 arrangement; and authored dual #900. The companion explicitly mirrors the missing short #657/#867 and extends both prior heavy classes and the authored case to a minute on each board. Four additional minute recipes cover #627 plus live Chicago in both lane placements on both boards. Keep the original dual-S1 baseline bridge unchanged; it cannot prove live Chicago.

Before calling a synthetic high-load combination representative, verify actual polyphony, enabled and active wet processing, observed oscillator/BLEP/FM/filter branches, and real event application. Exercise LP/BP/HP with BLEP both on and off and legal transitions. The host bank sweep and directed unit probes find silent correctness failures and missing branches; they cannot prove final native cost. Start with the highest observed relevant cases on the same current binary, broaden to every pinned heavy case, and add a fixture when a newly measured compatible combination is worse. No preset whitelist or claim of mathematical maximum load. S1 renderer changes take priority; non-synth experiments remain read-only until this engine work has a verified handoff.
