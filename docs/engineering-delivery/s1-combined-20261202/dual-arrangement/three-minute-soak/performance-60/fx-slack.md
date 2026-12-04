# The final FX worker is not enough on its own

Reconciled the worker publication and completion ticks with the four
existing callbacks on the pinned legacy-controller Pro one-minute
#867/#900 tape (mask 0x0A). This is an analysis of the archived strict
guest timeline, not a radio test or a new firmware execution.

| DMA edge | Actual render | Time to cut to reach 10.809 ms | Still over if final mailbox interval cost zero | Still over if all observed FX mailbox intervals cost zero |
| --- | ---: | ---: | ---: | ---: |
| 339 (full) | 11.161 ms | 352 µs | — | — |
| 340 (partial) | 12.144 ms | 1,335 µs | 839 µs | 362 µs |
| 405 (full) | 11.350 ms | 541 µs | 40 µs | — |
| 406 (partial) | 12.057 ms | 1,248 µs | 754 µs | 243 µs |

For each callback, match worker job publication to its completion, by
the actual function, callback and job IDs; confirm sample counts and
non-overlap between mailbox intervals. Compare the final observed
duration to the independent deadline-aligned summary. Then subtract
the entire interval(s) from the measured callback. This is generous:
window elapsed time includes overlapping master work. On e340 the
12-frame synchronous stretch is not an observed worker transaction
and is not removed. A dash means the arithmetic falls below the bar;
it is not a test pass.

The conclusion applies to accelerating the observed mailbox intervals
alone, with other stage timings fixed. It does not bound a new
scheduler that moves earlier 909/808/voice/prepare work, and it does
not support disabling effects. In particular, do not treat these
strongly coupled intervals as exclusive DSP cycles. The next candidate
must move or reduce upstream work while preserving each exact span's
mix/commit order, and must prove both unlike-preset orders under the
independent DMA gate. For sizing, the observed mixed 808-published
to Bass-A-published interval was 6.873 ms on e340 and 7.451 ms on
e406. If that interval alone supplied the savings while the FX
path stayed unchanged, it would need to shrink about 19.4% and
16.8%, respectively. This is a target for a combined change, not
an estimate of available synth speedup or a claim that the entire
interval belongs to one core.

Run `python3 -B fx_slack.py` and `python3 -B test_fx_slack.py` in this
directory. The four input files are the adjacent archived handoff
excerpts/summaries. No generated firmware or device changes.
