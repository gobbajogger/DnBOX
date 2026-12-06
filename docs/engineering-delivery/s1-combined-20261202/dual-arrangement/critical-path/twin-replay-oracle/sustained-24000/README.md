# Sustained Pro original +5 ms, 24 s, 100 µs testbench debit

Same Pro native image and exact 24 s held dual #827 fixture used in the prior combined-room/noise test, including transport and note offsets. All 12 observed USB event rows byte-for-byte equal to prior fixture. NOR unchanged, 12 active voices with active Room/Delay, 11/11 rows on both kits, audible BREAK (five installed loops).

| Mode | Peak refill | XRUNs | Failed DMA / scored | Guard |
| --- | ---: | ---: | ---: | ---: |
| Existing natural route | 12.682 ms | 506 | 1,003 / 2,005 | 1 |
| Oracle alternate route + simulated 100 µs debit per reuse | **9.724 ms** | **0** | **0 / 2,005** | **0** |

This is 2.958 ms lower at the peak (23.3%), with 1.085 ms left to the target on this trace. 4,362 admitted exact B substitutions, exact scheduler budget per span, natural IRQ overhead separate. Comparison uses full run, no guard bypass. Independent strict witness verifies 2,007 exact cadence edges, no active-bank changes during a refill, 2,005 scored, and actual complete stereo PCM. See receipt.txt for immutable hashes and the separately emitted workload proof.

The emulator charges a modeled serial CPU0 allowance; it does not execute native comparators or actual block copies. The two guest ELF images for the distributions are still unmodified. No claim of native fit/timing, exact sound against independent clean reference, or qualification of unlike/ARP cases. Native cutover and test breadth remain independent.
