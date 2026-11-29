# Direct Refill guard trace

This is a diagnostic; it never changes the release guard or its acceptance
criteria. Standard replay without the optional watch remains the release
gate. Results use the 24-second Pro live-ARP packet at phase zero, no software
queue, and the direct lane's size settings.

| Render configuration | Peak | Failed physical banks | Full 808 tails |
| --- | ---: | ---: | --- |
| Normal guard, passive watcher off | 12.409 ms | 93 / 1,994 | No |
| Normal guard, passive watcher on | 12.409 ms | 93 / 1,994 | No |
| Full-tail diagnostic, guard disabled at compile time | 12.668 ms | 178 / 1,994 | Yes |

All verified the arrangement, original project/control inputs, physical DMA
cadence, unchanged NOR, and zero skipped cycles. The first two used the same
firmware and produced byte-identical DMA JSONL and PCM. The first failed bank
in all three was edge 448 (about 6,031 ms). The third row also changes the
linked image; treat it as the full-tail workload cost on that build, not a
controlled estimate of taking away the guard on the same machine code.

On the normal image the lone guard activation is at 5,310.543 ms, following a
render of 11,010 µs (94%), with the smoothed average at 65.64%. The next render
applied the 808 tail reduction at 5,311.142 ms. It stayed on to the end of the
shot: about 18.689 seconds, and all 93 failed DMA deadlines occurred inside
that interval. Zero activations is still required in qualifying runs. In this
geometry the 92% limit is crossed at 10,797 µs, even before the 10,809 µs
engineering ceiling. Sustained load can also trigger the 85% average limit
without crossing that instantaneous trip point.

## Reproduce

Use the direct settings and restored witness source from the parent README.
Do not change the firmware to add timing logging:

```sh
python3 guard-watch.py map "$elf" 24000 > "$out/guard.map"
DNBOX_TIMING_MAP="$out/guard.map" python3 "$fixture/replay-live-arp.py" \
    "$source" "$FM1_LIVE" "$elf" "$stage" "$out/normal-observed" \
    --layout "$layout/target-layout.bin" --arp-layout "$layout/live-arp-layout.bin" \
    --duration-ms 24000 --offsets 0 --dma-witness
python3 guard-watch.py correlate "$elf" "$out/normal-observed/shift0" "$fixture"
python3 -m unittest test_guard_watch
```

Run the same replay without the map and compare both output hashes to detect
observer effects. At each guard write, `physical_next_edge` names the next DMA
deadline in the trace, not the callback's identity. Counts in shed intervals
classify banks by their physical deadline. Use the fixture's clock validator
as well. Normal-run trace SHA-256
`4fcd975c5316e126a116b09457a282b44dd82eb3e9bf9cfb623b38f00df66077`;
PCM SHA-256
`d3dc7230db6da1e7be9064dfeb56f1de2825c0759dada246137c01dc31930922`.

The separate full-tail diagnostic adds
`-DX0X_DIAG_DISABLE_LOAD_GUARD=1` to the direct flags and
`--diagnostic-full-tail` to the replay. The layout audit checked 7,046
relative transfers in that ELF with two decoders. The fixture will not
accept this diagnostic as a product pass.
