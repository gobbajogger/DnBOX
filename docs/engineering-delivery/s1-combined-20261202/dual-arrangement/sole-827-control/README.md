# Single #827 + Chicago clean control; compare kit routing

Re-use the same grouped engine binaries and original virtual NOR
recipe, all 11 rows of each kit, all five BREAK loops, and the original
global mixer send. Set A to Synth One preset 827, B to Chicago. There
are six held Synth One notes (48, 52, 55, 59, 62, 65); Room and Delay
are on and ARP is off. Verify actual runtime RAM and strict shadow
DMA. An uninstrumented repeat for each model matched the instrumented
PCM, independent DMA logs, final RAM and virtual NOR byte for byte.

| Model | Phase-0 8.5-second peak | Firmware XRUNs | Independent failed DMA refills | Guard |
| --- | ---: | ---: | ---: | ---: |
| Elite | 10.660 ms | 0 | 0/671 | 0 |
| Pro | 10.650 ms | 0 | 0/671 | 0 |

Both models produce the same DAC bytes in this control. This is an
additional clean row, not the twelve-voice gate. The duplicate #827 row
remains 13.487/13.510 ms, 175 XRUNs and one guard each. The unchanged
10.809 ms bound leaves 149/159 microseconds of margin in this control.

The sole-workload trace stays at mask 3 after the note load, while
peak twin e378 uses mask 10. There is one 184/72/256 frame geometry in
the sole trace (e352) on each model; its times are 10.542/10.525 ms.
Same-geometry A readiness totals (from each span start) improve from
10.772/10.773 ms in twin e378 to 8.287/8.277 ms in sole e352. The two
kit deliveries complete *later*, not earlier, on the sole trace.
These are different edges, timing and synthesis histories, with a real
Chicago B instead of a second Synth One. The data does not isolate
overlap from worker split or early-Chicago behavior and does not
establish that a route-only change achieves that timing for twins.

Next isolate A's early render and worker availability with original
drum/BREAK mixing and independent owner state. Any twin diagnostic
must carry a real equality admission and preserve the normal parallel
route on refusal; never serialize both synths on a speculative failure.
A proposed copy/admission budget must fit the control's slowest case,
not just its same-geometry example. No shipping change or release.
