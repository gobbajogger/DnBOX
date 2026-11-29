# Exact 909 cymbal-prefix cache trials
Apply only one of prefix-cache-{matched,fast}.patch against pinned current source in inputs.sha256. No release.
- At boot, predecode 4096 HH samples shared by both hats, 1024 crash and 1024 ride. 18432 B pool for PCM plus IMA index; 4 B readiness BSS.
- Simple: jump to exact cached decoder state; stock decode past prefix.
- Fast: direct adjacent reads for spans bounded entirely in the prefix; commit decoder state at end. Stock mixed-boundary fallback.
- Host GCC O0/O2 actual differential has 23280 blocks per level, all four PCM buses and 7648 B state exact, including changing shape/pan/sends/pitch and reset; run sh run-matched.sh or sh run-fast.sh.
- JieLi object .text.d9_render original 0x18b8, simple 0x1976 (+190 B), fast 0x1c58 (+928 B). Pool 0x4800. No native heavy timing here.
- Fast isolated host dense 13,499 to 10,180 ns/block median, tails 13,237 to 10,988. This is not loaded native or whole-firmware timing.
