# Parallel exact global reverb right allpasses

Experiment only. Added after the isolated joint full-sine/808-prefix/909-sampler control. It is not a product setting, and does not change the installed release. Compile with the same toolchain and flags plus `-DDNBOX_PARALLEL_RV_TAIL=1`.

The global send delay was already idle in both stress fixtures (quiet count equals the 79,200-frame line length), while global reverb quiet count is below its 9,548-frame cutoff. Thus splitting global send Delay from Reverb would not help. This variant instead parallelizes the right stereo allpasses of global Reverb only on the kind of span that cannot already pipeline the master. It preserves the original 64–256 frame invocation size, all comb and left/right allpass expression order, master timing, live kick sidechain routing, FX quiet thresholds, and all sound controls. The authored Synth One insert effects are unchanged.

Main remains sole owner of the reverb HP, shared combs, left allpasses, and quiet count. It publishes alternate-signed right comb totals in batches of 16 with the existing dual-core synchronization. Core 1 computes right allpasses into shadow write journals before publishing completion, never touching persistent history until core 0 commits. Both right allpass lengths (579 and 457) exceed the maximum callback span (256), so a span never rereads a cell it stages. The term buffer and two journals reuse three nonoverlapping mixer buffers that are dead after the kit/BREAK additions. On failed/late worker acknowledgment, only the right path replays from its unchanged history, using the exact terms already produced. No duplicate left or delay advancement; partially written output is fully overwritten. The muted return multiplier is captured at the ordinary reverb loop entry, not at asynchronous worker launch.

Host: `bash check-rv.sh /path/to/control/source /path/to/patched/source` verifies 16,448 varied blocks / 2,423,792 frames including complete reverb/delay/compressor state, both outputs, wrap, mute, signed zero and tape delay across 12,927 dispatch requests. It covers refused dispatch, successful return, injected faults after 16 right outputs and a terminal fault after writing all right results. Native Pro fits with 3,204 B XIP free (+944 B code), +36 B static RAM and unchanged 27,392 B pooled margin above the 8,192 B reserve.

## Native Pro timing

Independent uninstrumented exact input pairs (identical project, controller, seed, and emulator hashes; each package/ELF matches its own variant) at stock 360 MHz. Explicit sequencer-start witness observed 60 transport clocks, with >10 before and >10 after the six USB note-ons. No flash writes, skip or worker failure. Right-mailbox RAM at the terminal capture proved the last eligible call was 244 frames and all 244 terms were published on both workloads. More exact staging did not make audio deadline behavior better.

| Scene | Joint control peak | Right split peak | Stale / late control → trial | Complete control → trial | Stale pre+post note trial |
|---|---:|---:|---:|---:|---:|
| Dry INIT + 808 + 909 | 15,515 | 15,498 | 40 / 41 → 43 / 44 | 349 → 346 | 6+37 |
| Wet After the storm + 808 + 909 | 19,952 | 20,002 | 40 / 41 → 42 / 43 | 345 → 343 | 5+37 |

Reject both. In both controls, 3 pre-note and 37 post-note stale spans were observed. The parallel split does not recover any mixed, post-note stale span, and adds deadline misses before notes. This does not disqualify other DSP reductions; it specifically rules out this same-span split and journal as a useful scheduling change in the tested context.
