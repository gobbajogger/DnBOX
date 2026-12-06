# What the heavy #863/#637 callback spends time on

Both preset orders hit the same musical frame 184320→184832 with six sounding voices per lane, nonzero Delay and Room returns, and guard not yet applied. Stock Pro's first full refill takes 13.029 ms in #863/#637 and 12.503 ms in reverse. Both switch to the same mask (10) for both 256-frame spans; the placement of the heavier preset therefore matters.

| Modeled cost within the scoped callback | #863 | #637 |
|---|---:|---:|
| Generic voice body | 3.6085 ms | 3.8372 ms |
| Cold waveform helper | 0.1069 ms | 0.1302 ms |
| Room finishing | 0.6883 ms | 0.6522 ms |
| Phaser channel body | 0.5660 ms | 0.5660 ms |

The same instruction counts and modeled costs for these rows follow the preset exactly across cores. MODELED core work is not additive elapsed time. The gap between scheduler stages 3 and 4 is 0.975/0.821 ms in the forward case and 0.306/0.413 ms in reverse; that is dependency-wait exposure, not spare capacity or the gain from changing a route.

The factory bank stores a zero in the filter-mix slot, but the actual loaded renderer's targets are 1 and both smoothed mixes are near 1 in the terminal capture. Both live FM gains are nonzero. Do not remove filter or FM work based only on the factory values or assume any terminal snapshot proves the first-buffer state. The largest repeatable work target in this pair is still the generic voice body, not the cold triangle helper or a route override. Compare the isolated analytical oscillator nearest-edge change separately from the rejected triangle shortcut.

The passive observation matches each uninstrumented run through all 412 sampled PCM halves, 410 DMA flips, and at least 771 callback rows, covering the entire scoped buffer. It only profiles the strict emulator, not hardware timing.

[Opcode attribution](pair2-op.jsonl) · [Stage timings](pair2-stage.jsonl)
