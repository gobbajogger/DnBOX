# Pro authored 808 peer-prefix diagnostic

Same 60-second #35/#38 Pro authored ARP tape with full arrangement and unchanged guest content. Baseline vs native diagnostic mode 3:

| Measure | Baseline | Peer-prefix v3 |
|---|---:|---:|
| Peak render | 12.525 ms | 12.695 ms |
| Independent missed refills | 1,040 / 5,170 | 644 / 5,170 |
| Firmware XRUNs | 523 | 325 |
| Guard | 1 | 1 |
| Four 15 s windows | 272, 276, 256, 236 | 147, 183, 142, 172 |

No pass: peak worsens 170 µs, is 1.886 ms over the 10.809 ms bar, and both independent misses and guard remain. The active edge sets contain 828 recovered and 432 newly failing indices (DMA arm differs by 591 emulator ticks). This is not a musical-frame match or an explanation of the new failures.

The bounded diagnostic preserves the natural worker assignment and, only for 256-frame 909/808/B jobs with both low and middle tom active, places the ordered 808 kick/snare/low-tom prefix on core 0 while core 1 handles 909. Native execution checked by prefix timer; no forced mask or mode-2 Early B/BREAK route. Host oracle: 23,280 blocks and 2,598,022 frames matched all four buses and 3,652 bytes of 808 state. Reversed addition order was rejected. This does not prove native mix parity or residual-worker failure recovery. Native build left 568 B app flash and 688 B above pool reserve. One-minute replay performed no guest flash writes.

Baseline report SHA-256: `3fe2f0bdc6c79dc8a2386d5430744006e6f18c8bef242f4fb7a142c4ccbcf94e`.
Candidate report: `1403fda725d91bcce0dc8b5c3f97607e0a8fb05edbbedccc38ade905d57880b3`.
Candidate DMA: `b71cca085e361ca520956bc07d1736ca13f39e9857b794c6182e8c6a2bd31cf9`.
Candidate RAM: `933518c8c1ff3bef492ae18163c0f974f7c6b252c21f7dbd45a124b6a288f2d7`.
Candidate ELF: `00ff181ae56c984bf20141dccb0cfacbc2a1988887d88b719a217bc3dda27ca2`.
Candidate package: `676a4510b395d6210a50547eb88df7de29513f22b7ff4b62f44511def9740bfc`.
Candidate NOR: `2fac0b8dc0fa6af39a817791e7f6da7ba66a7dda97da6e385253a5391e223378`.

Next: identify equivalent musical frames for a recovered and a newly missed refill. Charge work and waits on both cores so a narrower predicate is justified, then test on held and authored unlike-preset workloads before any acceptance. Do not combine with the release cache before isolating the regression.

Exact unapplied diagnostic patch (SHA-256 `51ec98a9386c1609b9fd8680cd808bd9849893b3387dca02d9a88b91bb53cb93`):

