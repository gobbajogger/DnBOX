# What actually holds up Bass B on the #863/#637 pair

Two passive traces use the same Pro stock firmware, order-specific project and tape, and the same fully loaded pre-guard callback at musical frame 184320→184832. No planner, firmware or guest state was changed. The observer separately names the exact instructions surrounding the native render call, ordered mix wait, and mix entry. PCM and the raw DMA prefix match each unobserved run through the entire scope.

| Bass A/B | 256-frame span | B starts after A | B render finishes after A mix commits | B wait-enter → mix-enter (global guest time) |
|---|---:|---:|---:|---:|
| #863/#637 | 184320 | 765.501 µs | 955.180 µs | 0 µs between observable slice timestamps |
| #863/#637 | 184576 | 720.019 µs | 805.683 µs | 0 µs between observable slice timestamps |
| #637/#863 | 184320 | 779.270 µs | 289.323 µs | 0 µs between observable slice timestamps |
| #637/#863 | 184576 | 721.304 µs | 392.584 µs | 4.032 µs |

The split remains mask 10. C0 starts A as soon as its 909 job retires; C1 is finishing/rendering and committing its 808 before C1 starts B. The B wait makes essentially no difference to these four spans: A already committed before B finished rendering. C1 locations sharing a global timestamp can have short locally executed instructions; the trace does not claim zero instructions. The heavier #637 render is roughly 229 modeled µs more generic voice work and its cost follows the preset across cores. When it follows the 808, more of that work is exposed on the callback critical path. This rules out simply removing the B mix wait as a fix for this case; keep ordered mixing and test whether splitting or shrinking the preceding work actually starts B earlier without delaying A.

[Render and mix boundary receipt](bass-boundary-receipt.jsonl) · [Verification](score-bass-boundary.py)
