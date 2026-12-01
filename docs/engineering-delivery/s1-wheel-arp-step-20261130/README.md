# Synth One wheel mapping, sequence playback and step entry

## Result and use

The implementation restores the original Synth One preset wheel assignments,
adds a saved custom destination, fixes arrangement-triggered Synth One arps, and
adds physical keybed pitch entry while a step pad is held.

1. Select either Synth One part. Open **MODULATION → MOD WHEEL → TARGET** to
   choose one of 61 destinations or **OFF**. Move the physical wheel, or send
   MIDI CC1 on the part's channel. Save the project to retain the custom route.
2. Load an arp preset and trigger it from the arrangement sequencer. Its notes
   now supply the root notes to the existing Synth One arp/arp-sequence engine.
3. On **ARP SEQ**, hold a step pad and press a physical key. The key assigns the
   pitch and enables that step. Releasing the pad keeps the edit. An ordinary
   tap still toggles a step, and the existing knob edits remain available.

The implementation uses the existing project sound storage. Factory preset
recall restores that preset's factory route; save a project to keep a custom
route with the current sound. Changing TARGET alone does not jump the new
parameter. A real wheel movement takes control; turning the corresponding
parameter knob takes control back, including the legacy CRUSH knob. The next
wheel movement can take control again. Wheel motion can be recorded and replayed.

![Wheel target with a long destination name](visual/mod-wheel-long-target.png)

## Exact source

| Identity | Value |
| --- | --- |
| Public implementation commit | `a161895db982d2bc58e0f559e95b0bcbba2c8974` |
| Public branch | `lane/sound-s1-wheel-arp-step-20261130` |
| Complete implementation tree | `6802338aafc41a6d5cb7c8997710047bb949f58c` |
| Local integrated host-test commit | `218e43176fef8a54faa603024883f142847da37b` |
| Local integrated host-test tree | `6802338aafc41a6d5cb7c8997710047bb949f58c` |
| Immediate public predecessor | `67688064b1dbc02b4ee5652b57cac03038019ede` |

The local integrated commit and public implementation commit have the same
complete Git tree. All 54 changed blobs and the resulting remote tree were
verified against local Git object IDs. The exact public commit was then
imported by matching its raw Git SHA, and both native builds used an isolated,
clean checkout of that public commit. Its `a161895d` stamp is checked in each
composed application. Earlier performance-pad, wheel-readback and piano-roll
work remains in the predecessor history.

This evidence update is separate from the frozen implementation. It adds
verification records, reproduction scripts, reviewed screenshots and a
test-output reporting correction; it does not change the firmware built from
the implementation commit.

## Behavior and compatibility

### Preset wheel routing

The original presets select cutoff, LFO 1 rate or LFO 2 rate. The implementation
uses those original assignments and response laws, including the original
inverted cutoff-wheel direction. The source chain was checked from MIDI CC1,
through the original vertical pad, to the destination callback and setter.
The pinned upstream sources and licenses are recorded in
[`SOURCE-MANIFEST.json`](../../../tests/fixtures/synthone-modwheel/SOURCE-MANIFEST.json).

The authenticated 906-program owner bank and historical 694-program bank retain
their original native parameter writes. A compact route side table applies only
when the count and CRC identify one of those two exact packs. An unrelated pack
with the same program count does not receive stock metadata. The supplied bank
archive and native pack hashes are recorded in
[`stock-manifest.json`](../../../tests/fixtures/synthone-modwheel/stock-manifest.json).
The archive and private build inputs are not added to Git.

Custom routing uses a previously unused extension byte, with no project schema
or stored byte-count increase. OFF is explicit. Performance motion does not
overwrite the saved patch's base value. USB, BLE and TRS CC1, the physical
wheel, both parts, destination readback, queued changes and preset/part
boundaries are exercised by the focused tests. Switching OFF during a held
gesture cannot allocate an invalid motion lane.

### Arrangement-triggered arps

The shipping compact Synth One engine has no internal arp. Its arrangement
input previously bypassed the shared wrapper arp, so arp presets did not play
their intended pattern from the arrangement. Synth One sequence roots now feed
that wrapper. Source/channel ownership prevents a live note release from
removing an arrangement root, and vice versa. Adjacent short gates between
render calls preserve the empty-to-held edge so the next root starts promptly.
Transport stop/restart and ordinary non-arp patches are covered. SuperJ6 keeps
its established direct arrangement-playback policy.

