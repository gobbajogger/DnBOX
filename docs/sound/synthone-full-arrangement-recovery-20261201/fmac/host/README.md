# Generic voice multiply–accumulate candidate

Host equivalence passed for private candidate s1c.c SHA-256 6e10c78c67aa9cd976058e4a3204114922730c97f979e223f98d2851869ae275 on phase-floor source 271f496044bbb7162da0dc0b20111c51a4375a7c. The single-file patch SHA-256 is 94871772c974e683d7ca45dff40bb241bc09a271bde9440d2eee8ef24d9e3f7f. The only production changes are inside the voice kernel. The R3 listing used for source attribution is recovery-runtime/phase-floor-native/recovery-phase-floor-elite/voice_run_generic.function.txt.

| Selected operation | Baseline R3 arithmetic PC(s) | Generic calls in host corpus |
|---|---|---:|
| Held filter envelope adds its previous value scaled by the pole | 02007af2 and 02007af6 | 73,136 |
| FM numerator adds mod times modulation index | 02007880 and 02007884 | 50,647 |
| Mix carrier amplitude into voice | 020078e2 and 020078e6 | 70,673 |
| Add noise after the noise-volume multiplication, scaled by the live LFO | 0200795c and 02007960 | 59,402 |
| First and second bandpass feedback subtractions, then bandpass output subtraction | 02007a58 through 02007a74 | 27,341 each |

The target substitutions use existing fm_mac_add/sub. For bandpass the operations remain two successive subtractions before state stores. The output forms the first numerator multiplication before subtracting the second product. The noise expression keeps its original noise-volume multiplication before the LFO. Filter/volume branches, LFO and RNG advancement, sample cadence, FM state updates, and rounding of each retained intermediate stay in their original positions. Existing prepared-path helpers are shared where expressions coincide. The ladder and sine interpolation already use multiply–accumulate opcodes; no savings were counted for them.

The host oracle was written and run before applying the candidate. Fusing the rounding gives 0x337ffffe rather than zero for its first cancellation example. Using the real helpers passed 511,666 comparisons under contraction-disabled compiler flags. That total includes 9,740 NaN-class checks; the finite and zero results use raw-word checks. Host C does not give a language-level NaN payload guarantee.

Reference, candidate and independently counted candidate produced identical 9,116,528-byte PCM/engine/arena/worker traces, SHA-256 1b8ca50b6249ff67c7ff9a7d9735aeb53038b0223f7bb9198ceba4bc9ba0b663. This includes 906 factory programs plus INIT at 17 frames each, two-owner directed events, full/partial/failed/declined workers, envelope attack–decay–release, live delay retime and output aliases. Source-only counters restricted to generic calls verified all seven sites above. A mutant fusing only those generic operations first diverged at byte offset 23,544. The verified compiler commands, DSP definitions from both actual target translation units, reference and candidate source hashes and trace identities are in receipt.json (SHA-256 5c9df937417aeb225ef86fbce01e8c09782d1f64e015e191c7671b2f6bdddf84).

The strict PI32 model implements separate multiply and add/subtract roundings. The existing production DNBOX_DIAG_FMAC flag controls use of the target opcode. Actual hardware rounding on both physical models remains unverified per fm_mac.h. The seven static instruction-pair substitutions correspond to 28 bytes before register allocation, LTO and alignment; the subsequent target builds show no net image or generic-body size saving.

## Subsequent native verification

Both Elite and Pro fit and pass complete copied-code/idle audits with 7086 decoded transfers. They retain 124/132 bytes of XIP headroom, 50432 bytes permanent code, the full 158400-byte mixer delay ring and 688 bytes of pool margin. The generic body/frame remain 2696/92 bytes. Its native MAC count grows from 15 to 22; changed register allocation and block order absorb the nominal instruction-byte saving. Comparing all 2301 matching sized text regions finds changed bytes only in the generic body and no region-size changes. The fit/code receipt is `../recovery-runtime/fmac-native/fit-code-stack-summary.json`, SHA-256 `09779ab35f12f58a6b817a96fa4e0c364fb8417b80ec6f18b70dfc380dae44eb`.

The linked Elite proof compares 22 paired scenarios and 435600 semantic bytes exactly against phase-floor. Fourteen public-engine cases cover both owners and publication/recovery modes; eight directed groups call the real generic voice body. All 390 traced results at the seven native sites match independent two-round binary32 arithmetic. Twenty-four distinguish that result from fused arithmetic, including twelve bandpass cancellations producing positive zero in the result register and persistent state. Negative-zero returns pass. The successful receipt is `native-probe/run02/receipt.json`, SHA-256 `003f1b30d25902596b6385134f3e5b419ce4da805f6df3e8ed00ddcdb9cec018`. Run01 stopped on a Python parser variable-name collision; run02 renames that variable without changing cases, inputs or assertions. The first driver and failure log remain preserved.

Full-arrangement timing is measured separately. No zero-dropout, unguarded full-tail or physical-device qualification follows from these bounded semantic checks.

The initial instrumented run counted source sites in both dispatch modes. The final run limits instrumentation and the fused negative control to generic dispatch; site totals and first mismatch are identical. The first receipt and instrumentation are retained in initial-instrumentation/.
