# DnBOX release matrix candidate: 174 rows

The first 170 rows are unchanged from manifest
3affaf6f9968953a4053a0e3a22da13c881e60a81d03b5f10682ac675c77e227.
New manifest: 2747396b0b8a490f9c38c919bd64d3f693af12b3e026f6b3994d566b6c8d44dc.
Adds original factory wet #655/#460 in both lane orders, both Elite/Pro,
8.5 seconds at phase zero, at least 669 independently scored halves,
new structured profile s1-655-460-wet-held. The two ordered project pins
are not interchangeable. The native producer verifies ordered project
hash plus the actual pre-run seed NOR project payload/CRC, then reads
exact native held roots and six active voices each. It requires correct
factory wet mixes and enable bits, real allocation, all five arrangement
meters, 11/11 kit hits and five BREAK slots. This is terminal workload
evidence, not a per-window contribution, zero-dropout or sound-parity result.

    python3 -B -m unittest -q
    python3 -B native_load_profiles.py <layout> <ELF> <terminal-RAM>       --case p655-460-directpair --project ../p655-460-directpair.objects       --seed-nor <exact-pre-run-seed>

Full fixture pin, ELF/runner pins, independent DMA, 10.809 ms, zero guard,
XRUNs and failed DMA edges, and distinct trusted whole-audio parity checks
are unchanged. No replay, firmware write, repo edit or release performed.
