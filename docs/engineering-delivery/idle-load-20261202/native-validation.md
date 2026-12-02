# Native component validation — 2026-12-02

Pinned parent `a75116c5f96cbd975feb18aff89a18f3b29e4041`, candidate production/test checkpoint `2c25e9c16819d199ad09e91b1d35d2662cf22274`. Exact parent DSP blobs: master `32c8dc92887f927d063bd1eff3add326632fe396`, FX `71bfb520d78bfd75abe378152a5b95925c4732bf`. Exact revised blobs: master `68ef48b26a5eae3ce8b764b9a75fb633990ad19b`, FX `4d2965e5c8894d510425b186cba744cd6aa8c984`.

## Recovery and verification

- Owner-uploaded AC79 SDK and JieLi compiler passed the pinned checks reported in the PR's previous comment. All three required SDK payloads are present.
- The connected GitHub API supplied the pinned offline 909 encoder (blob `e2217557fc51d205f312fd6b5354dad72827ff30`), its Python wrapper (`2ca224f620d32cc69f29a9dd3613e186a3f4972f`) and encoded asset manifest (`8e3917e13daf9bd362217ebd15a14edc04a66200`). The three original WAV SHA-256 values match the manifest. Locally regenerating the encoded assets reproduces GitHub's exact four blob IDs: crash `8dbd53dfe26feb3ddffa765cf07d555a01a194ca`, hh `caeb22ff2f45f0fc800750acfd7c324023a39757`, ride `2b1d4c1cd9d82675ac472bafa628109933995d1b` and manifest above. Exact pinned drum generator then succeeds.
- Recovered a runnable x86_64 Linux emulator from the archived November 29 composed-INLINE fit checkpoint. Version: fm1-live 0.4.0 (6b60618c8-dirty); executable SHA-256 `04c795b1961298cbd10d4bd9881ab97fde5eef7ff179f49a6b953dab78d43dc8`. This is not the newer December 1 pinned emulator (different checksum). Do not combine their timing receipts as though they are one runner.
- Recovered a newer November 29 diagnostic source checkpoint. Neither it nor the November 16 backup is the exact current checkout. An older mixed-source app build advances past asset generation but fails to resolve `_delay_ring_start`, `fm1_delay_code_delta`, and `s1_hot_delta`. Do not add dummy symbols to production to force a link. Direct GitHub DNS and the connector's source archive endpoints remain unavailable; individual GitHub source reads work.

## Native target-code benchmark

[native_idle_bench.c](native_idle_bench.c) and [native-timing.csv](native-timing.csv) preserve the harness and all 56 rows (14 cases per variant per model). Both variants use the exact production master/FX code and the recorded model-specific nightly-direct flags, the exact generated drum tables, the common backup libc helper, separate non-relocated standalone link layout, and a 4096-sample delay. These are isolated target components, not installable firmware or actual dual-core callback timing.

Compile the benchmark and each DSP translation unit with the recorded native flags, link them with the same startup/standalone linker, extract .text, pad the flash image with 0x120 bytes so entry is 0x02000120, and run:
`FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DUMPRAM=ram.bin fm1-live --bin guest.padded.bin --entry 0x02000120 --mhz 360 --shot 2000 --midi none`.
Use the ELF symbols to extract bench_magic (0x49444c45) and bench_result from the RAM dump (base 0x01c00000). TIMER4 is the production 24 MHz free-running clock. Each case takes one initial uncounted sample and 128 measured calls; sum_ticks/count/24 gives mean microseconds. State digest covers the complete master object and normalized FX object plus delay ring. PCM digest covers both output buffers across all 129 calls. All digest fields matched parent/revised for all 28 model/case comparisons. These are 32-bit FNV-1a digest comparisons, not exhaustive byte-by-byte native proof. Earlier host tests compare full raw PCM/state. Both target configurations returned the completion marker, with no interrupts/skipped cycles. The emulator reports 5760 MHz internal ticks at configured 360 MHz.

| Case | Frames | Parent mean µs | Revised mean µs | Reduction |
|---|---:|---:|---:|---:|
| Master cold | 24 | 12.3307 | 6.0990 | 50.54% |
| Master cold | 256 | 80.6781 | 20.5990 | 74.47% |
| Master release ~2s | 24 | 11.8190 | 9.4456 | 20.08% |
| Master release ~2s | 256 | 120.4010 | 56.6908 | 52.92% |
| Master release ~30s | 24 | 11.8180 | 6.1699 | 47.79% |
| Master release ~30s | 256 | 120.3984 | 20.6699 | 82.83% |
| Glue enabled cold | 24 | 17.5120 | 7.1387 | 59.24% |
| Glue enabled cold | 256 | 106.7783 | 58.5361 | 45.18% |
| Glue active | 24 | 22.6943 | 22.6888 | 0.02% |
| Glue active | 256 | 219.8822 | 219.8564 | 0.01% |
| Combined cold | 24 | 29.6615 | 13.0570 | 55.98% |
| Combined cold | 256 | 187.2757 | 78.9551 | 57.84% |
| Combined active | 24 | 34.4837 | 34.7786 | -0.86% |
| Combined active | 256 | 338.8685 | 341.5924 | -0.80% |

Elite and Pro rows are identical for this isolated workload. Test guest linked .text 11,400 → 11,360 bytes on both configurations (-40 B). Active combined timing incurs a small measured regression (~0.3 µs per 24-frame span; 2.72 µs per 256). Keep the heavy-arrangement guard; no full linked XIP, stack, dual-core, DMA, actual UI load, or dropout claim. The combined cold saving is 16.60 µs per isolated 24-frame span, not a 56% reduction of the entire firmware's reported 27% load. No hardware writes or release. 
