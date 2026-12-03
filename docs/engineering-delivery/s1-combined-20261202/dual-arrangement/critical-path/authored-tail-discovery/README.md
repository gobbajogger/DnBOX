# Authored ARP and held-tail discovery tape prototype

These tools do not run the emulator and do not claim a native result or release
pass. Keep their tapes separate from the held-only phase-zero bank sweep.
Examples (generate files only):

    ./tape.py authored-dual /tmp/dnperf/inputs/p900-900-arptrial.objects pro 900 900 --phase 5 > authored.json
    ./tape.py held-tail /tmp/dnperf/inputs/p827-chi.objects elite 827 0 --duration 24000 > tail.json
    python3 -B -m unittest -v

Generate A/B project objects with the existing project-scan and both drum kits
+ BREAK enabled. Do not substitute held-mode project for authored: when available use
DNBOX_FIXTURE_AUTHORED_ARP=1 and DNBOX_FIXTURE_PRESET_B for exact native settings;
that fixture generator presently requires both authored patches to have Delay
and Room enabled. Cover dry/mixed authored paths with a deliberate fixture
generator extension and test the expected load, not by silently enabling effects
or choosing a different preset. Program 0 represents Chicago, not a disabled
lane. Both tapes start playback and keep the full arrangement running; phase
and the two-ms inter-lane skew are immutable fixture parameters for this cohort.
The authored tape does not substitute for the existing historical 8.5-second
same-time dual-#900 recipe. Extend wet duration/windows explicitly if late
damping or guard accumulation extends beyond the selected windows.

Rolling integration: pin tape source, selected exact project object, expected
load independently known from fixture/host classifier, selected content/NOR
seed and both concrete emulator/observer versions in the conductor fixture.
Stage the pinned object only after rehashing it; replay FM1_BENCH_KEYS=keys and
FM1_USB_SEND=midi from parsed tape (no shell eval). Check scorer, actual game
audio timing and native observed load before producing load.json. If native
observer validation is missing or fails, produce no load.json and exit nonzero;
stderr describes the first evidence boundary; stdout is JSON only on success.
Use the same raw strict DMA/cadence scoring as held screening. A measured bad
refill is evidence, not a malformed run.

Observer is the missing native producer, distinct from observer.py validator.
It must match against actual trace, not populate numbers from predetermined
MIDI bytes. Measure per window when an issued matching note is consumed by
the physical-input path, ARP starts/stops reach the synth backend, actual
voice gate+stage/contribution by lane and max simultaneous sounding count,
lane FX allocation/state activity and nonzero return before summing. Observe
true post-release zero-root/no-dry voice frames separately from live FX
histories, and keep an optional fully idle guard for cases intended to decay.
Show drums and BREAK actually render overlapping callbacks, not just loaded
slots. Publish per-window raw edge counts/peak/guard/XRUN and stage overlap
along with independent whole-replay strict DMA evidence. Bind exact model,
ELF/runner/build/tape fixture and raw observer trace; compare same-image
A/A with/without markers before taking timings to rule out marker perturbation.
A terminal fired flag, held-root count, meter peak, loaded slot count, late dry
voice tail, or output hash alone is insufficient. Example inactive history
does not prove FX was not enabled, and still-live history does not prove an
audible return. No claim of all paths or exact native cross-image parity.
