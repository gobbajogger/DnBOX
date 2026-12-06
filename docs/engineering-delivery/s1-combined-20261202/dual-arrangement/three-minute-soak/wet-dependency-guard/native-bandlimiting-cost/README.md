# The band-limited oscillator hotspot on the real Pro callback

Diagnostic on draft parent `a24f21f3c156a72a1c872367e5a046eb0fbe30a9`. No release settings change. This fixes neither release timing nor dropouts.

## What was measured

Two 8.5-second strict 360 MHz Pro runs, #867 A/#900 B and the reverse, with the same 12-event held MIDI tape, loader, legacy controller and exact 906-preset/BREAK assets. Each replay has 671 independently witnessed flips (669 scored after priming); both presets held six notes after 4.415 s. Run an unchanged baseline, a passive stage pass, then a passive bounded operation-charge pass. Each order reproduces the baseline's PCM, terminal RAM, independent DMA records, NOR and outgoing host-tape logs byte-for-byte; there were no virtual flash writes.

Both worst fully observed held callbacks were logical half **326**, crossing partial DMA edge **336**, using the `in_audio` stores and independent DMA timestamps rather than two adjacent DMA edges. Renderer time: **15.025 / 15.045 ms** in the two orders. Each core executed 3,072 generic voice samples. Core 0 called `shape_morph` **6,144 times**, occupying **2.415 ms** in the emulator's model; core 1 did not call it in either lane order. Main oscillators, including `osc_pair` plus that band-limited helper, charged **3.313 ms on C0 / 1.179 ms on C1** in both orders. `voice_run_generic` *exclusive* charged 2.806/2.844 ms. Identified voice FM+phase-step source lines charged ~0.252 ms/core; inlined sine helpers and unassigned lines are not included in that FM subtotal. Full diagnostic per-core charges and line ranges are in `charge-*.json`. Identical copied-machine bytes were verified when using the debug ELF for line lookup; ambiguous lines remain unclassified.

These are modeled base op charges, excluding additional XIP fetch stalls, not exclusive wall-time savings or physical timing. The two cores overlap. The ~2.4 ms routine is not all removable.

## Exact diagnostic shortcut

The profile already defined `DNBOX_DIAG_S1_INTEDGE=1`, but the exact pinned compile unit did not contain the code behind that flag. Earlier experiments using the helper and this baseline are therefore not interchangeable. The existing conservative helper skips only cases where the original band-limited edge corrections are exactly zero. It never substitutes an approximate waveform. Step limits, original rounded phase thresholds, original morph arithmetic and fallback all stay intact.

The inline restore exceeded protected RAMHOT and hit the delay/queued/CRT linker assertions. A smaller outlined attempt still exceeded RAMHOT. The fitting `intedge-cold.patch` keeps the fast test copied and the exact fallback in XIP, using a checked absolute `li.u32 + call register` target so executing the copy does not relocate the flash target. The original delay ring remains **158,400 bytes** and no guard or placement assertion was relaxed. Image **550,840 → 551,400 bytes**; ordinary RAM **99,504 bytes** and pool **123,984 bytes** unchanged. Installed flash/hardware never touched.

The archived phase/oracle test passed **7,200,000 output-and-phase comparisons** at each of -O0/-O2 (1,783,320 admissions per run). Host 906 + 14 directed edits matched raw PCM and typed engine state for all three candidate shapes, with 5,863,635 / 406,498 nonvacuous admissions in the factory/directed runs. See `host-parity.json`.

| Held Pro short test | Stock peak | Placement-only peak | Guarded exact path + XIP fallback | Independent failed halves |
| --- | ---: | ---: | ---: | ---: |
| #867/#900 | 15.025 ms | 15.056 ms | **13.936 ms** | 352 → 352 / 671 |
| #900/#867 | 15.045 ms | 15.076 ms | **13.888 ms** | 352 → 352 / 671 |

Within each pair every captured audio byte, all failed edge IDs, 176 XRUNs and one guard event were unchanged. The candidate DMA arm shifted 31,667 eighth-cycle ticks earlier (~11.0 µs); the whole-system peak is improved by 1.089 / 1.157 ms, not an isolated same-tick proof or a release pass. A placement-only control relocates the fallback but never skips it; it was 31 µs slower than stock in both lane orders. Against the placement control, the exact shortcut improves the end-to-end peak by 1.120 / 1.188 ms, with a DMA arm delta of -11,978 eighth-cycle ticks (~4.16 µs), the same failing edge sets, byte-identical PCM and unchanged XRUN and guard counts. It therefore is not a layout-only speedup. This still does not identify an exact same-tick per-function saving.

## Reproduction

Restore the exact source, vendor prereqs, Rust 1.95 and emulator pinned by `restore.sh`; keep all scratch separate. For the emulator, use the three new files from `fixture/emulator-dma-witness.patch` (DMA source plus its two test files), then apply `guarded-dsp/realtime-playback/public-emulator.patch`, the archived `dual-arrangement/passive-stage-observer.patch` (expand stage range to `self.periph.ms() < 3500` as early-return condition), and `observer.py` with `dual-arrangement/pair-657-900/cycle-attribution/cycle-observer.patch` as argument. Paths above are in the pinned docs. Run `build-emu.sh`. Modeled runner SHA-256 `b366e797aab16c8befe6d9ea351d8c8a2cea1c6ad88902b8da2a10a6d4b870b1`.

`prepare.sh` builds the unmodified Pro ELF and both exact project objects. For the debug build use identical native inputs with `line-settings.json`; only DNR3 build link ID differs in the four bytes of the program image, and each translated code interval is separately compared. `launch.sh NM base|stage ORDER` then `launch-cost.sh TOOLCHAIN_BIN` verify exact paired observations. Candidate `cold` and control `place` each use a fresh copy of the exact pinned tree, one patch in this directory, the same native flags and settings. Build as `native-cold` / `native-place`, then `launch-optimization.sh TOOLCHAIN_BIN cold|place`. Use `compare-opt.py ORDER cold|place` to re-score. Host fixture files and exact package/seed pins are the adjacent [exact-control-reuse checkpoint](../exact-control-reuse/README.md). Nothing is applied automatically.

This result justifies retaining the variant as a performance candidate only. Before enabling it, require a true release-bar run, both boards, all agreed heavy unlike and ARP/service loads, exact independent refills, zero guard/XRUN, preserved sound and no new latency.
