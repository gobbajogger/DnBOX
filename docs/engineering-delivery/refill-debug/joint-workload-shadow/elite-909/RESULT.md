# Narrow Elite 909 workload pilot

Exact current strict stock on/off emulator intervention, same firmware, input tape and physical audio clock. Factory seeds both regenerated and matched historical SHA-256. No 909 threshold was changed in the stock firmware.

- Elite #002/#900: one 909-only move 6→7 at frame 173312, same reported lane state both endpoints, initial full refill 12.076→11.473 ms, 10→0/496 independent failures, no added failed physical IDs. Guard eventually enters. PCM first differs after the first original incomplete refill.
- Elite #900/#002: earlier 909-only move 10→11 at frame 167936; target 10.255→9.912, peak 11.485→10.943 ms, 0→0/496, exact PCM.
- The separate flag-gated native pilot admits only two live S1 parts, exactly one active ARP with held notes, eligible 909/808 and 256-frame span before guard, and a 909-only legal switch. Host tests separately reject held, guarded, short, mixed or bass-moving situations. The pilot has an independently witnessed 6→7 dispatch on the native ELF at the same musical span. Provisional forward comparison between two linked images remains 10→0/496 and 12.076→11.447 ms. Actual 909 route witness matches unobserved trial PCM, DMA and RAM byte-for-byte; the old applied-guard observer offset is invalid on the native ELF, so not an applied-guard equivalence claim. Guard activated and the strict deadline still failed. No active joint DSP routing, release, or hardware claim.
- Directional K0 #303/#649 and mirror exact PCM and same 310 physical failed edges; first full 13.793→13.691 ms and 12.615→12.522 ms. Worth recording as timings, not dropout gains or native admission measurement.

The attached patch is opt-in diagnostics only; never use the emulator intervention with a different ELF. Independent native negative held comparison and full on-target deadlines remain open.
