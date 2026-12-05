# One-case rolling discovery prototype

No native replay was run; keep the discovery runner separate from the release gate.
Apply the sibling patch to a copy of stage-mixed.py located beside that
workspace's toolchain inputs (the script resolves those against its own location).
Use `python3 stage-mixed.py stage "$cfg" "$model" --project "$obj" --output-dir "$run"`
to stage only the selected board/case. Legacy batch calls remain supported.

screen.py is the bounded conductor. Provide two trusted executable helpers:
stage receives the temporary run directory and calls the one-case stage
command above, while replay receives that directory and uses the existing
native witness/FM1 configuration with the pinned project/tape, followed by
check-scan or equivalent native workload observation. Replay must leave
ram.bin, dac.s16le, dma.jsonl, load.json, metrics.json (peak_us,
guard_activations, firmware_xruns). Paths to case, ELF, runner, fixture,
scorer and helpers are provided as DN_SCREEN_*; case carries model,
duration_ms, phase_ms, min_halves and expected ELF/runner/fixture hashes.
Fixture means a pinned archive/index binding actual project, MIDI tape,
content seed and arrangement, not merely the project .objects file.
The strict scorer is strict_witness.py; --scorer points at dma_score.py.

Each complete case emits its own immutable JSON receipt. Missing/invalid
evidence creates no receipt. A valid witnessed deadline/guard/XRUN/edge
failure is a completed **failed screen**, not a pass. Temporary evidence is
deleted when the process ends; use external capture/preservation for
release evidence and replay selected screen outliers into pinned storage.
This bounds the orchestrator to one case per invocation, not tool-internal
runaway file allocation; run serially until space is available. The tool
does not claim release parity or implementation of new feature probes.

Run `python3 -B -m unittest -v` in this directory.

## One actual held-control pilot

After native replay is permitted and there is enough scratch, run:

```sh
/path/to/dnbox-bank-screen-worker/run-held-pilot pro packed-room-frame-noise \
  /workspace/scratch/3a7051e761a0/s1-held-pro-pilot
```

The output directory must not exist. The optional fourth argument overrides the
emulator path with the intended strict runner. This generates provenance, then
runs #827 + Chicago, six held notes on A and original Room/Delay settings, in
the 8.5 s phase-zero arrangement. It verifies pin matching and uses the staged
project, actual USB MIDI tape and keys, native workload checker, actual ELF-
symbol counters, and strict DMA scorer. Output is still discovery-only. It
does not test release/retrigger/long-tail behavior or qualify sound parity.

Hold-screen any factory preset by appending a runner path, preset and lane
to the pilot arguments; e.g. /tmp/dnperf/emu/target/release/fm1-live 1 b.
The pinned default and FTZ host distributions must agree on the expected
active cohort for every preset; the terminal native check may not supply
its own expectation. Six key-downs are delivered, preserving authored mono.

The rolling, sequential range sweep (does not run release or authored ARP):

```sh
./sweep-held packed-room-frame-noise /path/to/new-elite-pro-held.jsonl.gz \
  /tmp/dnperf/emu/target/release/fm1-live 1 906
```

Use disjoint range/ledger shards for staged rollout. Each gzip member keeps
its case and fixture pins, optional validated receipt, and completion
marker. An observed bad performance row still has a receipt. Missing or
invalid evidence has no receipt; the loop proceeds and exits nonzero.
At most one case of raw artifacts is retained under DNPERF_SCREEN_SCRATCH
(default /tmp). The compressed ledger is persistent and grows with coverage.

Both original native #827 + Chicago phase-zero pilot receipts are included next to this file: Elite 10.152 ms, Pro 10.141 ms, 0 guard/XRUN/failed DMA of 671 each. These used the original adapter before the new preset/lane parameters, and do not validate the generalized sweep. First shard running separately.
