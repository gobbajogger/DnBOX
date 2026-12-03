# DnBOX release matrix candidate: 178 rows

Preserves all 174 existing rows from
2747396b0b8a490f9c38c919bd64d3f693af12b3e026f6b3994d566b6c8d44dc.
Appends both factory #656/#627 lane orders on Elite and Pro, 8.5 seconds
at phase zero, minimum 669 scored independent halves, profile
s1-656-627-factory-held. #656 Delay must be on/.11 with Room on/1.
#627 factory Delay must remain off/.755 with Room on/.775. The previous
saved-wet edit is specifically rejected, even if the patch label is right.

Exact ordered project hash, pre-run NOR object payloads/wrappers, six real
active voices + exact six held roots in each lane, both kits (11/11), all
arrangement meters and five BREAKs are checked. The factory delay-off lane
need not have a nonzero Delay allocation. This is terminal workload proof,
not native transition, sustained wet return or sound parity evidence.

    python3 -B -m unittest -q
    python3 -B native_load_profiles.py <layout> <ELF> <terminal-RAM>       --case p656-627-directpair --project ../pair-656-627/p656-627-directpair.objects       --seed-nor <exact-pre-run-seed>

Same full fixture/runner/ELF pins, zero guard/XRUN/failed DMA, <=10.809 ms,
and trusted native audio parity apply. The known measured failures are
evidence for coverage, not passing receipts. No replay or repo changes.
