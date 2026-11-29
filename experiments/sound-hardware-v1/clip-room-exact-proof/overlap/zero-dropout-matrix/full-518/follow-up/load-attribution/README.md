# Which active parts account for the full-mix load?

Same exact Dot Pro emulator, phase-cache candidate, source, boot companions,
project format, authored #518 settings, six USB notes, active Delay and Room,
both post-note drum kits. Starting from the full project's builder template,
set only the Chicago bass flags to G_REST and/or BREAK step mask to 0 as
indicated, then rerun using the parent scripts. These intentionally
different project digests are diagnostic ablations, never a release option.

| Included stages | Peak µs | Firmware xruns | Repeated PCM frames |
|---|---:|---:|---:|
| Full | 21,397 | 175 | 89,088 |
| BREAK step gates suppressed | 20,598 | 171 | 87,040 |
| Chicago notes removed | 18,515 | 168 | 85,504 |
| Both ablations | 17,770 | 164 | 83,456 |

The BREAK ablation keeps the 909FL sample loaded, and its sequencer still
reports generator events; terminal voice is off. The Chicago ablations
show zero Chicago control updates and no held Chicago note. All four retain
11 post-note hit rows per kit and nonzero Delay and Room states, with six
held Synth One voices. The gaps are not per-stage exclusive cycle costs:
controller timing/event boundaries and missed banks change. They do show
that neither Chicago nor audible BREAK is a prerequisite for heavy-load
failure. Even this reduced mix misses the 10,809 µs target by 6,961 µs.
The next significant gain needs the remaining Synth One plus kit workload,
not another Chicago-only or BREAK-only memory optimization.
