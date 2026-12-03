# Pro diagnostic fixture: #656 A / #627 B, 8.5 s at phase zero

Replay only after disk authorization. Use the exact Pro seed/ELF, emulator, initial Play and settings of the retained UI/USB diagnostic. Seed the existing flash copy, never use a real device. The combined JSON sets `FM1_BENCH_KEYS` (keys), `FM1_USB_SEND` (usb) and `FM1_DNBOX_STAGE_WORDS` (watch). The one coincident service/key timestamp already present (5500 FX and STATE) remains in the original order of the independent input sources. Six initial notes per lane once and only four native USB release/retrigger pairs are injected. The watched RAM addresses are Pro-image-specific. Do not reuse them for another ELF without matching its map.

Direct combined test inputs:
- Play 3550/3600 once; PARA/FX/SEQ twice; packet bytes and timing are preserved from pinned service probe (trailing-newline source sha256 88a3739211950823ddc8db4b67ad8249d700908afd9d6c133e667123ca6a09ac).
- HELLO seq 99, 20 STATE seq 100–119, bad CRC seq 120, recovery STATE seq 121. There are 21 valid STATE replies plus HELLO and BAD.
- Four transitions A48 5650/5746, B52 6250/6346, A65 6900/6996, B59 7350/7446; same-slot native proof, not just matching pitch or sent MIDI logs.

Stream the native `record -` PPM output to `python navigation.py crop > crops.json` (no raw frame spool); capture stderr separately as run.log. Keep raw independent DMA, DAC PCM, RAM, NOR and image hashes as in the parent protocol. Run `python fixture.py witness run.log crops.json`, then independently `DNR3_CODEC=/absolute/path/to/pinned/dnr3.mjs node probe.mjs receipt 2 < run.log`. Both commands must exit 0. The report form of probe is diagnostic only and does not pass absent replies. `fixture.py witness` requires all six observed native views with meaningful LCD pixels, exactly twenty enqueued physical-note messages, four same-lane/same-slot backend stage transitions and 10+ full-table snapshots in both sustained held windows. It does not verify UAC, radio, EXT transport, hardware USB timing, or prove physical DAC output. Independently score the raw DMA witness/guard/XRUN and compare only against a baseline with identical combined tape; the activation checkers are not a release gate.

Tests (no build or replay): `PYTHONDONTWRITEBYTECODE=1 python -m unittest -v`. Earlier independent transition captures are valid counterexamples/support for each source but do not count as combined evidence.

## First partial combined diagnostic
On exact Pro #656/#627, all six requested native UI commits and all four
same-slot transitions were verified in the native RAM watch. USB produced
17/21 typed valid STATE replies (sequences 102, 110, 113, 117 missing), with
one correct bad-CRC rejection and later recovery. Longest response was
250 guest ms, not physical USB latency. Audio was 13.902 ms, 176 firmware
XRUNs, one guard, and 352/669 independently failed DMA. This joined fixture
has no identical-input no-navigation control yet; prior 18/21 nav-only
observation used a different tape. Don't assign the extra missing reply to
retrigger alone. Guest audio and final PPM were retained separately.
Scratch overflow prevented the final six LCD crop receipt from being
written; panel-ID checks are not pixel checks. DMA footer/PCM/RAM were complete
and scorable independently; NOR unchanged with zero flash operations. No
activation/release pass.

## LCD witness recovered
Repeated the same pinned input, streaming crops to separate scratch and
discarding only the redundant copy of guest recording audio. Run completed.
PCM, raw DMA, RAM and NOR compare exactly to the first run, as do all native
stage and USB log rows. The UI checker now verifies all six applied views
(1/3/8/1/3/8), six nonblank crops, and five distinct crop hashes. The
joint note/UI witness passes. The strict typed USB witness still rejects
the missing reply at sequence 102, and the report still shows 17/21 valid
replies. Audio gate still fails. This is a qualifying workload witness,
not qualification of playback or USB performance.
