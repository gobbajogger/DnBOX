# Extend the grouped replay to the live-ARP stress fixture

Direct audio, no extra sample delay, no guard or threshold changes. Same strict Pro replay and frozen arrangement: both #900 lanes with authored FX and active ARP, both drum kits and BREAK. Verified terminal six held and six arp-active inputs per lane, both arps had fired, all 11 rows per kit and repeated BREAK output. Terminal state does not establish that every note was active for the entire replay.

The grouped renderer advances the same live-ARP benchmark from **14.035 to 13.743 ms** at phase 0, 8.5 s. Firmware XRUNs 166→165; independently failed edges 332→329 of 668; one guard on both. This is still 2.934 ms above the 10.809 ms target. The prior Pro #867 + #900 line remains 12.726 ms with 153 XRUNs. These exact inputs should stay separate in the release manifest. No physical device used.

Two additional isolated frame-load reductions verify exact 906-bank and 13 live-edit host PCM plus normalized state, RNG and LFO digests. Both regress native timing on the distinct Pro #867 + #900 load:

| Variant | App XIP free | Permanent code | Peak | XRUN | Independent bad |
|---|---:|---:|---:|---:|---:|
| Grouped reference | 148 B | 51,200 B | 12.726 ms | 153 | 305 |
| Delay-independent frame noise control | 532 B | 50,824 B | 12.875 ms | 155 | 309 |
| Expanded immutable oscillator/filter frame view | 196 B | 51,156 B | 12.926 ms | 160 | 315 |

Preserved 688 B beyond pool reserve, original per-voice RNG order and numerical operation order. First variant recovers 384 B app XIP and 376 B permanent code room, but is a capacity experiment, not an accepted performance improvement. Do not promote either. Use the paired patches and their flags in order, keeping exact fixture and known group base. Proceed with scoped attribution of the genuinely harder ARP callback; don't blind-fit controls or conflate digest parity with deadline qualification. No change to defaults, release or devices.