### Held-step keybed entry

Pitch assignment and step enablement are one existing-protocol transaction.
All 37 physical keys are read independently of their pad-bit aliases. The
editing press and matching release are consumed, preventing an extra live or
recorded note and preventing the edited step from toggling off on pad release.
Page, part, preset, modal and panic boundaries cancel stale gesture ownership.

ARP SEQ keeps its existing relative-pitch format and C3/MIDI 48 display reference.
Synth One represents offsets above +12 with the existing OCT+ bit, so all normal
keybed notes, MIDI 36–72, are represented exactly. SuperJ6 stores the offset
directly. Shifted keys outside the existing supported offset range clamp to that
range. No stored sequence format was widened.

## Verification

### Integrated host regressions

The isolated final implementation tree passed **18 of 18 selected suites**, with
zero failed, missing, extra or not-run results. The full invocation, before/after
source identities, results and logs are under [`host/`](host/).

| Coverage | Observed result |
| --- | --- |
| Sequence-triggered Synth One arp | 20 owner/scenario cases |
| Factory provenance and routing | 694 historical, 694 foreign-pack and 906 stock programs; 230,400 immutable native writes |
| Original wheel response laws | 3,840 parameter writes across every CC1 position and five tempos |
| Wheel routing, ownership, persistence and recorded motion | 1,309 checks per runtime owner, 2,618 total |
| Every custom destination through the real UI | 5,687 checks, including knob takeover for all 61 destinations on both parts |
| Physical held-pad/keybed gesture | 17,373 checks across both parts, both arp engines and shifted key ranges |
| Existing live key behavior | 18,001 checks |
| Existing physical REC key coverage | 1,250 checks |
| Existing performance controls | 895 checks |
| Shared pattern-field dispatch | 49,537 checks |
| Exact Chicago chorus control formulas | 98,322 checks, including all 16,384 control pairs |
| Exact Chicago drive control formula | 528 checks across every control value and complete state comparisons |
| Existing Chicago modulation equivalence | 13,972,422 channel samples and 49,152 calls per compiler mode; PCM/state/history unchanged |
| Synth One tape presentation | 1,536 frames, 128 panels, 396 edits and 3,763 checks per mode; zero rejects |

The 18-suite receipt also includes the existing arp-engine, arp-step,
piano-roll and wheel-motion suites. The native audit parser has nine additional
fail-closed qualification tests. Retained worker-stage AddressSanitizer and
UndefinedBehaviorSanitizer logs cover the sequence arp and exact Chicago
control-curve changes. These supplement the normal-build integrated suite;
they are not a separately instrumented run of the entire frozen implementation.

The frozen tape runner's final banner and summary JSON had stale coverage
labels. Its runtime assertions and logs contain the actual counts shown above.
The accompanying reporting-only correction is separately rerun and recorded;
the original integrated receipt is retained unchanged.

### UI review

The first layout placed MOD WHEEL as a fourth LFO ROUTING bank and crowded
existing labels. The accepted layout places it beside LFO 1 and LFO 2 in the
renamed MODULATION section, keeping three banks and all sixteen top-level
sections. A combined destination label removes the overlapping bank caption.
Independent review checked OFF, cutoff, both LFO rates, the long ROOM IN CMP
THRESHOLD label and both themes of the affected screens. The accepted frames
have readable labels and no header/footer collisions.

![Existing LFO routing remains readable](visual/lfo-routing-light.png)

### Native builds and memory

Both models pass the pinned native direct build and the unchanged memory gates.
[`native/native-build.json`](native/native-build.json) records the exact public
source, compiler/SDK/payload hashes, arguments, artifacts and final input checks.

| Budget | Elite | Pro |
| --- | ---: | ---: |
| Application bytes | 552,576 / 552,672 | 552,564 / 552,672 |
| Flash headroom | 96 B | 108 B |
| Application tail | 1,295 / 1,312 B | 1,295 / 1,312 B |
| Ordinary RAM | 99,108 / 99,840 B | 99,108 / 99,840 B |
| Ordinary RAM headroom | 732 B | 732 B |
| Pool usage | 123,984 / 132,864 B | 123,984 / 132,864 B |
| Required pool reserve | 8,192 B | 8,192 B |
| Margin beyond reserve; minimum 512 B | 688 B | 688 B |
| XDATA headroom | 114 B | 114 B |
| FITTAB headroom | 47 B | 47 B |

