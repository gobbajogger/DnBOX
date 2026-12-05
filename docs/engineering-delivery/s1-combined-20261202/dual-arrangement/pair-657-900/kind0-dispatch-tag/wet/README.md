# Diagnostic-only full-arrangement wet #627

Keep the factory dry-delay fixture, package and release matrix unchanged.
A separate editable project variant enables Synth One lane A Delay with the
firmware's ordinary UI sound edit queue and stores it with project_save().
Scope: lane A #627, lane B Chicago, six held roots in the existing MIDI tape,
808 and 909, BREAK, mixer 909 delay send 85. Original 906-entry FDATA is unchanged.
The input's own ARP is intentionally off as in the held-note factory test. This
is not a replacement for the authored ARP or factory release row.

Reproduce in the retained /tmp/dnperf workspace (generation writes only here):
```sh
R=/tmp/dnperf
O=$R/p627-wet-fixture-owner
bash "$O/build.sh"
# Alternate output name for repeat (the executable uses exclusive creation):
"$O/project-wet" 2 0 2 "$O/repro.objects" "$R/s1-906.pack" 1 627 85
cmp "$O/repro.objects" "$O/p627-wet-chi.objects"
# Optional for another image with an existing aligned cfg-model-p627-chi stage:
python3 "$O/stage.py" <cfg> <pro-or-elite>
```

Compiler options use repo fixture.sh's original host flags + tests/host/original_build.sh
and retained packed Pro header include (avoids shared asset regeneration). Red (no
edit) fails the exact on=1 assertion. Green proves before and after normal
project_save/load: on 0=>1; mix .755, time .166667 s, feedback .5455, Room
on 1/mix .775, original program 627 all unchanged. Fixture objects are 4,998
bytes; three byte changes to the sound object only: stream offsets 849
(0=>128), 993 (0=>2), 2754 (0=>1). Unmodified generator gives the exact original
retained factory SHA and the stager asserts matching dry object bytes and CRC
before replacing the copied NOR companion. No live hardware used.

```
dry object: 83298b8cc9544020c10c6052e3a55bd75d48ed8e1f69b6e3ed4dd4fb86319986
wet object: eb2bf23dbc0ee850b583f418f4e8df08c25b93de8343e0d1beb55bc43a85993d
factory pack: d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43
packed Pro unchanged package: ec9c32bdafb4585b2555dbb8d17022aef3e31e91be0b7163ff659c03796d64c4
packed Pro wet NOR: c3da531beaaa5a9fc766af175438e497cf14c30189dae3b2b8354cd99b240ada
packed Elite unchanged package: 2115ee5612f52a132711849301167b8e675894442f622cf75a355a1343e24577
packed Elite wet NOR: f3865d6876f68a85e8b52fecc834a2d1cfc9bf288a40b65276e9734cdff7b450
```

Native admission still needs independent verification. Use the existing
mixed synth/Chicago arrangement proof (the dual-S1 check-load.py pass bit
correctly rejects a Chicago B), and inspect A's exact current-ELF DSP state:
six held roots, authored room parameters, Delay on + nonzero mix, real delay
topology/length (not 16-sample dry allocation) and history/advanced cursors.
For a strong active signal claim use post-note activity and wet nonzero
samples at one or more attributable captured windows rather than relying
on one terminal zero tail or on target knobs alone. Preserve both live drum
kit witnesses, Chicago and BREAK activity, 360 MHz, fixed independent DMA
checks, guard and XRUN counts. No native run or release action is implied by
this fixture.

## Strict 8.5 s measured results: explicit wet override, not the factory preset

The explicit Delay On=1 project has a separate object SHA and uses shipping project semantics. Both boards show factory preset #627, six physical-note roots, Chicago, both full kits and five BREAK loops, with Delay On=1 w/ mix 0.755 and Room On=1 w/ mix 0.775 in native state. The factory preset fixture keeps Delay Off; neither may substitute for the other.

- Earlier packed oscillator ELF: Pro 10.709 ms, Elite 10.698 ms.
- Later inline delay codec ELF (also includes exact glide): Pro 10.634 ms, Elite 10.657 ms.
- All four: zero XRUNs, zero independent failed DMA refills out of 671, guard active. This is a comparison of two checkpoints, not an isolated codec win from an otherwise identical binary.
- Exact Pro same-image observer kept DAC/DMA/RAM/NOR identical to each run's respective passive-free capture. First guard was rolling, 85.074% at 5.289 s on packed, 85.008% at 5.660 s on inline, below the instantaneous threshold. Board-to-board PCM matches within each version, not between them; do not claim unchanged waveforms under guard.
- Exact combined acceptance is still open. No firmware flags, release limit, default sound, installer or hardware changes.

Source generator and staging script reproduce the exact project object from the original factory inputs, no unlicensed preset data is embedded. Compare objects directly before linking native workload evidence.
