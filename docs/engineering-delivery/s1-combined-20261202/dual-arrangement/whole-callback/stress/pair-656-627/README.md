# Factory #656 / #627, both lane orders (held screening only)

Both ordered project objects were generated through the pinned existing
project-scan public preset selector. Factory controls were not edited.
- #656: Delay on/.11 and Room on/1.
- #627: Delay **off**/.755 stored mix and Room on/.775. This is not the
  saved-delay-enabled #627 fixture.

Both presets have an independently confirmed six-voice cohort in the host
default and FTZ scans. Native evidence will still require six actual active
voices and the same six held roots on both lanes, exact preset and effect
order, positive allocation for #656, all kit rows, all arrangement meters,
and all five BREAKs. The diagnostic pair measures multiple unlike DSP
paths; there is no claim that it is the hardest case.

Reproduce objects with bash generate.sh (fresh output only). To stage later,
use the rolling one-case stage patch and an output with the same case stem:

    cfg=<actual-profile>; model=<elite-or-pro>; case=p656-627-directpair
    R=/tmp/dnperf
    patch -s -o /absolute/scratch/stage-one.py "$R/stage-mixed.py"       /workspace/scratch/3a7051e761a0/dnbox-bank-screen-worker/stage-single-case.patch
    DNPERF_STAGE_ROOT="$R" python3 -B /absolute/scratch/stage-one.py stage       "$cfg" "$model" --project "$PWD/$case.objects"       --output-dir "$R/$cfg-$model-$case"

The existing witness-mixed runner dispatches the exact six-root synchronized
MIDI tape to both A/B for either stem. Preserve exact board + phase + duration
and the immutable pre-run NOR separately from any post-run dump. Load check:

    python3 -B check_pair.py 656 627 <ELF> <terminal-RAM> "$PWD/$case.objects" <pre-run-NOR>

Swap both case/argument order for p627-656-directpair. No transition tape,
release admission, audible FX returns, deadline or DMA data is claimed.
A later transition cohort needs a native per-window observer that proves
accepted key-ups and retriggers against actually overlapping Room/Delay
tails, not merely notes sent or terminal gate/knob state. Do not treat the
held case as covering that cohort.
