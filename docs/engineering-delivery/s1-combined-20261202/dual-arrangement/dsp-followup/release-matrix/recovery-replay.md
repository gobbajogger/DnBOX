# Six recovered heavy-case baselines

One candidate for both models, the opt-in local attack + square-sub stack
in ../../further-attack/. These are partial diagnostic receipts, not a
release pass. Model/scene estimates originally named in the historical
coverage, guard-trigger and dual-arrangement README were added, not
substituted for any existing row. The long case sends 12 actual held
voices. Both model captures have identical PCM for each new case.

| Scene | Elite peak | Pro peak | Guard / firmware XRUN / bad DMA edges per board |
|---|---:|---:|---:|
| #607 + #518, 12 voices, 24 s phase +5 | 10.500 ms | 10.498 ms | 0 / 0 / 0 of 2,004 |
| #867 + #900, 12 voices, 8.5 s phase 0 | 13.391 ms | 13.376 ms | 1 / 176 / 352 of 669 |
| Chicago + #827, 8.5 s phase 0 | 10.726 ms | 10.691 ms | 1 / 0 / 0 of 671 |

All six validate both 11-row drum kits, audible arrangement/BREAK and
five loops. The native load logs verify program placement, held roots
and loaded effects. No virtual NOR bytes changed. The #827 pass on timing
and both DMA/XRUN counters is **not** a pass on the unchanged guard.

To restage from the same checkout/virtual seed setup, compile the
whole-bank-cost fixture as `inputs/project-scan` and use:

```sh
for a in 867 607; do
    case "$a" in 867) b=900;; 607) b=518;; esac
    DNBOX_FIXTURE_PRESET_B="$b" inputs/project-scan 2 2 2 "inputs/p$a-$b-directpair.objects" s1-906.pack 1 "$a" 85
done
inputs/project-scan 0 2 2 inputs/pchi-827.objects s1-906.pack 1 827 85
# stage-pairs: stage.py extend its fixture glob to *directpair.objects.
# stage-more: likewise stage.py with *chi*.objects, which includes pchi-827.
for model in elite pro; do
    python3 stage-pairs.py stage attacksub "$model"
    python3 stage-more.py stage attacksub "$model"
    bash witness.sh attacksub "$model" p867-900-directpair 8500 0
    bash witness.sh attacksub "$model" p607-518-directpair 24000 5
    bash witness-mixed.sh attacksub "$model" pchi-827 8500 0
done
python3 witness-score.py
```

The `pchi-` case uses the mixed witness to send notes on B only.
Record exact source, image and fixture hashes as in the adjacent pins.
