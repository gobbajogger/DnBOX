# Reusing the existing oscillator gate on the #826/#419 heavy pair

The first opt-in pure-triangle shortcut reduced independent missed refills in both Bass orders, but the first full-load callback slowed in one. The matched passive trace reproduced the original audio and scheduling prefix. Both spans retained route 10. The #826 cold helper saved 503.011 modeled µs; unrelated #419 generic work added 41,498 instructions and 466.862 modeled µs, even though #419 did not enter that helper. The change followed the preset across cores. These counters explain the critical-path movement, not the cause of every instruction difference.

The [gate-only patch](k2-pure-triangle-gate.patch.txt) instead recognizes pure triangle in the existing band-limited shape gate and uses the preexisting plain path, without adding a check on plain oscillators. The host test reproduced the original cold-helper entry and passed 21 million bit-exact waveform and phase comparisons after the change. The 906-preset plus 13-edit render digest matches K2. Pro app is 550,360 B (208 B smaller than K2 alone and 464 B smaller than the first shortcut). Static SRAM is unchanged at 99,520 / 99,840 B; audio pool margin is 8,880 B.

## Pro: K2 only → gate-only candidate

| Bass A/B | First full-load callback | Peak | Independent missed refills | Firmware late |
|---|---:|---:|---:|---:|
| #826/#419 | 12.524 → 12.610 ms | 12.702 → 12.610 ms | 308 → 242 | 154 → 122 |
| #419/#826 | 13.516 → 13.117 ms | 13.516 → 13.117 ms | 309 → 298 | 155 → 149 |

All four are 8.5-second strict emulator replays on the same model-specific firmware lineage, stock controller, project and mirrored input tape. Both lanes show six distinct active roots and actual Delay and Room returns before guard on musical frame 185344. Both drum kits and BREAK are present. The first failed physical flip is e363 in every run. Forward recovers 67 and adds e603; reverse recovers 11 and adds none. PCM first differs **after** the first miss (halves 375 and 581). It still misses the 10.809 ms target, guard activates in both orders, and the first forward callback is 86 µs slower. No default, quality, latency, or hardware change. This comparison is not whole-bank coverage; unrelated presets and Elite are not validated for this candidate.

- [Exact A/B result](pair4-k2-triangle-gate-comparison.jsonl) SHA-256 `f92bc96f5abe22dbe3ac7d8fe9f89b80f2726b20b27f43499083a40ca6466c5a`.
- Candidate receipts: [#826/#419](proof-bank-k2-triangle-gate-pro-826-419.json) and [#419/#826](proof-bank-k2-triangle-gate-pro-419-826.json).
- Original shortcut traces: [opcode window](pair4-triangle-op-receipt.jsonl) and [stage window](pair4-triangle-stage-receipt.jsonl).
- Corrected strict runner SHA-256 `673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e`. Candidate app `e5628b47d8cd7d8d9b91e677fb9ca5c355479098e026709d80ce2303823bb02d`; ELF `3d4ce6d620c3df2e8b691f125e590d557a5c1f53762bd1da3cf3a68df5a329d6`; staged `ddc7cdeb9312f308310a2a18cd526615782fcd0da41f0ed90c59b854a384b45b`.
