# Linked opt-in 909 scheduling rule

The firmware source now carries an opt-in diagnostic flag, DNBOX_DIAG_909_ONLY_HYSTERESIS=1. It implements the verified 3.125% threshold for 909-only route changes, keeps the existing 6.25% threshold and policy for all other moves, and does nothing by default. The test first rejected the stock decision for the measured forward case. It passes enabled/default, equality, direction reversal, and don't-change-synth boundary cases after the change.

Elite relink with the flag on: +16 B app flash, 1,936 B free; same RAM and pool. Both flag-off and flag-on rebuilds of the final guarded source match the appropriate previous app image byte-for-byte except the four-byte generated DNR3 link identity. Package sections other than program and DNR3 are identical; the DNR3 payload changes only its two linked ID words. No guard, sample, layout, Bluetooth backend, preset, clock, or hardware changes.

| Elite release workload sample | Peak stock → flagged | Independent missed refills /496 | Firmware XRUN |
| --- | ---: | ---: | ---: |
| Factory #002 mono / #900 ARP, forward | 12.112 → 11.421 ms | 9 → 0 | 5 → 0 |
| Factory #900 ARP / #002 mono, reversed | 11.444 → 10.912 ms | 0 → 0 | 0 → 0 |
| Held #867 / #900, six per lane, wet | 12.726 → 12.676 ms | 151 → 144 | 77 → 74 |
| Held #900 / #867, six per lane, wet | 12.785 → 12.805 ms | 162 → 161 | 81 → 81 |

Every run is 6.5 seconds and still activates the guard once. Exact tapes, preset object inputs and stock controller, unchanged NOR, verified factory-onset S1 snapshots, and actual staged 909 route readback on both factory orders. In the relinked mirror, the earlier switch is already in effect at the beginning of the narrow capture; its exact first native decision frame is not established by that capture. Held captures verify simultaneous six gated voices per lane and both wet returns in dozens of callback-end observations; not a continuous whole-shot claim. Reverse held peak worsens 20 µs in this comparison. Miss IDs can shift after the first dropout and are not matched same-work comparisons. This is not a broad optimization pass and does not authorize changing any default. The pending broader work is matched Pro held, then one-minute unlike and authored replay with the unchanged 10.809 ms/zero guard/XRUN/DMA gate.

Reproduction and checks: build as in the factory replay, enabling the single define only in the experimental flags. Run test-native-909-policy.py against firmware/src/app/engine.c. Original measured Elite candidate FWSC d81e11dfb90ba14930f244f0c7b971f27e78e5d7f7e8e1f7934339caac3ad1aa; the final guarded compile has the same playback bytes and a fresh DNR3 link ID. The example launchers enforce the exact measured stock and flagged sizes and digests; use the matching builds and passive witness without any emulator interception flag. Factory receipt SHA-256 44199587b14c3277f8fba2a5c0c740e986efb119b1d20c5d659f8c70f505062e, held SHA-256 6956c13541ecc6710a49293008575ae1ce366204b2c2199f655506e9db7b988b.
