# Native Synth One renderer code generation and SRAM closure

This is an experimental full-pattern Pro screen, not real-time qualification. Test the stock c3f6a389 original-delay five-peer composition: start at 1c6f0ed9, apply stock-delay-five.patch and continuation/five-live-admission.patch. Build with base-flags.txt and archived settings.json, then change only the s1c compiler settings indicated by each alternative. Use fdd1504d strict old emulator, 360 MHz, 8 seconds, shift 0, diagnostic full tails. The matching fixture pins both kits, the six-note live arp, Chicago, BREAK and wet Synth One program 518. No independent DMA witness. Input and PCM hashes in replays.json.

| Pro | Peak | Firmware XRUN | Free application flash |
|---|---:|---:|---:|
| Archived O2 | 14,984 µs | 116 | 2,432 B |
| Native instruction scheduler type 3 | 14,984 µs | 116 | 2,432 B |
| Disable unrolling for S1 compilation unit | 15,001 µs | 116 | 3,168 B |
| Os without unrolling | 15,091 µs | 116 | 3,772 B |
| Oz with audited copied-code closure | 16,151 µs | 120 | 4,764 B |

The raw Oz image returned a false 0-underrun count: the scene stopped advancing, after only 351 DAC halves and without the injected held chord. Its protected copied code called five unrelocated helper symbols. Reject that build outright; see c3-s1-smallest-closure.json. Simply pulling all five symbols in failed the existing RAMHOT bound, even with an experimental smaller 909 emit function. oz-fixed.patch keeps the bound unchanged, keeps the protected stereo compressor, and moves only the single-channel S1 compressor to its direct XIP entry, making room for all five contiguous translated dependencies. The vendor decoder found 527 inside transfers and no external transfers in the 20,204 B copy (20,352 B reserved). This is one decoder's static audit, not the stronger independent multi-decoder proof. The corrected native workload ran but became slower. Its different terminal root set and PCM hash are not evidence of same-callback DSP state, and it is not suitable for release. Pool margin stayed 584 B.

The no-unroll change offers 736 B of app flash potential at a 17 µs observed peak cost and unchanged underruns. Treat it as an option to pay for a larger change, not a win or an acoustically qualified variant. Check with an aligned pre-DMA comparison before any use.

The separate relocation-safe 909 snare noise-prefix rewrite matched the full host state and four output buses but slowed the native heavy replay to 15,199 µs with the same 116 firmware underruns. Its copied-code helper must use the absolute dispatch test, not the initial unsafe direct relative call. See 909-snare/README.md. Do not promote either candidate; budget reduction remains open.