```diff
--- a/firmware/src/app/engine.c
+++ b/firmware/src/app/engine.c
@@ -2685,6 +2685,9 @@
  * metals' voices on core 0 in parallel, mid lanes and metal mix after the body
  * is visible. No added audio latency; the sums are the same bits. */
 static uint8_t eng_808_split;
+#if DNBOX_DIAG_808_PEER_PREFIX && DNBOX_DIAG_PRENOTE_TOMS
+static uint32_t eng_808_peer_ticks;
+#endif
 static volatile uint8_t eng_808_body;                  /* 1: BD+SD is in left808/right808 */
 #if DNBOX_DIAG_BUSY_808_TOMS
 #if !DNBOX_DIAG_PRENOTE_TOMS || !X0X_S1C || !X0X_ARP_ENGINE
@@ -2791,10 +2794,13 @@
     uint32_t offset = (arg >> 20) & 0xFFu;
     uint32_t lanes = D8_LANES_BODY;
 #if DNBOX_DIAG_PRENOTE_TOMS
-    if (eng_808_split == 2u)
+    if (eng_808_split >= 2u)
         lanes = eng_808_reverse_prefix;
 #endif
     float *left808 = t0 + offset, *right808 = tr + offset;
+#if DNBOX_DIAG_808_PEER_PREFIX && DNBOX_DIAG_PRENOTE_TOMS
+    const uint32_t peer_start = eng_808_split == 3u ? plat_ticks24() : 0u;
+#endif
 #ifdef ENG_808_PREFIX_PLAN
     uint32_t tk = plat_ticks24();
 #endif
@@ -2811,6 +2817,10 @@
         eng_808_pre_cost = c > e ? c : e - ((e - c) >> 4);
     }
 #endif
+ #if DNBOX_DIAG_808_PEER_PREFIX && DNBOX_DIAG_PRENOTE_TOMS
+    if (eng_808_split == 3u)
+        eng_808_peer_ticks = plat_ticks24() - peer_start;
+ #endif
     eng_sync();
     eng_808_body = 1;
     eng_sync();
@@ -3197,11 +3207,20 @@
         eng_stage = 1;
     } else if (j == JB_808) {
         PROF_T(p8);
-        d808_was_active = (uint8_t)(eng_808_split == 2u || drum808_active(&d808));
+        d808_was_active = (uint8_t)(eng_808_split >= 2u || drum808_active(&d808));
         if (d808_was_active) {                            /* silent, it does nothing (and is not mixed) */
-            if (eng_808_split == 2u) {
+            if (eng_808_split >= 2u) {
                 /* Core 0 owns the body while core 1 renders the 909. Do not
                  * touch any 808 state until core 0 has published the prefix. */
+#if DNBOX_DIAG_808_PEER_PREFIX && DNBOX_DIAG_PRENOTE_TOMS
+                if (eng_808_split == 3u) {
+                    const uint32_t t_body = plat_ticks24();
+                    if (body_wait(core)) return 0;
+                    wt = plat_ticks24() - t_body;
+                    /* Keep the planner trained on the same unsplit 808 cost. */
+                    tk -= eng_808_peer_ticks;
+                } else
+#endif
                 if (body_wait(core))
                     return 0;
 #if DNBOX_DIAG_PRENOTE_TOMS
@@ -3239,7 +3258,7 @@
         w0 = plat_ticks24();
         if (stage_wait(1, core))
             return 0;
-        wt = plat_ticks24() - w0;
+        wt += plat_ticks24() - w0;
         mix_808(left808, right808, n, solo_parts);
         if (!core)
             PROF_ADD(PR_808, p8);
@@ -3657,6 +3676,15 @@
         eng_808_reverse_prefix = D8_LANES_BODY | (((1u << DNBOX_DIAG_BUSY_808_TOMS) - 1u) << 2);
 #endif
 #endif
+#if DNBOX_DIAG_808_PEER_PREFIX && DNBOX_DIAG_PRENOTE_TOMS && !defined(X0X_HOST)
+    /* Diagnostic only. Do not select or force another worker plan; do not
+     * trigger mode 2's early Bass B, Chicago, or BREAK behavior. */
+    if (m == ((1u << JB_909) | (1u << JB_808) | (1u << JB_B)) &&
+        n == 256u && d808.tom[0].active && d808.tom[1].active) {
+        eng_808_reverse_prefix = D8_LANES_BODY | (1u << 2);
+        eng_808_split = 3u;
+    }
+#endif
     eng_808_body = (uint8_t)!eng_808_split;
 #if ENG_PEER_CHICAGO
     /* early_chicago_path excludes pending effects and active transitions.
@@ -3713,6 +3741,10 @@
         eng_peer_chicago = 0;
 #endif
     }
+#if DNBOX_DIAG_808_PEER_PREFIX && DNBOX_DIAG_PRENOTE_TOMS
+    if (eng_808_split == 3u)
+        d808_body_run();
+#endif
     if (eng_808_split == 2u) {
 #if DNBOX_DIAG_PRENOTE_TOMS
         if (eng_808_reverse_prefix != D8_LANES_BODY)
```
