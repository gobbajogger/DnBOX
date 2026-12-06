# Pro #35/#38 authored ARP: one-minute baseline

Pinned tag33 Pro, #35 A/#38 B with both authored arpeggiators enabled and fired, six held inputs for each; this does **not** mean both render six concurrent voices. Terminal RAM reads six sounding roots on A and one on B. Both effects enabled per lane, both 11-row kits active, five BREAK loops, 256 dispatched MIDI events. No virtual NOR writes; independent DMA and RAM digest recounts match.

| Metric | Baseline |
|---|---:|
| Peak | 12.525 ms |
| Active missed refills | 1040 / 5170 |
| Firmware XRUNs | 523 |
| Guard events | 1 |
| Active misses per 15-second window | 272 / 276 / 256 / 236 |

1.716 ms above 10.809 ms; no release pass. Different fixture from held #867/#900 or Elite #827/#627, not a Before/After comparison. Early edge 534 (6.910 s) is an exact half miss after two full refills and 730 ms from injected MIDI. This may still include internal ARP/pattern onsets. Late edge 4850 (56.999 s) is the same shape after two full refills, with a B Note-On dispatched at 56.980 s; actual ARP fire, voice allocation, and worker timing need to be recorded to attribute it.

ELF `2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482`; project `81cd17148bce3eca69454edd2dedbc744f990169142a3efb7936f32f8d103cc4`; NOR `ead9583e16e859811205a3eea878eb7dfa4133cb17067ac9e974fa267d27e4cc`; DMA `218159005ad57e851708491eb2766d3777541d0b38cf7ab2ee980cf06ea437af`; report `3fe2f0bdc6c79dc8a2386d5430744006e6f18c8bef242f4fb7a142c4ccbcf94e`.

Next separate diagnostic: four full-chord release/retrigger clusters, alternately 40 and 2500 ms apart, damper lifted; 12 requested notes per cluster dispatched over 5 ms, one-minute timeline otherwise uses the original controls tape. Plan SHA-256 `224eefb3223ca7698245732f4b5a6f015c7343b5de452851ec0540bc05893c2f`. This is not a guarantee of cold voices or worst-case recurrence; verify actual backend firing and audio timing. No firmware changes in this checkpoint.
