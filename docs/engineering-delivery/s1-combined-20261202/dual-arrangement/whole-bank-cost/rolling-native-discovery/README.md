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
