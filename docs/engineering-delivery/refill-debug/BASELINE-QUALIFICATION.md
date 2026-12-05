# SRAM benchmark workflow: refuse flash fallback

The archived dual #827 SRAM replay remains the historical reference. A new control/candidate pair may isolate one code change, but it does not replace that reference unless the workload, executable residency, controller, model, runner and witness match. **Do not report a timing from the flash recovery path as an SRAM baseline result.**

## Reproduced failure

The recent opt-in Pro image copied all **50,300 bytes** of the permanent audio block to SRAM; those bytes matched its ELF load image at the end of the observed run. It did not execute that copy during the scored fallback epoch. The first boot faulted, issued a chip reset through PR_PWR, then the retained controller boot guard withheld the SRAM execution boundary. The second audio core was still active after the reset. The boot recovery path correctly preserved ordinary operation by executing from flash.

Exact failing ELF: `3fae3f715aa901f9d9522c7077ea6eebc795716c656846eee84ee8c394e88f64`. The retained record shows a core-0 PC-window fault at `0x01c39db0`, with return PC `0x01c1b0ea`. The former is in the mixer's delay ring. This matches the vendor-linked relative call from `s1_patch_boundary` to `engine_s1_patch_pending`: relocating the caller adds the SRAM delta to the encoded target too. An explicit absolute XIP call corrects that site. Fixing only that site was insufficient: the next boot exposed another invalid copied caller. The exact pre-fix image contains **75** decoded relative control transfers leaving their permitted copied-code domain, not one isolated bad instruction. [Preflight output](baseline-sram-closure-red.txt)

The measured #827 **16.505→15.422 ms** short A/B remains a local flash-mode diagnostic; same PCM and same misses. The older 12.887 ms dual #827 Pro result [proved hot SRAM residency](../s1-combined-20261202/dual-arrangement/pair-657-900/kind0-dispatch-tag/packed/README.md) with a different archived build and replay. It is not valid to attribute the entire gap to one factor. The current 60-second #657/#900 forward diagnostic also ran in flash: **16.067→15.111 ms**, **5,170/5,170 active refills missed in each arm**, **2,589 XRUNs**, guard **1**. It is not the SRAM acceptance run.

## Required before accepting an SRAM timing

1. Preflight the **exact linked image**, not the intended source or a different build. [audit_sram_calls.py](audit_sram_calls.py) compares the vendor and independent decoder's PC-relative transfer tables. A disagreement or a transfer outside a copied function's permitted domain is a hard failure. Permanent code may not branch into temporary delay-backed code. Absolute transfers use the project's existing guarded entry rules. Retain the separate release checks for memory ownership, ring contents and reserve.
2. Run with the valid controller, normal schedule, exact fixture and independent DMA witness. [run-sram-gated.sh](run-sram-gated.sh) refuses to start until preflight passes, saves hashes, and uses a scoped passive witness at the actual relocated address. It preserves all firmware memory guards and does not synthesize a controller or force a route.
3. [strict_sram_gate.py](strict_sram_gate.py) must confirm a single uninterrupted DMA arm, no retained fault, the expected controller RAM boundary, the nonzero exact SRAM alias and live instruction addresses in the relocated renderer. It fails with **not comparable to SRAM baseline** rather than reporting a number. Five synthetic tests and the real fallback rejection verified.
4. Only then score the unchanged **10.809 ms**, no guard/XRUN and independent zero-miss release gate. Compare against the same accepted work and report both the baseline and candidate. Separately labeled flash diagnostics are useful for development but never qualify, rebase or replace the SRAM result.

Example with a prepared test directory containing `flash.bin` and `run.fwsc`:

```sh
bash run-sram-gated.sh IMAGE.elf VENDOR_NM VENDOR_OBJDUMP INDEPENDENT_DECODER FM1_LIVE RUN_DIR SHOT_MS START_TICK STOP_TICK
```

Set the documented benchmark MIDI/control tape for the fixture before running. The numeric witness window must contain actual real-time rendering; a no-hit window will not pass. A successful `sram-admission.json` is permission to score a capture, not a playback pass.

[Flash-only minute control](control-657-900.json) · [Flash-only minute combined build](combined-657-900.json)
