# Same full mix: voice throughput follow-up

All measurements below are Pro on the same Codex #518 objects and Dot-pinned
stock-clock emulator specified in the parent experiment. No reduced load,
dropped effects, changed filter quality, or installer release.

| Exact candidate | Peak µs | Firmware xruns | Repeated PCM frames | Free XIP |
|---|---:|---:|---:|---:|
| RNG-prefill 2+4 reference | 21,414 | 175 | 89,088 | 1,620 B |
| 49-entry semitone ratio lookup | 21,456 | 176 | 89,600 | 1,440 B |
| Plus three-term per-frame control cache | 21,536 | 175 | 89,088 | 1,280 B |
| Separate Codex phase-cache port on RNG-prefill | 21,397 | 175 | 89,088 | 1,844 B |

The semitone table was derived from the original Pi32v2 math, with untouched
fallback for inputs outside ±24. The per-frame cache shares only the rounded
pitch factor, FM index and cutoff modulation. Both keep processing order and
moving envelopes. The shared cache release-shaped diagnostic had the exact
same native captured PCM as the RNG-prefill run, but no timing gain.
The host variants preserved **7,127,920 stereo frames and complete state**
for all 694 factory programs in this actual pack plus INIT (179 programs
entered the worker, seven fault types). The test warms with 512 × 256 frames
to reach the guard's exact smoothing fixed points. An initial 160-span
warm-up admitted no programs and is not counted.

The independent phase-cache port is derived from the operation in
`20f3ae6fa1eca9bd61b7d19c830708da6603d32e:experiments/s1-only-timing/osc-phase.patch`,
already present in the Codex wet reference branch but not Dot's baseline.
It computes the same osc1/2 cycles/sample and Q32 increments, sub increment
and FM modulator increment when k-rate updates them. The sample-dependent FM
carrier remains unchanged. The 2+4 candidate's 184,864 threaded host frames
and all persistent state matched, with the new derived cache fields checked
against original expressions before normalizing comparison. Native free XIP
improved 224 B, pool margin 27,464 B unchanged, and peak moved 17 µs. The
number of underruns and repeated frames did not improve. This is not a
proposal to trade phase order, stereo character, voice count or polyphony
for throughput.

The bit-exact 909 tom optimization and larger worker ring assessment are in
`toms` and `ring-depth`. Tom fast-path admission was 69.1% of samples but the
matched full-mix improvement was 6 µs and one xrun, with 560 B extra flash.
An eight-slot transactional ring is affordable in RAM but combines poorly
with another core-1 job. Terminal READY cannot arrive arbitrarily early;
observed relevant peer wait weight is only roughly 2–3.4% in the matched
native slice. Do not choose a deeper ring as a solution to the >10 ms gap.

## Independent trace limitation

`audit-trace.py` analyzes the pinned 8-second Pro control and the diagnostic
4600 ms shot. The 8-second traced replay matched the untraced PCM, RAM, app
image and NOR exactly: 616 DMA edges, 434 firmware completions, 159 late.
At least 11 nonzero 512-frame repeats occur at every possible PCM alignment.
The shorter shot's raw/edge prefixes differ, so it cannot be used to measure
between-snapshot progress on a single timeline. The trace lacks write coverage
for individual banks. Keep separate edge/completion/repeat checks and do not
treat a single counter or a clean-looking waveform as proof of zero dropouts.
The separately built Codex bank observer corroborates partial refills on its
own exact tuple, not on this different binary.

## Running the new tests

Compose the source as in the parent reproduction; use DN_START=2 and the
`rng-prefill` patch set, never a broader unqualified publication scope. To
test semitones, apply `semitone-lut.patch`; enable DNBOX_S1_SEMI_LUT=1 in
DN_EXTRA. Test `shared-kr.patch` on top with DNBOX_S1_SHARED_KR=1 additionally.
The host scripts in `host` compile the variants while retaining the same
control. Run `WORK_SPLIT_START=2 WORK_TILE=256 bash host/test-library.sh OLD NEW`
with the shared-kr sources; verify all seven fault counters printed.

For the separate phase port, apply `codex-osc-port.patch` directly to 2+4
RNG-prefill (no semitone or common-control prototype), set
DNBOX_S1_PHASE_ABI=1 and DNBOX_S1_PHASE_CACHE=1 in DN_EXTRA, and compile
the target offset witness with DNBOX_S1_PHASE_ABI=1 as well. The phase-host
script applies ABI to both TUs, phase-cache only to candidate; run with the
same 2+4/256 flags. Reuse the exact stock controller and original fixture.
No candidate meets the target, and none is selected for an installable build.
