# Profile finding: optimize the generic oscillator shape path first

The strongest next DSP experiment is an exact pure-triangle fast path in the generic oscillator, followed by a review of the general band-limited shape path. The current native code calculates BLEP values that the pure-triangle result does not use. This is a source and instruction-level hypothesis; no new candidate was built or measured in this analysis.

## Evidence and scope

This is the one completed public-emulator TPROF diagnostic for preset **#660, Synth One owner B**, requested window **6,000–6,500 ms**, eight-second shot, configured **360 MHz**, on corrected permanent-placement source `f4dc922ec54f675852b015ada0fe6500136b743e`. The ELF SHA-256 is `509951f7a92a0fff3cd55b0fda8bbc13987ffdaf89d9536ade1930755c7933c7`.

The capture passed all 150 parameter-word comparisons, the six held-note witness, arrangement/owner/program checks, both wet effects, unchanged seed, full 158,400-byte delay-ring allocation, and resident-code identity. Its final guard count is **1** and full-drum-tail status is **false**. Guard onset relative to this profiling window is unknown. Consequently this is a valid diagnostic of the captured workload, with a guard-related workload limitation; it is not evidence of unguarded full-tail performance.

There is **no DMA witness**, callback-deadline verdict, or physical-hardware qualification. The canonical strict summaries were not changed by the diagnostic. Exact profile endpoints are not emitted by the unmodified profiler.

## Denominators and mapping

| Quantity | CPU0 | CPU1 | Both cores |
|---|---:|---:|---:|
| Weighted PC samples | 22,501,093 | 22,501,093 | 45,002,186 |
| Derived sampled span | 500.024288889 ms | 500.024288889 ms | 1,000.048577778 core-ms |
| Flash-cache line misses | 108,725 | 18,234 | 126,959 |

One weight is 64 internal ticks / 8 ticks per configured physical cycle = 8 cycles. The derived span uses 360 MHz. These are profile denominators, not callback durations. CPU0 is sampled at its pre-step PC; CPU1 is sampled at its current PC after that step. This deterministic, flat PC sampling has no caller stack and cannot supply inclusive costs or exact call counts.

Permanent execution PCs in `0x01c08000..0x01c143dc` are mapped back to the ELF by subtracting the verified unsigned delta `0xffc07e80`. The retired lease has delta **0**, so its code is executed at the linked XIP addresses. All 50,140 resident bytes match the linked app. Fixed app RAM code is mapped directly. The controller image occupies `0x02087000..0x02096070`; its staged SHA-256 is `a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984`.

The app ELF has no DWARF source-line table. The supplied instruction listing therefore gives exact native PCs and operations, while source relationships below come from explicit source review. Known assembly IRQ entry extents are bounded by the next ELF symbol and recorded separately. Every mapped sample resolves to a decoded R3 instruction; function and region totals conserve both denominators exactly.

## What the two cores spend time doing

Shares below use each core's complete sampled denominator and are exclusive.

| Function or explicit group | CPU0 | CPU1 |
|---|---:|---:|
| `voice_run_generic` | 9.635% | 4.996% |
| `shape_morph` | 6.494% | 2.961% |
| `osc_pair` | 3.894% | 2.305% |
| **Those three generic-voice functions together** | **20.023%** | **10.263%** |
| `s1c_render` | 5.776% | 0% |
| `split_upper` | 0% | 0.668% |
| `finish_room_span` | 2.683% | 0% |
| `phaser_ch` / `s1u_phaser_run` | 2.487% / 0.704% | 0% / 0% |
| `d9_render` / `d9_render_sd` | See full table | 5.236% / 1.639% |
| `fx_reverb` / `fx_delay` | See full table | 2.107% / 1.419% |
| `original_chicago_voice_span` | See full table | 1.179% |
| Controller XIP, without symbols | 0% | 48.597% |
| `fm1_c1_main` dispatcher/maintenance | 0% | 6.629% |

CPU1 also executes the 808 lanes and shared DSP primitives listed in `profile-analysis.md`. In particular, the symbol `voice_run` is an 808 helper, not the Synth One generic voice. Controller activity is real observed activity, **not idle credit**. The dispatcher includes controller polling and maintenance as well as job handling; its whole share is not a spin-loop measurement.

CPU0 has substantial input/UI activity outside the named DSP functions. This profile does not identify which portions overlap a particular audio callback, so those average shares do not justify cutting UI work, lowering input/MIDI service, or claiming available callback time. Similarly, the flat two-core totals do not determine the number of Synth One frames that successfully used the worker.

### Polling, separated from useful DSP

| Exact body or all-caller API | CPU0 weights | CPU0 share | CPU1 weights | CPU1 share |
|---|---:|---:|---:|---:|
| S1 main ready-poll body, linked `0x0200a9c8..0x0200a9f6` | 383,132 | 1.7027% | 0 | 0% |
| Worker release-window check, `0x0200b1e0..0x0200b1ec` | 0 | 0% | 2,824 | 0.0126% |
| `plat_cpu2_busy`, all callers | 585,244 | 2.6010% | 0 | 0% |
| `plat_cpu2_sync`, all callers | 184,749 | 0.8211% | 5,843 | 0.0260% |
| `plat_cpu2_wait`, all callers | 865 | 0.0038% | 0 | 0% |
| LCD completion-poll body, `0x02021942..0x02021950` | 665,268 | 2.9566% | 0 | 0% |

