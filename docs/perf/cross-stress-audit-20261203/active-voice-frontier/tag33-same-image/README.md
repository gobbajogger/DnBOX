# Same-image Pro oscillator A/B (diagnostic only)

Run the identical tag33 Pro ELF and package in both modes. First, observe-only reproduced each preexisting strict replay's full raw PCM, RAM, DMA trace, and checked score byte-for-byte. Each emulator flashed from its own exact retained seed in a writable copy; both modes left that copy byte-identical to its seed. No device was connected or written.

The alternative mode takes only two existing decoded branches to the unchanged general oscillator fallback when they would have naturally fallen through into the quiet shortcut, before its phase writes. It preserves normal branch cost accounting, code placement, seed, relative input tape, and the initial DMA epoch/absolute schedule. It changes no guest image or buffer. The source patch and fail-closed replay wrapper are included. The ROM words and observed copied branch PCs are validated. Log counters are lower bounds sampled every 1,024 hits, not exact totals; both sites fired on dense, only the first fired on hard, neither fired in the clean control.

| Pro phase 0, 8.5 seconds | Peak ordinary fallback → shortcut | Firmware XRUN | Failed DMA edges | New / recovered | Guard |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dense #656/#627 | 15.239 → 14.073 ms | 176 → 171 | 352 → 340 / 669 | 0 / 12 | 1 → 1 |
| Hard #867/#900 | 12.898 → 12.367 ms | 154 → 83 | 309 → 167 / 669 | 20 / 162 | 1 → 1 |
| Clean #827 + Chicago | 10.234 → 10.234 ms | 0 → 0 | 0 → 0 / 671 | 0 / 0 | 0 → 0 |

The comparison attributes a meaningful timing change to the runnable shortcut rather than moving it elsewhere in flash. It does not isolate arithmetic versus consequent cache/worker interactions. In #867/#900 the first newly failing edge is sequence 410 (5.471 s): fallback covers 4,096 bytes, shortcut covers 2,048; the following edge fails in both modes and the shortcut recovers one edge earlier. The comparison retains the complete edge sets, aligned scheduling hashes and exact raw receipt digests. Different timelines already contain misses before this incident; this is not a claim that the same musical span has the same state at edge 410.

Clean PCM is identical, but no shortcut branch was exercised in that scene. Heavy PCM differs only after a failed refill, so heavy sound equivalence is not established by those files. The earlier 906+14 host proof remains separate. Neither heavy case meets the 10.809 ms gate, and the shortcut remains excluded from defaults and Nightly. Next obtain an eligible zero-XRUN native control and a direct span witness around edges 409–412; consider span-specialization only after measuring a new avoidable cost on real mixed inputs.

Raw score objects and local-differential analysis are in `native-same-image.json`. Run the comparator with the named mode directories alongside it (or set its input root in the script).
