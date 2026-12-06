# Native two-lane heavy tests

Exact onsetsplit firmware; 8.5 s, note-on phase offset 0. All cases are
full-arrangement on both boards: both kits, BREAK and five installed
loops, stored native Delay/Room, with 909 global delay send 85.
Emulator only, no physical writes.

| Load | Elite peak | Pro peak | Elite / Pro firmware XRUNs | Elite / Pro failed DMA edges |
| --- | ---: | ---: | ---: | ---: |
| 867 + 657, six held per lane | 14.221 ms | 14.213 ms | 176 / 176 | 351/669 / 351/669 |
| 867 + 827, six held per lane | 13.964 ms | 13.971 ms | 176 / 176 | 351/669 / 351/669 |
| 35 + 38, authored ARP | 12.041 ms | 12.044 ms | 9 / 10 | 18/669 / 20/669 |
| 900 + 900, authored ARP | 14.311 ms | 14.329 ms | 166 / 166 | 332/668 / 332/668 |

All eight activated the guard. For the authored cases, six incoming
notes were held as ARP input per lane and both authored patterns fired.
This is not a claim of twelve continuously sounding voices in the
authored 35 + 38 case. In the direct cases, the proof verifies six
actual active sounding roots per lane, not just six MIDI inputs.

For comparison, the prior coverage reference for direct 867 + 657 was
15.683 / 15.685 ms (Elite / Pro); 867 + 827 was 15.949 / 15.937 ms.
The new peaks are lower by 1.46–1.99 ms but still miss the deadline and
are not release candidates. Do not compare a single #900 mixed pass
with a two-Synth-One authored ARP run as if they were the same load.
