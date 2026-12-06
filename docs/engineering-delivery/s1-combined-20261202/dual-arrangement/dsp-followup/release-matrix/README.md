# DnBOX release matrix candidate: 182 rows

Preserves all 178 rows of 8da4178ee51f86a91d8cae6ecff5d9451c9b9397f6f1092c27ac09ce47d0c00a.
Adds four true 24 s/+5 ms rows using factory #656/#627 in both lane
orders on both boards with ≥1,950 independently scored halves. Existing
8.5 s phase-zero rows remain; a short row cannot substitute. No separate
release/retrigger or authored rows were added.

The sustained fixture uses the same source project object as its exact
ordered short counterpart, but the complete project/tape/content fixture
pin must differ for the sustained recipe. Source program effects, exact
six roots and six actual native active voices per lane, full kits/all
five BREAKs, typed load, model, running candidate ELF and witness
requirements remain unchanged.

Native evidence command:

    python3 -B native_load_profiles.py <layout> <ELF> <terminal-RAM>       --case p656-627-directpair-long-phase5       --project ../pair-656-627/p656-627-directpair.objects       --seed-nor <exact pre-run NOR>

Manifest SHA e2098be934955629c37eeee2c9612faea245e16e3b6be48ca6cf8898be4ef353.
The expanded manifest demands same 10.809 ms threshold with zero guard,
XRUN and independent DMA failure, plus separate trusted native audio
parity. Timing measurements from baseline/reverse work are not pass
receipts. No replay, device writes, releases or repository changes.
