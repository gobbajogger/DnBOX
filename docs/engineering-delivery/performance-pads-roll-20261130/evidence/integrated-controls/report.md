# Focused integrated controls verification

Source snapshot: `/tmp/dnbox-pads-roll-20261130/integrated-controls`
Commit: `fdef56f1a4669f485af826413f26b44f168e3f0b`
Tree: `ffa6acd81caf371b56ebafb577fe52fe03280ab2`
Initial and final tracked/untracked status: clean.

Command (cwd source snapshot):

```sh
env PIANO_ROLL_MUTANTS=0 X0X_TEST_JOBS=2 bash tests/run_tests.sh ui-performance-controls ui-seq-piano-roll freeplay-rate-pads smk-wheel-mode pads-in-settings freeplay-live-keys seq-pad-led sound-input-hotfix perf-wheel-motion perf-wheel-noise
```

The requested runner exits 1: nine checks pass, one cannot initialize LeakSanitizer under ptrace. Original output is retained in suite.log and logs/sound-input-hotfix.log.

| Test | Outcome |
| --- | --- |
| ui-performance-controls | PASS 895 native checks |
| ui-seq-piano-roll | PASS 1303 base + 1470 tape checks, cached vs forced production framebuffers match, mutants disabled |
| freeplay-rate-pads | PASS all four DEV_WOBBLE/ARP_HOOKS configurations |
| smk-wheel-mode | PASS 96 scenario pairs, control/navigation audio and live-state comparison |
| pads-in-settings | PASS 7229 checks |
| freeplay-live-keys | PASS 18001 checks |
| seq-pad-led | PASS |
| sound-input-hotfix | LeakSanitizer environment failure; same failure on unchanged baseline. Candidate and baseline pass with leak detection disabled. |
| perf-wheel-motion | PASS 76 checks |
| perf-wheel-noise | PASS 91 checks |

## sound-input-hotfix comparison

Unchanged baseline e7333f30f62628a4b11488e4b177bc8be3321eef (tree da0f1d1c6f3539dd1db52e9aeb5e2a8a87141092) is a clean isolated shared clone. The standard script fails with the same LeakSanitizer fatal error reporting ptrace incompatibility; raw output: hotfix-baseline.log. No firmware assertion failure is reported in either standard run.

Diagnostic commands retain the same ASan/UBSan-compiled binaries and disable only the runtime leak detector:

```sh
# cwd: /tmp/dnbox-pads-roll-20261130/integrated-controls
env ASAN_OPTIONS=detect_leaks=0 build/sound-input-hotfix/test
# cwd: /tmp/dnbox-pads-roll-20261130/hotfix-baseline
env ASAN_OPTIONS=detect_leaks=0 /tmp/dnbox-pads-roll-20261130/evidence/integrated-controls/hotfix-baseline/test
```

Both diagnostic runs exit 0 and pass the physical Pattern-role, preset editing, automation preservation, and parked engine assertions. Raw outputs: sound-input-hotfix-no-leaks.log and hotfix-baseline-no-leaks.log. This does not claim the original sanitizer runner passed. No source edits were made.

Machine-readable commands/source records: run.json and hotfix-comparison.json. All ten test logs are retained in logs/.
