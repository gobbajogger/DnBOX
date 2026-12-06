# In-callback scheduling and output: measured limits

These diagnostics use the same two archived unlike-preset Pro traces as the whole-refill oracle. They do not modify firmware. The newly certified quantity is an optimistic ceiling on peer time **between** producer submissions, not realized or guaranteed available time.

| Trace | Previous peer ACK to next C0 submission, upper bounds | Sum |
|---|---:|---:|
| #656+#627 e484 | 335.520 + 116.277 µs | 451.798 µs |
| #657+#900 half 348 | 295.629 + 118.905 µs | 414.534 µs |

For a clean peer ACK and succeeding leader publication, each bracket is latest publication minus earliest ACK. It assumes all peer service time is usable and zero switch overhead. On e484 only 18.539 µs is left after next-span initialization markers. The comparable marker is unavailable on the older trace. Moving before the previous FX ACK would overlap its live shared dry/send planes and require a different proved buffer and ownership design. This does not bound all possible architectures; it rejects using **these existing gaps alone** as a half-millisecond solution.

Separately, native archived charged-cost attribution on the causal master core gives at most 383.115 µs (Pro/Elite #657+#900) and 401.696 µs (Pro dense #656+#627) for master, final output and deliberately generous math helpers, including some costs not attributable to master. Common mixing adds about 206 µs; a half-millisecond gain would require removing over 80% of combined measured work. Detector state, gain ramps, lookahead and final samples must still update. The entire charged log helper body is only 17–20 µs. Do not count a drum lane's emit loop as final-output work.

```sh
python -B -m unittest -v
python -B gap_bound.py /path/to/e484/events.gz /path/to/half348/run.log.gz | cmp - gap-result.json
```

Eight offline tests passed and both JSON outputs reproduced exactly. No emulator rerun, hardware result or release qualification is claimed.
