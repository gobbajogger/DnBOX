# Stable release cost in authored dual #900

Diagnostic evidence only. The 10.809 ms, zero-overrun, zero-guard
release bar and unchanged sound are not met. No Nightly or production
default changes.

On the Room + grouped-noise Pro image, the heaviest completed authored
dual #900 callback is 13.639 ms. The exact tape played both authored
ARPs with six active pitches each, both drum kits and all five BREAK
loops. The matched callback's spans are 20, 236 and 256 frames. Both
same-image passive observers reproduce PCM, DMA, RAM and virtual NOR
byte for byte. The instruction attribution identifies about 705 µs per
core inside `voice_generic_env_slow`; 2,952 executions per core all use
the settled-release branch. The held-envelope and generic fallback
branches execute zero times in this measured callback. This does not
imply that release is slow at every point or that 705 µs is recoverable
wall time.

Try the settled-release branch before the held branch without changing
either recurrence, layout, or conditions. Pro with Room + grouped
noise still fits: 84 B app flash, 51,196 B permanent code, 84,816 B
lease-backed code, 688 B above the pool reserve, no audio queue and
6,992 checked relative transfers. Exact bulk-bank PCM and typed state
match across 906 programs and all 13 directed routes.

| Pro short case | Baseline peak ms / XRUN / DMA fail | Release first |
| --- | ---: | ---: |
| Dual #900 authored ARP | 13.639 / 161 / 321 | 13.605 / 160 / 319 |
| #657 + #900 | 12.884 / 154 / 306 | 12.879 / 153 / 305 |
| #827 + Chicago | 10.141 / 0 / 0 | 10.145 / 0 / 0 |

Clean PCM remains byte-identical and its 671 refills had no guard
activations. Both dual workloads still activate the guard. Peak gains
are modest, not state or throughput qualification.

Separately, explicitly wet #627 + Chicago on the unmodified Room +
noise build, using the exact wet fixture, peaks 10.829/10.831 ms
(Pro/Elite), zero underruns and 0/671 independently failed refills
per model, but the guard still activates. This is slower than the
retained packed build on the same fixture (10.709/10.698 ms). It is
not the factory Delay-off test or evidence for a universal improvement.
Current cross-model PCM matches, not the guarded earlier image.

The distinct early-oscillator-weight trial preserves the exact two
rounded oscillator terms to shorten register lifetimes, and matches
906 plus 13 host tapes. It exceeds permanent code RAM by 16 B on the
Room + noise build, so no native timing is claimed.

## Exact span-admitted release drives

Cache the original release drive per owner span only when both envelopes
are already in release, previous gates are bit-equal to the current
zero gate and the two sustain values are exact fixed points. The hot
update uses the original separately rounded drive plus pole times
envelope; it does not substitute zero, use a fused multiply-add or
change a time constant. The past gates already have the bits the scalar
path would store. Unadmitted voices retain the scalar route. Host
comparison matched 906 entries and 13 directed scenes, with 24,541
bank and 1,041 directed admission events.

With Room + noise it does not fit: 104 app flash bytes beyond the
limit, and the protected permanent region also overflows. Nothing
was shortened to force it to link. Isolated over the earlier packed
profile (Room/noise batching off) it fits Pro with 116 B of app flash,
51,152 B permanent code, 84,816 B lease-backed, 6,987 decoded relative
transfers and the same 688 B reserve margin and no queue. Only compare
that ELF against the exact earlier packed comparator.

| Pro short case | Older packed baseline | With cached release drive |
| --- | ---: | ---: |
| Dual #900 authored ARP | 13.749 ms / 164 XRUN / 327 bad | 13.326 / 165 / 329 |
| #657 + #900 | 12.984 ms / 163 XRUN / 323 bad | 13.074 / 169 / 337 |
| #827 + Chicago | 10.290 ms / 0 XRUN / 0 bad | 10.302 / 0 / 0 |

The sharp peak reduction on dual #900 does **not** reduce XRUNs, and
#657 + #900 regresses. This is not an adopted build. A fresh clean
reference replay verifies byte-identical DAC and no guard/failed DMA
after the first replay could not finish writing its virtual flash
receipt. No quality or deadline gates are relaxed.

A passive rerun of the standalone image matches all four of its own
raw captures. In the wall-clock window chosen from the newer image's
peak, standalone happens to be in the held fast path: neither its
settled-release fast branch nor its slow release helper runs. That
window supplies no native admission or causal timing proof for the
standalone candidate. Its peak and failure metrics above come from
the full independent short tape, not from substituting that window
for a matched callback.
