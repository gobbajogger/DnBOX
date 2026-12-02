# Replay two Synth One lanes in a full arrangement

These tools stage the exact pinned 906-preset pack and five BREAKs in
virtual NOR for the direct-refill emulator. **They never contact or write
to a keyboard.** Use the [native toolchain and emulator setup](../../synth-one-realtime-handoff/guarded-dsp/realtime-playback/direct-playback.md).
The versioned controller and virtual sample input are from model-matched
published test packages, not firmware assembled by this case runner.

Copy this directory's shell and Python files into an empty working
directory. Put a checkout of this repo under `src/`. Additional builds
can use peer checkout names without hyphens; scoring associates each
capture with the ELF from its named checkout. Export absolute
`JIELI_TOOLCHAIN` and `AC79_SDK` paths. Set `DNBOX_FM1_LIVE` to the
absolute path of the pinned, witness-patched executable (SHA-256
`591ec2546f9a646379d1947e17c386e29822620318ba45e90d5a146c1065785c`).

Download the two model packages listed for source
`360887d6ed20e288d152401b8ce2e122a53302ec` in the
[nightly manifest](https://gobbajogger.github.io/DnBOX-nightly/versions.json),
as `elite-published.fwsc` and `pro-published.fwsc`. The stage script checks
both package digests and the exact Synth One pack digest before using them.

```bash
python3 stage.py extract
bash fixture.sh
for model in elite pro; do
  bash build.sh "$PWD/src" "$model"
  python3 stage.py stage src "$model"
  bash witness.sh src "$model" p607-518 24000 5
  bash witness.sh src "$model" p518-607 8500 0
  bash witness.sh src "$model" p867-460-six 24000 5
  bash witness.sh src "$model" p867-460 8500 0
  bash witness.sh src "$model" idle-dual 6500 0
done
python3 witness-score.py
```

A `-six` suffix sends three held notes per lane. The unsuffixed playing
cases send six notes per lane. The final arguments are duration in
milliseconds and a shared transport/MIDI onset offset. Compare only
phase-matched captures. Check the guard, firmware xruns and independent
DMA edge score as well as peak timing and the PCM hash; one zero counter
alone is not evidence of release readiness.