The builds also pass the 852-instruction `.ram_text` no-call check, the
single-precision/no-soft-double check, register-access policy, locked settings
and original-input integrity checks. Compiler warnings remain in the retained
logs; this is not a warning-free-build claim.

Fit is retained through equivalent cold UI/control code, compact wheel metadata,
size optimization of the event dispatchers and exact integer forms of existing
Chicago control tables. Sample-processing loops are unchanged by the table
replacement. No voices, arp features, samples, memory reserves or thresholds
were removed. Flash headroom is small; future additions still need both native
budget checks.

### Native transfer audit

Final exact-public-ELF audit results are recorded under [`native/dispatch/`](native/dispatch/).
The audit covers selected copied dispatch functions, direct transfers and all
nine new wheel XIP-entry calls. Its manual supplement checks the existing
relocated register calls and guarded switch-table entries using the pinned
emulator's PI32 r3 semantics. Each model passes 451 direct transfers across 11
functions, nine absolute wheel entries, five relocated register calls and all
28 reachable targets in five guarded switch tables. Four table-padding bytes
are unreachable. Receipts retain the whole-disassembly hash; only the selected
function disassembly is included here. This is a scoped placement audit, not a claim that
every instruction in the entire firmware was manually reviewed.

### Strict emulator replay

Final playback measurements are recorded under [`native/emulator/`](native/emulator/)
and summarized in [`native/emulator-results.json`](native/emulator-results.json).
The runner uses each exact composed public-source application and tail, a
pinned emulator, and unchanged loaded project/sample/settings fixtures.

**Both final serial runs pass.** The unchanged runner used `--workers 1`.

| Playback witness | Elite | Pro |
| --- | ---: | ---: |
| Simulated duration | 24,000 ms | 24,000 ms |
| Valid scored audio refills | 2,005 | 2,005 |
| Failed / incomplete / late refills | 0 / 0 / 0 | 0 / 0 / 0 |
| Firmware late / xruns / guard activations | 0 / 0 / 0 | 0 / 0 / 0 |
| Peak render; limit 10,809 µs | 9,809 µs | 9,820 µs |
| Minimum refill margin | 1,802.730 µs | 1,791.096 µs |
| Triggered kit rows | 11 + 11 | 11 + 11 |
| Nonzero completed audio banks after six seconds | 1,550 / 1,550 | 1,550 / 1,550 |
| UI frame starts | 694 | 697 |
| Valid XDATA fonts | Yes | Yes |

The first concurrent attempt passed Elite, but its Pro process received SIGKILL
around 20.1 simulated seconds and the combined receipt correctly failed. That
attempt is retained under [`native/attempts/parallel/`](native/attempts/parallel/).
Host memory pressure was plausible, but kernel/cgroup evidence was unavailable,
so the cause is unconfirmed. Completed generated build outputs were reclaimed
after retaining their evidence, then both models were replayed sequentially.
The new ELF, application, tail and package hashes are identical to the first
attempt. No source, scoring criterion, timeout or native gate was relaxed.
The serial run's 66 host samples recorded at least 1,765,248 KiB available
memory and a maximum emulator RSS of 132,880 KiB.

The scope is two finite, strict/no-skip 24-second virtual runs at 360 MHz with
the existing six-note Synth One/Chicago/drum-kit/BREAK playback fixture. It is
not physical keyboard acceptance, a full release gate, or a guarantee about
every possible arrangement. No hardware was written, no installer or release
was published, and the version remains 0.0.31.

## Reproduction and review

Use [`reproduction/README.md`](reproduction/README.md) for the frozen source,
input pins, host command, native builds, package composition, replay and native
transfer audit. Retained receipts keep the original local paths as provenance;
the source commit and content hashes identify the inputs independently of those
paths. [`evidence-manifest.json`](evidence-manifest.json) hashes the retained
evidence files. The documentation and test-reporting follow-up does not require
another firmware build because it leaves every native implementation input
unchanged.
