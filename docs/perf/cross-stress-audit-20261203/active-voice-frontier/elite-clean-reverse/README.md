# Elite 24-second control and wet reverse pair

Same strict native Elite replay builds: tag33 versus tag33 plus outlined linear reverb. Both use the same loaded source project within each comparison, six held notes per active Synth One lane, unmodified virtual NOR, independent DMA scoring, and exact input/cadence parity.

- #827 + Chicago at +5 ms, 24 s: 10.273 → 10.126 ms, zero XRUNs, guard activations, and failed edges of 2,007 on both. Entire PCM compared byte by byte and identical.
- #827 + #627, wet reverse lane order, 8.5 s: 12.353 → 12.241 ms, 100 → 76 XRUNs, 199 → 148 failed edges of 669 (+64/-115 physical IDs). Both kits played all rows and five BREAKs loaded. Guard1 in each; no release qualification or audio parity demonstrated on this dropped run.
