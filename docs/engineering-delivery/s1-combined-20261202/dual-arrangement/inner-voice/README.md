# Narrow inner work: proof and negative controls

**Band-pass control coefficient reuse.** #867's bandpass has LRES=0
in the pinned native peak, while #900 has LRES=2 and may not reuse the
coefficients. After the original first control tick of an exact
stable-resonance span, keep each voice's own a1 and a5; k4 still follows
the live cutoff and every other path retains its earlier math.
Test patch is opt-in `-DDNBOX_DIAG_S1_BP_STABLE_COEFF=1` on attacksub
and uses bit 30, so it must not be combined with the rejected partial
pitch patch using the same scratch flag. Use the warm snapshot
extractor from ../generic-tile to reproduce the host inputs.
All 906/13 PCM/state checks matched. The native warm host test admitted
#867 spans (36 directed) and did not admit the unedited dynamic
#900. Pro native full #867+#900: 13.376 → 13.442 ms, still 176 firmware
XRUNs, 352 independent failed DMA edges and one guard. Same paired DAC,
no NOR changes, 580 B XIP free and 688 B reserve margin. Reject rather
than promote purely from a lower operation count.

**Tile-wide PolyBLEP proof, host only.** Exact original oscillator
output and phase were compared with the unchanged plain shape when
the entire tile is proven outside all relevant forbidden arcs.
For step <= 2^28 and 1 <= n <= 7, existing radius is r=step+1024,
distance d=(n-1)*step. With unsigned u=phase+r-center, require
u>2r and d<=UINT32_MAX-u. Kind 0 uses doubled phase/radius/distance
to match the existing half-period gate. Other shapes test their
existing appropriate centers; unproven intervals use scalar. One
million trials per run yielded 597,567 admitted tiles and 2,272,479
bit-identical frames including near-edge geometries, fractions 0/1 and
negative zero. No native implementation or measured speedup. Native
#867 already uses BLE disabled, so this cannot fix that whole pair.
