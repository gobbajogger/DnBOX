# Broaden outlined linear global reverb across real wet workload

Independent Pro strict 8.5 s at 360 MHz. Both unlike lane orders are deliberate wet #627 (Delay 0.755, Room 0.775) and factory wet #827 (Delay 0.0551, Room 0.1311). Loaded wet controls and roots are read back from actual native RAM. All four unlike images retained six held voices per lane, 11/11 hits in each kit and five BREAK loops. Same MIDI tape/project regions/relative DMA per A/B; copied virtual NOR unchanged. Reports bind each exact ELF, package and trace.

| Scene | Peak baseline → linear | Firmware XRUNs | Independent failed edges | New / recovered physical IDs |
| --- | ---: | ---: | ---: | ---: |
| #627wet / #827 | 12.830 → 12.711 ms | 145 → 117 | 288 → 233 | 41 / 96 |
| #827 / #627wet | 12.275 → 12.274 ms | 97 → 76 | 192 → 150 | 52 / 94 |
| Dense #656/#627 | 14.073 → 14.126 ms | 171 → 164 | 340 → 326 | 9 / 23 |
| Active light #867/#900 | 9.996 → 9.906 ms | 0 → 0 | 0 → 0 / 669 | 0 / 0 |

Heavy guard still activates once; the dense peak worsens by 53 µs. Light raw PCM matches bit for bit and zero guard. With strictly verified pointer semantics, five of seven selected terminal light state regions and the full 158,400-byte delay ring match; real 909/808 terminal state differences are retained rather than hidden. The canonical normalizer supports exactly three verified source ELFs (tag33, dry-copy, outlined linear) and verifies target symbol contents before normalizing. A physical-edge shift is not proof of a new logical stall. Conversely reducing the total count alone is not a release pass.

The variant remains experimental, not a default, installer, or Nightly publication. The dual #900 authored ARP comparison and Elite/long tests are separate. Avoid reapplying the historical exact two-stage cymbal HP1 experiment: it is already in the source used here; isolate it by reverting just those stages if measuring it now.
