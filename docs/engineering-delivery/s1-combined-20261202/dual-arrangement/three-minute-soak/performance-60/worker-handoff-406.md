# Second matched late-tail example on the same Pro minute

Clean e405/callback 377: 256+256, 11.349 ms, 4096/4096 bytes.
Partial e406/callback 378: 188+68+256, 12.057 ms, 2048/4096 bytes.
The tail began 91 µs before the missed deadline rather than 801 µs
before the clean one. The final FX transaction itself stayed near
0.5 ms. Trace and MIDI match the unprofiled minute through e408.

Unlike e340, the largest stage increase before the tail in e406 was
approximately 401 µs in stage 0→1 (up through 909 completion). The 808
and Bass B stage completion intervals were nearly flat. Treat the extra
split and late tail as a repeated pattern, not a single exclusive DSP
culprit. The first replay matched the audio prefix but ran out of disk
on virtual NOR export; a new replay with space had no extra stderr,
unchanged virtual NOR and exactly reproduced the diagnostic data.
No firmware change or speedup is claimed.
