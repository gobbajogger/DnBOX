# New wet unlike #627(A) + #827(B), both boards

Exact 8.5 s phase-zero native images under strict emulator. Existing explicitly wet #627 patch reconstructed verbatim against previous #627+Chicago source; applied edits to correct #627 lane and separately generated swapped object (not yet in this receipt). #827 retains factory wet Delay/Room. Fixture objects SHA-256 `15b1253b769d0e8822015e3e5ee4959b7560cd113adb359e6a171f92d13dd0a3` (swapped `9b41ba1950efe936813cb8a87b100faa8699d0d2ac64262a8cb90be2cba2e6f6`). Native active-readback shows six real held roots per lane, both wet FX and backing allocations, 11/11 triggered 808 and 909 rows, five BREAK loops and all nonzero lane/kit/BREAK peaks.

| Model | Peak | XRUN | Failed independent DMA / scored | Guard |
| --- | ---: | ---: | ---: | ---: |
| Pro | 12.668 ms | 174 | 348/669 | 1 |
| Elite | 12.702 ms | 174 | 348/669 | 1 |

Both recorded same full DAC SHA `7d63389e06ff4fcf56941fa97ed5a3a27e68a961de0f8ee2f4aa550b4ba3ff8e`; independent DMA hashes Pro `b0b1c25f810cef4fd9aa1043cd2e1b4bd00b8d92dcbb9673271953723f89c838`, Elite `b8375d6bcd4b06a7046c8e08158d48e856386dc348e8ef4ccb18e7cd10a0233a`. First failed edge 321, full witnessed cadence 671 halves and no NOR writes. This stress case is not qualified and yields more bad edges than #867+#900, though lower peak. Do not use its dropout-bearing DAC as independent clean sound oracle; verify alternate lane ordering and add the paired rows when evidence is complete.
