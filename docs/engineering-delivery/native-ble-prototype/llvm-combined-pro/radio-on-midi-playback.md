# Combined LLVM Pro + native Bluetooth plays MIDI in the emulator

On the exact opt-in Pro package, the virtual peer established a BLE link,
discovered the MIDI characteristic, subscribed, sent a 909 kick note and its
release, and disconnected. The native IRQ received both messages, TIMER5
submitted the real Bluetooth-cable MIDI words to the application queue,
and the modeled output contained nonzero audio. The same binary without the
emulator-only SRAM fixture produced zero BLE air packets and silent audio.

## What unblocked it

Do not advertise while DnBOX is still bringing up USB with interrupts masked.
Initialize the native peripheral driver, then start advertising only after USB,
audio and Timer5 startup and global IRQ enable. Before this change an immediate
CONNECT_IND could reach the radio with the IRQ deferred ~32 ms; delayed scanning
proved the packet path but not reliable startup.

A fresh Pro project requests SMC central by default. For this fixture only,
a validated emulator SRAM marker selects the native peripheral role in the
binding without writing project settings. The same selector controls radio
startup, Timer5, output, and SysEx. This was necessary to let Timer5 dequeue:
the mixed-role diagnostic held both valid staged packets but never admitted
them to MIDI input, causing silence.

## Evidence

- Package SHA-256 `f98f2abf24638c7f38dd09153ea4b30f0cd041518bbd9e50b1991d9081a260d9`,
  ELF `61987f02d1beceb36af1703b595dd0459c8d3f914c6905d614f500796853db75`.
  PI32 LLVM 23.1.6-2, 552,536 B app with 136 B flash spare and 944 B pool
  margin. Existing guard and ROM build checks passed, no legacy controller.
- [Scripted peer](peer-music-909.script) advertises/scans, receives the first
  peripheral PDU at event 1, completes GATT discovery and subscribes.
  Note On and Note Off are acknowledged; all 32 modeled connection events
  received. It terminates, and the peripheral resumes advertising.
- [PC watch evidence](virtual-midi-pcn-watch.txt): native IRQ received
  `0x64249909` and `0x00248908`, then real `midi_in_put` received
  `0x64249919` and `0x00248918` (cable 1).
  Check [the air trace](radio-on-midi-air.txt) rather than inferring success
  from the bounded runner exit status.
- With the radio fixture, 32,532/44,100 modeled output frames were non-silent;
  no fixture gives 0/44,100 and zero air packets. Both runs reach their planned
  650M-instruction diagnostic limit, not a fault. This paired control proves
  the audio came from incoming native BLE MIDI. It is not a strict DMA speed
  comparison, and does not demonstrate the one-minute heavy performance gate.

## Reproduction and limits

Start from [the previous source checkpoint](radio-on-first-air.md). Apply
[the startup/role patch](defer-and-select-peripheral.patch) to the scratch
firmware and compile [the deferred radio source](radio-object/dnbox_native_radio_deferred.c)
using the same pinned native object recipe (in place of its prior main C file).
Use [the scoped SMK-compatible emulator patch](w0ts-smk-virtual-rearm.patch)
against w0ts e068add1. Both controls use the same package and
`FM1_NESTED_IRQ=1 FM1_BLE_CENTRAL=script`,
`FM1_BLE_SCRIPT=peer-music-909.script` and `FM1_BLE_LOG=...`. Set
`DNBOX_NATIVE_BLE_FIXTURE=1` only in the on arm. The firmware test flag and
the four-word marker are strictly for virtual RAM. Use no physical device.

This is a single unbonded peripheral, not SMC central, full reconnect
qualification, two-peer operation, or hardware validation. The supported
JieLi + legacy Bluetooth path is unchanged. The next fair heavy A/B must
use a BLE-aware strict DMA witness, matched workload and radio fixture,
and an audio SRAM execution layout that does not permit fetches from
radio-writable memory. No default or public install image changed.
