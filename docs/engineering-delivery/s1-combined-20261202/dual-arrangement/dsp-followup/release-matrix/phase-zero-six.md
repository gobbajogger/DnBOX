# Phase-zero six total held notes

Four historical rows added: #607 + #518 at 24 s and #867 + #460 at
8.5 s, both phase zero, both exact attack+square models, three held
roots per lane (48, 52, 55). Other phase and polyphony rows remain
required. Both effects, both full kits and BREAK/five loops verified
in all four runs. Same model images and input pack as recovery-replay.
No virtual NOR writes.

- #607 + #518: Elite 9.047 ms, Pro 9.056 ms, no guard,
  0 firmware XRUNs and 0/2,004 failed independent refills each.
  Identical stereo PCM.
- #867 + #460: Elite 10.749 ms, Pro 10.742 ms, 0 XRUNs and
  0/669 failed refills each, but one guard each. It still fails.

Stage from the same fixture compiler with
`DNBOX_FIXTURE_PRESET_B=B project-scan 2 2 2 inputs/pA-B-six.objects s1-906.pack 1 A 85`.
Use the `*-six.objects` glob in the same stage script, then
`witness.sh CFG MODEL pA-B-six DURATION_MS 0`. Its `-six`
suffix sends three, not six, roots on each lane.
