# S1 pure-triangle shortcut on the verified #826/#419 heavy pair

Both Bass positions perform exactly 3,072 kind-zero helper branch entries on #826 in the stock replay's first full-wet musical buffer; its kind-zero oscillator has fraction 0 in the production bank. The [isolated opt-in patch](k2-pure-triangle-inline.patch.txt) bypasses the cold helper for a band-limited pure triangle, runs the original triangle expression, and advances phase once. It does not edit the loader, routing, note placement, voice count, clock, or effects. The host test first failed for entry into the cold helper, then passed 21 million bit-exact waveform/phase comparisons. Both digest modes matched across 906 factory presets and 13 directed live edits. Pro links with 550,824 app bytes (+256 vs K2 alone), static SRAM 99,520/99,840 B, and pool margin 8,880 B.

## Pro: K2 alone → K2 plus pure triangle

| Bass A/B | First matching full-wet callback | Peak | Independent missed refills | Firmware late |
|---|---:|---:|---:|---:|
| #826/#419 | 12.524 → 13.042 ms | 12.702 → 13.042 ms | 308 → 276 | 154 → 138 |
| #419/#826 | 13.516 → 13.047 ms | 13.516 → 13.047 ms | 309 → 296 | 155 → 148 |

All four verified the same full-wet musical frame 185344 with six voices on each lane before guard. The first failed physical edge remained 363 and guard later ran in all four. Forward recovered 33 refills and added e603; reverse recovered 13 with none added. The first captured PCM difference in each order is after the first miss (halves 399 and 581); host equivalence does not imply that playback with changed missed-refill timing is PCM-identical. This is a mixed result: fewer misses in both orders, but the forward first callback is 518 µs slower. Keep the candidate opt-in. It is not safe to claim an every-order win or a release pass. The next passive comparison targets that same musical frame in both builds and orders.

- [Matched triangle result](pair4-k2-triangle-comparison.jsonl): SHA-256 `39336a06970dcbb43fb614544828e246a1e6a9d72db6643a697e8f11fe5bbd85`.
- [Host differential](verify-triangle-leaf.py); takes K2-only and K2-plus-triangle S1 source paths.
- Stock pair4 scope: [opcode](pair4-op-receipt.jsonl), [mailboxes](pair4-stage-receipt.jsonl), [scheduler readback](pair4-plan-receipt.jsonl). #826's higher voice workload follows the preset across cores. In the reverse second span, the cost model prefers route 6 by 2.79% on measured costs, below the 6.25% switch margin, so route 10 remains selected. This is a cost-model prediction, not a measured alternative-route result. No scheduler policy changed.
