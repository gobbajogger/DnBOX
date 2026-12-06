# Exact callback-local XIP miss audit: Pro authored dual #900

Observer-only same-image test on Room+grouped-noise Pro ELF a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a. 8.5 s original authored dual #900. Count actual misses in worst observed callback (seq 460, 13.639 ms) over eighth-cycle ticks 17,406,892,595–17,445,936,426, not the altered single-step profiler. PCM, DMA, RAM and emulated NOR matched the unobserved run byte-for-byte.

| Core | Misses | Distinct lines | All charged time at 300 modeled cycles/miss, 360 MHz |
| --- | ---: | ---: | ---: |
| 0 | 595 | 405 | 0.496 ms |
| 1 | 333 | 197 | 0.278 ms |

No line missed more than five times. Largest unambiguously assigned functions: core 0 run_job 40 misses (~33 µs); core 1 bank_block 31 (~26 µs). The per-core total eliminates even unrelated or unavoidable misses and is not recoverable wall time; do not add C0 and C1 or infer relocation gain. No evidence here for a half-millisecond single hot-code move. Reject as primary optimization for this workload. Other exact workloads are separate.
