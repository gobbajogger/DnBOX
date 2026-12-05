# Pro authored #35/#38: release-cache candidate saves refills in all four windows

Exact same pinned one-minute MIDI tape, project, banks, sources and guest load checks as the [authored baseline](pro-35-38-authored-one-minute.md). This variant caches the two release drives only when both envelopes are already released and both smoothed sustain values are bit-stable. It reuses the existing held cache route with a distinct tag, preserves both previous-gate writes and does not fuse the release multiply/add. The unfitted first variant was not run. Moving the rarely executed full fallback to flash made the Pro image fit; the copied-code call was verified to load absolute address `0x02067126` and call through `r2`.

| Pro #35/#38 | Baseline | Cache + fallback placement |
|---|---:|---:|
| Peak render | 12.525 ms | 12.494 ms |
| Active DMA misses | 1,040/5,170 | 858/5,170 |
| Firmware XRUNs | 523 | 436 |
| Guard events | 1 | 1 |
| Active window misses | 272 / 276 / 256 / 236 | 197 / 224 / 249 / 188 |

That is 182 fewer misses on this fixture, 17.5%, with all four time windows improving. The peak is still 1.685 ms above the bar. No publication or change to the acceptance conditions. Independent scorer checked complete trace, RAM digests, the exact tape and full arrangement; zero guest flash operations and empty stderr. DMA arm shifts about 12.46 µs, so do not equate exact edge ordinal differences with recovered audio. Whole-run PCM digests differ; the dropout run cannot establish native waveform equivalence. The host checks compared all 906 presets and 13 directed routes with matching PCM and canonical typed DSP state; only the intentionally changed span-cache fields were normalized. The small arithmetic oracle verified 87,808 cases and rejected the naive no-store/multiply-only change. Code space remains 632 B and the unchanged RAM pool reserve margin is 688 B, no queue.

Because this image includes both the cache and moved fallback, a separate placement-only control is building; do not attribute all 182 refills to the cache until that control and unlike-preset/Elite checks are complete. A separate exact stage-window attribution of the late 808 path is also in flight. Keeping both strands separate avoids assuming additive gains.

- Candidate ELF: `9cd21aee96459c68a68d416863da383fbceb3e3885bfc9d83e0006debeb0b959`
- Package: `abf06259383de61bf068eb44202aacc2d0d60b546ec360f511d48ed3f3f0df31`
- Virtual NOR: `f1e96eb468ed06343cac151fff1a89b2cb8dc2daddb3d2b2dc5e9bc425b6b039`
- Report: `b46aa7d044c7a21e66e5659c724b31844c66fc9fe259e45b70fd4a88c2b8379f`
- DMA: `18cc5f1932b01c18f8debf5cbd9d28aeec7d405fc2133b577b49cdc8a7b1e2ad`
- RAM: `71ec0078f8cd661093e03902962ef27146b0785b77a3a361b9940531d31c02ea`

Exact diagnostic patch (not applied to production):
```diff
--- a/firmware/src/dsp/s1c/s1c.c
+++ b/firmware/src/dsp/s1c/s1c.c
@@ -1054,6 +1054,16 @@
     e->prev = gate;
     return e->y = (1.0f - e->a) * (gate * sustain) + e->a * e->y;
 }
+static __attribute__((noinline,minsize)) void voice_generic_env_edge_xip(s1c *s, s1c_voice *v)
+{
+#if DNBOX_DIAG_STEADY_VOICE
+        float decay = clampf(P(AD) * VLFO10(LDEC), 0.005f, 2.0f);
+        v->amp = env_step(&v->ea, v->gate, P(AA), decay, P(AS), P(AR), s->sr);
+#else
+        v->amp = env_step(&v->ea, v->gate, P(AA), clampf(P(AD) * VLFO10(LDEC), 0.005f, 2.0f), P(AS), P(AR), s->sr);
+#endif
+        v->fenv = env_step(&v->ef, v->gate, P(FA), P(FD), P(FS), P(FR), s->sr);
+}
 static __attribute__((noinline)) S1_GENERIC_CODE(voice_generic_env_slow)
 void voice_generic_env_slow(s1c *s, s1c_voice *v)
 {
@@ -1088,13 +1098,7 @@
         v->fenv = voice_env_release(&v->ef, v->gate, P(FS));
 #endif
     } else {
-#if DNBOX_DIAG_STEADY_VOICE
-        float decay = clampf(P(AD) * (prepared ? 1.0f : VLFO10(LDEC)), 0.005f, 2.0f);
-        v->amp = env_step(&v->ea, v->gate, P(AA), decay, P(AS), P(AR), s->sr);
-#else
-        v->amp = env_step(&v->ea, v->gate, P(AA), clampf(P(AD) * VLFO10(LDEC), 0.005f, 2.0f), P(AS), P(AR), s->sr);
-#endif
-        v->fenv = env_step(&v->ef, v->gate, P(FA), P(FD), P(FS), P(FR), s->sr);
+        FM1_XIP_ENTRY(voice_generic_env_edge_xip)(s, v);
     }
 }
 #endif
@@ -1149,8 +1153,13 @@
     } else
 #endif
 #if S1_GENERIC_MORPH_CACHE
-    if (!prepared && (v->fold_stage & 0x7fu) == 3u) {
-        v->amp = v->ea.y = fm_mac_add(v->amp_drive, v->ea.a, v->ea.y);
+    if (!prepared && (v->fold_stage & 0x7bu) == 3u) {
+        if (v->fold_stage & 4u) {
+            v->ea.prev = v->ef.prev = v->gate;
+            v->amp = v->ea.y = v->amp_drive + v->ea.a * v->ea.y;
+        } else {
+            v->amp = v->ea.y = fm_mac_add(v->amp_drive, v->ea.a, v->ea.y);
+        }
         v->fenv = v->ef.y = v->filter_drive + v->ef.a * v->ef.y;
     } else
 #endif
@@ -3511,6 +3520,18 @@
 #endif
                 v->fold_stage = 3;
             }
+#if DNBOX_DIAG_S1_GENERIC_ENV_COLD && DNBOX_DIAG_PREPARED_LEAVES
+            else if (fixed_a && fixed_f && v->stage == 2 && v->gate == 0.0f &&
+                     v->ea.prev == 0.0f && v->ef.prev == 0.0f &&
+                     v->ea.mode == E_REL && v->ef.mode == E_REL) {
+                /* No gate or coefficient change during the generic span.
+                 * Cache the rounded target, including signed zero; retain
+                 * plain multiply/add and the reference prev/mirror stores. */
+                v->amp_drive = (1.0f - v->ea.a) * (v->gate * as);
+                v->filter_drive = (1.0f - v->ef.a) * (v->gate * fs);
+                v->fold_stage = 7;
+            }
+#endif
         }
         morph_cache_update(s, 0, P(I1));
         morph_cache_update(s, 1, P(I2));
```
