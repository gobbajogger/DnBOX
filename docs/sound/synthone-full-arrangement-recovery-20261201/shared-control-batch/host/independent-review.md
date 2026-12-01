# Independent review of combined generic batching

**GO for matched native numerical parity, followed by strict timing if exact.** Reviewed frozen c2e1516b against guarded source 682c09fa. The five batch hunks preserve the shared control declaration, placement guard and prepared postlude. No semantic blocker found.

| Caller | Behavior checked against the original loop |
|---|---|
| Scalar/mono | The scalar flag bypasses the helper’s stage/root tests and returns the raw leaf result. Identity includes negative zero. Existing caller admission remains in force. |
| Serial poly | The caller passes its current sum, including a prefilled lower contribution, as the fifth argument. The helper visits ascending voice indices and performs one addition per accepted voice. Stage zero and exactly root −1 are filtered. A negative stage or root −2 retains its original meaning. An empty range returns the incoming sum. |
| Lower prefill | Starts at voice zero with the original positive-zero accumulator, ends before SPLIT_START, checks stage alone and leaves root alone. Its saved lower sum and RNG progression precede fallback exactly as before. |
| Committed upper worker | Uses the private engine copy starting at SPLIT_START and a tile-local term-row pointer. Terms index from zero relative to that upper range. Active slots receive raw values, inactive slots retain their prior bytes. |
| Interrupted worker | The original release, ready and post-state copy sequence is untouched. While lower terms remain valid, serial fallback starts at SPLIT_START with the saved sum; after lower prefill expires it starts at zero. Prepared dispatch and planned serial precedence are preserved. |

Host receipt b7494f13 records 90 ranges and 10297912 equal full-trace bytes. Both native build receipts report passing audits and 332/340 flash bytes free (Elite/Pro); extraction shows one 1620-byte generic kernel and one 1288-byte shared control helper. Those results establish image fit. The material remaining numerical gate is the PI32 five-argument entry, particularly a nonzero fifth float and raw signed-zero return, alongside actual worker slot/prefix recovery and control parity. Strict timing must use the retained FMAC comparison. No build, test, guest or production edit was performed for this review.
