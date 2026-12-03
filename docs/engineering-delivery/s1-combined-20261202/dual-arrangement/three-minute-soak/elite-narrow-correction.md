# Elite #827/#627: narrow square-to-pulse correction

Same one-minute fixture: six sounding roots on each Synth One lane with both delay and room, full kits, five BREAK loops, same MIDI tape and preset/sample regions. Independent DMA recount and RAM hashes match the scorer. The new variant starts from baseline, **not** from duplicate guard elision.

| Metric | Baseline | Narrow + XIP outlined correction |
|---|---:|---:|
| Peak | 12.920 ms | 12.835 ms |
| Active misses / 5170 | 4588 | 4490 |
| XRUNs | 2301 | 2258 |
| Guard | 1 | 1 |
| Active misses per 15-second window | 1165 / 1134 / 1124 / 1165 | 1165 / 1124 / 1104 / 1097 |

**Small measured aggregate improvement, still 2.026 ms and 4490 missed refills from target.** The DMA arm moved by −8147 ticks (~2.83µs). This measures the complete variant, not the standalone arithmetic saving or paired edge recovery; moving the outlined general correction to XIP and native layout changes are confounders. Compare an XIP-placement-only control if isolating the path. Do not select or publish based on this alone.

Exact one-edge arithmetic proof + 3,147,020 targeted float/phase cases, and all-906/directed-live host hashes match original. Several alternatives overflowed the fast island while retaining the fixed delay ring, so none ran. This one moves the outlined correction (not the whole voice loop) to XIP and uses audited absolute calls from both copied sites. 368 B XIP free; 688 B memory pool margin unchanged. No added latency, preset substitution, guard change, or flash writes.

**Prior failed variant diagnosis:** At e329 the guard-only probe's identical 256/238/18 render span sequence took 11.614→11.636 ms. Its two longest bass A portions each took about 15–16 µs longer; mixer/worker context was already parallel. Both reproduced their own exact prefix through e331. Do not attribute all 44 long-run misses to one branch.

ELF `289c45ed1ffa47897da438e41dd2de8f3ccf8ac2acf8dd34f1f25af4e2e35795`; NOR `471946e183b71b9efed08af3bd1614a94c47d3ab841b234020031735f86593d4`; DMA `9d3317f453c3a1a545c5adb8f4fe3ee2242f82e610a12c77e088d2f81a644a`; report `8e1620b0867e195b06e6adc029c73acc2b9f49d3a4d46a782bf780bf70c08752`.

Next: add current authored ARP and clustered onset timing coverage. Diagnose the long shared voice spans and the other worker's actual wait, rather than forcing an affinity map that is already active. Full Elite/Pro suite remains open.

## Diagnostic source delta (not applied)

```diff
--- a/firmware/src/dsp/s1c/s1c.c
+++ b/firmware/src/dsp/s1c/s1c.c
@@ -389,7 +389,7 @@
 #define shape_kind0(f,t,dt,q) shape_kind0_opt((f),(t),(dt),(q),0)
 #endif
 /* Both band-limited shapes of a morph in one call. */
-static S1_GENERIC_CODE(shape) float shape_morph(int k, float f, float t, float dt)
+static __attribute__((noinline, minsize)) float shape_morph(int k, float f, float t, float dt)
 {
 #if DNBOX_DIAG_S1_BLEP_KIND0
 #if !DNBOX_DIAG_S1_DIRECT_KIND0
@@ -410,6 +410,27 @@
         return shape_morph_plain(k, f, t);
     }
 #endif
+    /* Q32 phase conversion gives [0,1]. For nonnegative dt <= 1/32,
+     * each partition excludes the other two edges by at least 1/16
+     * before the rounded shifted phases, where BLEP is literal +0. */
+    if (k == 1 && f > 0.0f && f <= 1.0f &&
+        ((s1c_fb){.f = dt}).u <= UINT32_C(0x3d000000)) {
+        const uint32_t phase_bits = ((s1c_fb){.f = t}).u;
+        const unsigned edge = phase_bits - UINT32_C(0x3d800000) <= UINT32_C(0x01c00000)
+            ? 1u + (phase_bits >= UINT32_C(0x3ea00000)) : 0u;
+        float u = t;
+        if (edge) {
+            u = t + 1.0f - (edge == 1u ? 0.125f : 0.5f);
+            if (u >= 1.0f) u -= 1.0f;
+        }
+        const float q = blep(u, dt), b = edge ? 0.0f : q;
+        float y = t < 0.5f ? -1.0f : 1.0f;
+        float z = t < 0.125f ? -1.0f : 1.0f;
+        y += (edge == 2u ? q : 0.0f) - b;
+        z += (edge == 1u ? q : 0.0f) - b;
+        y += f * (z - y);
+        return y;
+    }
     float b = blep(t, dt);
     if (k == 2) {
         /* Pulse and saw use the same phase-edge correction. Keep the morph
@@ -554,7 +575,7 @@
             y = shape_morph_plain(k, f, t);
         } else
 #endif
-            y = shape_morph(k, f, t, dt);
+            y = FM1_XIP_ENTRY(shape_morph)(k, f, t, dt);
     }
     else
         y = shape_morph_plain(k, f, t);
```
