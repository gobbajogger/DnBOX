# Pro factory #35 / #38 authored backend observer

No guest modifications. The sparse observer is compiled out of copies of only
fm1-core and fm1-soc, using the existing offline dependency cache and the
unchanged fm1-live entrypoint. The observer helper belongs to inherent impl
Soc rather than the Bus trait impl. Rustc is invoked directly to avoid writing
the cache or large LTO outputs. Compile authorization and capacity are required.

From this directory, stage fresh local copies and then build:

    base=/tmp/dnperf/twin-preflight-probe-owner/emu
    mkdir -p src/crates bin tmp
    for crate in fm1-core fm1-soc; do cp -a "$base/crates/$crate" src/crates/; done
    patch --batch -d src -p1 < observer.patch
    bash build.sh

The retained 8.5 s phase-zero control uses six held keys per lane and its
existing Play trigger. Confirm all four artifacts via replay.sh. No payload
events imply no author-progress claim. Event rows are accepted backend returns,
not USB sends, with logical callback/sample coordinates only. True 24 s
progress requires separate matched on/off observer replays at the same +5ms
phase, positive accepted on/off on each lane in a preselected early plus a
late segment, enough contiguous logical callback coverage, and an independent
DMA analysis. Matching PCM between observer and control is observer
neutrality, not proof the firmware plays without overruns or sounds right.

For a logical 24 s stress trial, use broad trace scope from callback 380 up
to available completion; choose early [400,520) and late [950,1070) if the
exact control generates all those callbacks. These windows are 430 callback
slots apart (4.99 s in 44.1 kHz render-frame coordinates). If the control
cannot complete the preselected intervals, fail the authored scope rather than
selecting late windows post hoc. Do not infer physical presentation from the
logical callback divisions. For the 8.5 s pilot no 4-second separation is
claimed, and lanes may differ in note order or polyphony.

## Measured pilot

On the exact Pro image and immutable #35/#38 seed, the phase-zero 8.5 s
observer replay matched the retained control byte-for-byte in PCM, full DMA
JSONL, NOR and terminal RAM, and the simulator reports zero NOR operations.
Callbacks [340,570) contain 22 accepted on and 22 off for lane A, and 132 on
and 132 off for lane B. This is real authored backend progress, not evidence
of 12 simultaneous voices. The independent witness rejects playback:
18 of 669 scored DMA edges failed. This is Pro, 8.5 s only, not a 24 s or
both-board acceptance. See summary.json and accepted-ledger.json.
