# DnBOX reference provenance draft (not a new reference)

## Producer and qualification

- First use a pinned, independently reviewed native baseline whose exact
  fixture already completes at 360 MHz (strict/no-skip, same seed, board,
  event tape, phase, duration and sample rate). It need not hit the 10.809 ms
  **candidate** bar if the DMA witness proves zero missed writes and firmware
  confirms zero XRUNs and zero guard. Do not use failing DAC as an oracle.
- Calibrate passive observer on retained Pro #827+Chicago in
  /tmp/dnperf/native-state-projection-owner. Existing evidence is aligned
  callback 672 within edges 672/673; currently covers lane A only. Terminal
  RAM taken mid-next callback is not interchangeable with published state.
- Use passive symbol-resolved observers for ISR bank selection, ordered writes,
  engine_render entry offsets, command application/physical-key drain, transport,
  MIDI, sequencer/ARP/BREAK dispatch and post-store completion. Project 256-frame
  call offsets plus within-call subspan offset to a 512-frame half; do not infer
  application from host USB-send time. Trace ordinal and typed payload
  (including note lane/source, gate and velocity; transport and all live changes).
  Verify expected logical schedule against an independent tape/initial-state pin,
  not a failing image's consumed schedule; that schedule may already be delayed.
  Classify boot/setup separately and prove pre-scored initial state and PCM.
- Bind native ELF, model, runner, seed/NOR/assets, schedule, fixture, duration,
  phase, exact full DMA trace, played PCM, and approved typed-state schema hashes.
  Authenticate scorer output and cross-check snapshot's following active-bank
  fingerprint; checker here consumes these as trusted entry inputs. Require
  same-image observer-off/on PCM/DMA/RAM/NOR hashes on clean control. A useful
  diagnostic can run a baseline ELF faster to avoid misses, but USB and key
  poll app timing, boot/arm chronology and wait paths may move. First match
  applied logical schedule and strict-clean PCM/state at both speeds. A faster
  clock, relaxed deadline or guard override is never the only parity witness
  accepted by this draft. No native rebuild or replay was attempted here.

## Canonical state v2 expansion inventory

Review a cross-ELF schema with explicit typed members and bounded pointee
ranges. Emit u8/u16/u32/u64, signed widths, raw binary32 and Q32 words in LE;
preserve padding-free state, slot order, ring cursor and sample ordering.
Normalize only location pointers (to validated region/asset/offset IDs) and
reviewed nonsemantic diagnostics; never mask semantic mismatches.

| Domain | Source anchors | Required persistent fields and backing stores |
|---|---|---|
| Bass A/B | original_bass[2], lane-owned S1 compact/wide runtime and both workspaces | Both selected identity/patch and pending changes; all voice slots/gates/note/velocity/owner/envelope/filter/osc/FM/RNG/FM modulation, active/released lists; input bends/mod/sustain/glide/mono, controls and targets, LFO/phase, allocator and deferred note/rec state. Include any workspace data read in later callbacks; distinguish ephemeral scratch. |
| S1 effects and alternative lane | lane Delay/Room state, compact FX/Chicago banks and owners | Exact mode/ram ownership, delay feedback/filter/interpolation and write heads, Room damp/allpass/feedback and complete rings, phaser/filter histories and all live synth/Chicago transient and active oscillators. Bind resource layout and valid counts independently. |
| Drums | d808, d909, drum808_quiet and room/send state | Every track's voice/params/envelopes/filter/phase/pan/send glide, hp histories, deterministic noise/RNG/history, sampler/ADPCM cursor/nibble/predictor, pending choke/triggers and all mutable backing. Bind static sample/ROM digest; do not copy addresses. |
| BREAK | brk, brk_applied, brk_down, brk_midi_events and count | Active loop/slice and source ownership, all playback/decoder/trigger/retrigger/rate/phase/filter state, warp and stretch histories, scratch if persistent, queued MIDI with cursors and source generation, wheels/held gates. |
| Sequencer and ARP | seq, mot, SINK and engine_arp.inc | Track/program/pattern/song position, phase/substep/tempo, gates/due transitions, stop/start/clock and quantization, probability RNG, condition counters, motion lanes and pending assignments, per-lane adopted/pending ARP settings and clock/steps, held MIDI/physical note ownership and unread command FIFOs. |
| Signal chain | fx, mst, mix_glide, bfx_st, bfx_send_st, bfx_flt_st, bfx_stut_hub | Engine/external mixes, sends, gains/glides, param/latch/automation and master topology, all effect delay lines and pointers/cursors, compressors/limiter/headroom/filter histories and future-readable dither state, guard policy/activation evidence separate from quality state. |
| External state | persisted runtime/preset and project backing | Pin immutable source and full fixture NOR hash; separately attest zero NOR writes. Include boot-selected initial banks, routing/clock domains, persistent UAC/MIDI queue state if exercised. |

Schema-dependent capture may also include phase-bound checkpoints plus terminal
completed callback, not arbitrary wall-time shot-end RAM. Clock/CPU counters
are chronology evidence, not DSP parity state. A hash must bind a complete,
non-vacuous typed stream; this draft validates provenance shape but does not
implement a projector or authenticate fabricated receipts.

Run synthetic checker tests: `python3 -B -m unittest -v`.
