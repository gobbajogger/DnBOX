# Generic control outline: test-first proof plan

Base: frozen FMAC commit `e21542a9626c6d1c564fac52948190feb90ffe9d`, source `6e10c78c67aa9cd976058e4a3204114922730c97f979e223f98d2851869ae275`. No worker-batch or phaser-cache source is included.

## Native evidence and hypothesis

The retained Elite R3 generic body starts at `0x020070ca`, occupies `0xa88` = 2,696 bytes, saves `{rets,r15-r4}` (52 bytes) and reserves another 40 bytes: a 92-byte frame. The Pro extraction reports the same stack operations. It retains stack locations through offset 36; several pointer values and control temporaries are spilled around the control-update region. The existing prepared control helper is `0x2d6` = 726 bytes. These facts justify trying separate register allocation for generic control-only work; they do not predict savings.

Add one noinline generic-island helper calling the unchanged always-inline `voice_update_controls(s,v,0,mono,ft)`. Use it only under the existing OUTLINE_KR and STEADY guards, at the original generic expired-countdown branch. Keep the original early `mono` and `ft` captures and pass those values. Prepared helper, countdown/decrement/cadence, envelope-before-control ordering and all control state writes stay unchanged. The generic scalar kernel is not duplicated.

The helper may shrink the per-sample frame or instead increase text/call overhead and worst-case nested stack. Native size/frame/closure and timing are mandatory later gates. Host call counts cannot establish native savings.

## Tests written before the source edit

1. Instrument the real existing `voice_update_controls` scope in private test copies, only for generic mode. Record voice index, countdown at entry, captured mono/filter values and the already advanced filter envelope. Neither production source receives counters.
2. Verify a held countdown causes no control-scope entry; an expired countdown causes exactly one. For nine ordered frames starting at `[1,2,8,0,-2,7]`, literal expected per-voice counts are `[2,1,1,2,2,1]`, with entry voice order `[0,3,4,1,5,2,0,3,4]` and countdown words `[0,-1,-3,0,0,0,0,0,0]`. Exercise both owners, captured mono true/false, and filter types 0,1,2,-1.
3. Before treating the schedule test as meaningful, run a private baseline mutant advancing the control threshold from zero to one. It must fail the literal schedule checks, while the unchanged baseline passes. Preserve that failure. This is a cadence negative control, not a claimed optimization cost witness.
4. Compare exact trace bytes for actual baseline/candidate controls, PCM, complete normalized engine state, arenas and worker checkpoints. Include the existing 906-factory+INIT smoke corpus, both owners, six voices, mixed envelopes, signed-zero scalar output, raw controls, negative/nonzero stages, inactive holes, both BLE modes, live retiming, output aliasing and all worker publication/fallback modes.
5. The helper receives the captured mono/ft values rather than reading them again. Check actual recorded values and all post-control state; no early invalid selector conversions or additional control updates are allowed.

The parent currently authorizes source/test preparation only. Do not compile or run until a serialized host grant. After host proof, native gates must show exactly one new helper in the permanent closure, no duplicated control body in the generic leaf, actual non-tick frame and combined tick-call stack, exact linked sound/state parity, both-model fit and matched strict arrangement results. Host scope counts must remain equal, not decrease.

Sharing generic and prepared control math through one runtime-mode helper is a separate alternative. It could remove duplicated source-derived code, but adds runtime branches to prepared work and changes prepared register allocation/cadence-sensitive helpers. It is deliberately excluded from this minimal experiment.
