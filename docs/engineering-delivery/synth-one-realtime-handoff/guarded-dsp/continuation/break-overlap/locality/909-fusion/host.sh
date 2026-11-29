set -eu
P=${DNBOX_SOURCE:?Set DNBOX_SOURCE to the pinned d0 source tree}; G=${DNBOX_GEN:?Set DNBOX_GEN to the generated header directory}
flags="-DX0X_HOST -DX0X_D9_IMA_PRECOMPUTE=1 -DDNBOX_DIAG_D9_FULL_MAC=1 -DDNBOX_DIAG_D9_STEADY_SYNTH=1 -DDNBOX_DIAG_D9_TOM_TRIPLE=1 -I$P/firmware/src/dsp -I$P/firmware/src -I$G -ffp-contract=off"
for o in 0 2; do
 cc -O$o $flags -c base.c -o b$o.o
 L=$(nm -g --defined-only b$o.o | awk '{print "-D" $3 "=ref_" $3}' | xargs)
 cc -O$o $flags $L -c base.c -o r$o.o
 cc -O$o $flags -c candidate.c -o t$o.o
 cc -O$o $flags test.c t$o.o r$o.o "$P/firmware/src/dsp/x0x_param.c" -lm -o p$o
 ./p$o
done