The S1 body excludes costs inside its busy/sync/timer callees. The API shares cannot all be added to it because other engine paths call the same APIs. The worker range includes the normal check on each tile, so its number is an upper bound on exclusive instructions spent on actual backpressure. The main/worker asymmetry is evidence of waiting on worker output during this window, not a diagnosis of handoff timing or an offload-success percentage.

## Cache misses: exact line owners and limits

The histogram records both instruction-fetch misses and XIP `read32` data misses. Each record is a 64-byte line, and several lines cross function boundaries. The analyzer retains every overlapping function/object, and does not allocate ambiguous lines to a single function.

CPU0's largest single-function-overlap aggregates are `smc_poll` **20,989**, `input` **19,372**, `smk_wheels` **13,718**, and `fm1_cstart` **7,443** misses. These are overlap labels, not caller-level causality. The top raw lines include `0x0202d180` (**2,338**, spanning `smc_ui_cancel`/`smc_ui_off`), `0x0202d140` (**2,338**, three input helpers), and `0x0203d1c0` (**2,320**, `input`).

CPU1's top raw lines are `0x02060580` (**104**, `original_voice_gain_prepare`), `0x02010580` (**103**, `original_fma_compact_bits`), and `0x02020380` (**87**, spanning Chicago peer render/retire helpers). Its largest single-function-overlap aggregates include `fx_delay` **808**, `original_chicago_voice_control_admitted` **594**, and `original_voice_gain_prepare` **559**. Full line receipts are in the JSON.

The generic S1 functions are already resident. Their measured costs now provide stronger grounds for a DSP-body experiment than another speculative placement change. The profile does not convert miss counts into hardware latency or deadline savings.

## Ranked next candidates

### 1. Exact pure-triangle fast path, then bounded general-shape cleanup

In the actual linked `shape_morph`, `t / dt` occurs at **`0x02006d64`** and `(t - 1) / dt` at **`0x02006d88`**, before the shape loop selects the waveform. The function also computes both saw and triangle values before the loop. Those hoisted calculations execute even for a pure triangle. This is visible in `selected-instructions.tsv` and follows the current source loop in `firmware/src/dsp/s1c/s1c.c`.

The independently verified #660 target words decode to **I1=0, I2=1, BLE=1**. The first oscillator therefore exercises the unused-work case. An early `k == 0 && !(f > 0)` path that evaluates the existing triangle expression can avoid the general BLEP body. Placing it before the helper call may also avoid a large register-save frame, subject to the actual compiler result. Any general shared-BLEP rewrite must first recognize that this compiler already hoists the unshifted BLEP calculation once; merely introducing a shared C temporary is not proof of native savings.

Preserve the current phase update, all shape formulas, the exact interpolation order, and the general fallback. In particular **do not replace the `f == 1` blend with the second shape alone**: the existing rounded `y + f * (next - y)` is not generally interchangeable with that simplification. Directed phase/step/shape-boundary exactness and a linked-code inspection should precede the matched strict scene pair. No numerical or timing success is claimed here.

### 2. Phaser common coefficients and bounded unchanged-math reduction

`phaser_ch` and `s1u_phaser_run` together account for **3.191% of CPU0** before their shared math callees. Source `firmware/src/dsp/s1c/s1u.c` recomputes the same `expf(-3.14159f * width / sr)`, its square, and `-2*g` for both stereo channels at every sample. An exact shared coefficient calculation for the pair is a smaller, well-scoped follow-up.

The channel routine also calls cosine four times per channel; the generic cosine path performs full range reduction. A separately proved bounded input path could retain the existing polynomial and operation order while removing only a provably zero reduction. This requires an explicit domain guard and the original fallback. The profile's shared `fm_cosf`, `fm_wrap_pi`, `fm_sin_pi`, and `fm_floorf` costs cannot all be assigned to the phaser, so they are not presented as a recoverable gain estimate.

### 3. Generic per-frame control reuse or call-frame reduction

The generic voice body is the largest individual named DSP function. Reusing genuinely common, current-frame controls across active voices or keeping control-tick register pressure out of ordinary samples is a reasonable later experiment. The correctness burden includes mixed per-voice control countdowns, envelope/mono events, changing waveform/filter/BLE controls, both owner copies, fallback paths, and exact RNG progression. This is broader than the first shape experiment and should follow its result.

For this scene, **SEMI1=SEMI2=0**, and the two generic semitone `fm_exp2f` call sites have zero sampled weight. Semitone caching is therefore not the best first target for #660. This does not assert that those calls are unimportant for other presets.

## Reproduce this analysis

Set `WORKSPACE` to the recovered task directory containing the immutable source/build and diagnostic files; the command uses existing artifacts only:

```sh
cd "$WORKSPACE"
python3 -B recovery-runtime/analyze_placement_profile.py \
  --execution recovery-runtime/diagnostics/placement-fixed-p660-owner-b-6000-6500ms-8s/execution.json \
  --load-verification recovery-runtime/diagnostics/placement-fixed-p660-owner-b-6000-6500ms-8s/load-verification.json \
  --source placement-native-source \
  --toolchain recovery-runtime/jieli-linux-toolchains-20260730.1 \
  --controller recovery-runtime/nightly-payloads/published-controller.bin \
  --output recovery-runtime/diagnostics/placement-fixed-p660-owner-b-6000-6500ms-8s/analysis
```

The analyzer verifies the recorded raw-input hashes, staged controller identity, reviewed source files against the frozen Git commit, mapped instruction PCs, and all sample/miss sums. It invokes only `readelf` and R3 `objdump`. Required external inputs are the exact ELF, pinned toolchain, controller image, completed raw profile, existing full-RAM receipt inputs, and matched source checkout. No compiler or new guest was run for this task.
