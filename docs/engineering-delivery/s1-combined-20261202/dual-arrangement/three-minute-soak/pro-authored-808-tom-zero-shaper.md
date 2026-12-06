# Authored #35/#38 cross-check: mixed results from fused 808 tom loop

Same native tom-only change as held #867/#900, using the existing authored wet one-minute Pro tape, both ARPs fired, five BREAK loops and both kits present, 256 dispatched MIDI events. Byte-identical input tape; verified RAM/DMA hashes and independently rescored exact witnesses; no emulator NOR writes.

| Measure | Authored baseline | Fused tom loop |
|---|---:|---:|
| Peak render | 12.525 ms | 12.700 ms |
| Active independent missed refills | 1,040 / 5,170 | 957 / 5,170 |
| XRUN | 523 | 487 |
| Guard events | 1 | 1 |
| Four 15 s windows | 272, 276, 256, 236 | 206, 281, 225, 245 |

There are 83 fewer total active misses but +175 µs peak and two worse windows. The terminal A root notes differ; this is not audio-state equivalence. Do not combine with the scheduling prototype or adopt as production. The held test's improvement remains valid for that fixed case.

Follow-up exact observers around edge 470 (new partial) and 462 (recovered on the test timeline) are running. Match actual rendering callback and subspan before counting these as changed failures. Keeping the patch and investigating these cases is more useful than judging by either one favorable workload or a raw DMA index.

Baseline report SHA `3fe2f0bdc6c79dc8a2386d5430744006e6f18c8bef242f4fb7a142c4ccbcf94e`; candidate `6552863394a0221432b3ad16381e02cde0e9e238064a35d6511f8b9b2d72459d`. Candidate DMA `22e260071859165d70c4602c7725739a18844ea9394f02104451dce24027d0c0`; RAM `f9878646dfa48bba4b31dc197f42f982eb6690a6b0e7bca6df0bcc7325ca7446`; NOR `6c371891377f78de4a9c3f0986654dff99e94674b2a16f07e9d3db4c130812a9`. Same ELF and package pins as the held diagnostic; only guest project sector 0x9f000 differs.
