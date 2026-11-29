# Native realtime continuation: C7

This is an unfinished, reproducible diagnostic source checkpoint from the user's c3f6a389 continuation. The complete patch applies to e2baf84eb5eb51bf4f800fad38974c2785aa16e4. Real-time playback and installation qualification remain pending.

## Saved implementation

The candidate compresses the UI canvas into a replayable command buffer, including the SMC raster fallback correction. Its 8,192-byte command capacity has a conservative 7,600-byte bound; the complete canvas allocation is 15,872 bytes. Recovered SRAM holds closed native 808 and Chicago renderers, Synth One setup and utility leaves, and exact sine and tanh tables expanded at initialization.

Separate private passes reduce register pressure in the 808 hats and 909 toms. The sampler retains its ordered cursor publication; stereo compressor and master paths share identical calculations; compiler barriers shorten Synth One register lifetimes. Prepared-block rendering, Room committed-read and early-dry scheduling experiments are disabled in this checkpoint. Global delay storage and authored drum tails remain intact.

## Measured limits

| Resource | C7 Elite usage | Capacity |
| --- | ---: | ---: |
| Application flash | 549,576 B | 552,672 B |
| Ordinary RAM | 101,776 B | 102,656 B |
| Protected DSP code | 37,912 B | 39,424 B |
| Pool | 291,384 B | 300,224 B |

The pool retains its 8,192-byte reserve plus 648 bytes. Stack boundaries are unchanged; the completed replay left 1,872 of the second core's 4,352 user-stack bytes untouched. Both instruction decoders agreed on 1,172 protected control transfers. All four relative 808 dispatch tables were bounded and internal. The 808 hat and 909 tom paths retained their original 23 and 19 ordered owner stores. All 1,026 tanh entries matched the original binary32 table in the linked image and completed replay RAM.

The complete eight-second strict 360 MHz phase-zero live shot still **fails**: the firmware peak was 14,051 microseconds, and 205 of 612 scored physical refill edges failed. The independent period is 66,846,720 emulator ticks, or 11.605333 ms. The engineering target remains at most 10,809 microseconds and zero failed refills. Six live held arp notes, wet Delay and Room, all eleven triggered rows of each kit, Chicago, BREAK and complete drum tails were observed.

Passive replays reproduced unobserved PCM, DMA, complete RAM and NOR byte for byte. The worst traced IRQ began at 7,900.426958 ms and lasted 14.055223 ms including entry and return. Classified non-wait work totaled 25.200 core-ms, above the two cores' 23.210667 core-ms physical budget. Synth One voices and inserts led main-core work; the peer spent 2.541 ms in Chicago. These are measurements of one difficult callback, not longer-playback qualification.

Earlier B3 reached 13,954 microseconds with 220 failed edges but predates the UI fallback correction. Corrected C6b reached 13,956 microseconds with 220 failures. C7 reduces failures while its maximum remains higher. Prepared-block C6 reached 14,801 microseconds with 210 failures. Moving the whole Synth One dry renderer early to the peer regressed to 18,653 microseconds and is not enabled.

Pro, longer playback, other phases and roles, normal load guard and physical playback remain pending. The first C7 replay was killed before capture and provides no timing evidence; the results above are from completed reruns. No device writes were performed.

## Reproduce

Use the toolchain, SDK, controller templates and fixture setup in the parent handoff. Create a clean worktree at e2baf84 and apply `candidate.patch`; do not layer this complete delta over an older diagnostic patch. Run `build-diagnostic.py` from that worktree with model `elite` or `pro`, `continuation/five-settings.json`, and this directory's `flags.txt`. The settings retain the pinned 0.0.0 diagnostic identity and native profile name.

After linking, run `audit-prepared.py ELF`, `audit-808-tables.py ELF OBJDUMP`, and `audit-drum-publication.py ELF OBJDUMP`. The latter checks copied drum helper targets and owner-store widths and order. Stage with `fixture/stage.py`, then run `fixture/replay-live-arp.py --offsets 0 --dma-witness --diagnostic-full-tail` using the matching target layout. A timing failure exits 1. Run `fixture/replay_clock.py` to verify complete physical cadence and shot coverage. The saved Elite ELF SHA-256 is `e5731cd0a23b51f5537e4c5bb773a3d605c6b24d79e2e231543b3ab6c49e33ce`.

## Remaining work

Reduce measured DSP work before treating scheduling as the remaining issue. Separate exact candidates target the 808 clap and cymbal, 909 snare, native exponent and phase reduction, fixed wet coefficients, Chicago output and master stage register pressure. Each needs its linked-code audit and full workload timing before inclusion in a qualifying build. Retain the sound, memory, DMA and recovery checks throughout.
