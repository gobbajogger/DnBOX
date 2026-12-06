# Natural Pro minutes after grouping, both preset placements

Stock-Bluetooth image, radio-inactive XIP-fallback emulator scope. Grouping and Room are present in the candidate; the two later scheduler diagnostics are not, so do not ascribe these data to either. Same minute choreography per preset, exact 256 emitted MIDI bytes mirrored by channel, expected terminal performance and named preset values. Physical DMA arm shift between control/candidate is 81,007/66,607 model ticks, respectively. Raw dispatch timestamps can differ; this is not sample-addressed application proof.

| Presets A/B | Peak before → after | Independent active misses of 5,170 | XRUNs before → after |
| --- | ---: | ---: | ---: |
| #867/#900 | 13.847 → 13.622 ms | 5,169 → 5,130 | 2,588 → 2,573 |
| #900/#867 | 13.714 → 13.430 ms | 5,170 → 5,170 | 2,588 → 2,588 |

Grouped is faster in both; forward also recovers 39 misses, reverse is flat on already saturated missed refills. Guard 1 remains. Keep the grouping win, don't call the reverse count flatness a regression, and do not claim independent missed-edge causality under the arm shifts. There is no current release pass and no default/hardware change. General natural-route placement effects remain distinct from the 7 µs fixed-image diagnostic in the lane-order folder.

Named preset fields were directly read as 867/900 and 900/867 in the corresponding terminal RAM. The broader mirror checker’s stock-specific package reconstruction succeeds; it then fails closed on unrecognized vendor PI32v2 ARP accessor disassembly (LLVM-specific field inference), so it does not certify the full stock ARP terminal state. The staged projects are byte-identical except documented preset-swapped blocks/names and disabled stored ARP blobs. Outputs are diagnostic; no completed full audio equivalence claim.
