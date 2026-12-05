# Same-firmware route counterfactual: Pro #419/#826

The scoped cost model previously preferred the alternate route by only 2.79%, below the current switch margin. To find out what it actually does, compare the same stock Pro image, project, input tape and rebuilt strict emulator. The emulator diagnostic changes the planner's returned mask from 10 to 6 **once**, on the second 256-frame span of the first verified unguarded heavy buffer (span 185088, callback frame 184832→185344). The first span is unchanged. Only the two S1 lanes exchange cores; 808 remains on core 1. No firmware, project, quality, latency or default policy changes.

| Observed | Natural | One alternate span |
|---|---:|---:|
| First full wet callback | 13.743 ms | 13.282 ms |
| Callback completion after hardware flip 363 | 2.139 ms | 1.678 ms |
| Bytes ready at flip 363 | 2,048 / 4,096 | 2,048 / 4,096 |
| Independent missed refills, 5.5 s shot | 51 / 411 | 51 / 411 |

The fully wet six-voice-per-lane signatures agree; all captured PCM and all failed DMA IDs agree. The diagnostic-off replay matches the earlier reference for 771 callback lines, all 413 captured PCM halves, and the first 410 DMA edges, including the entire test window. Strict completed traces, independent refill scorer, and flash digest verification all hold. The route meaningfully affects this peak (461 µs), but **does not recover a refill in this comparison**, still exceeds 10.809 ms, and is not a policy recommendation. A useful follow-up must predict when moving that work also recovers a refill in both Bass placements, without changing signal semantics or timing policy by default.

[Receipt](pair4-route-counterfactual.json) · [Diagnostic patch](pair4-single-span-route.patch.txt) · [Strict scoring](score-pair4-route-counterfactual.py)
