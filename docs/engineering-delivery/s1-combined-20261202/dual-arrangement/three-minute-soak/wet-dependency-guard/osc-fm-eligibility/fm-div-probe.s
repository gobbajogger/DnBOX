	.text
	.file	"fm-div-probe.c"
	.globl	variable
	.p2align	1
	.type	variable,@function
variable:                               ; @variable
; BB#0:
	r0 = r0 / r1 (f)
	rts
.Lfunc_end0:
	.size	variable, .Lfunc_end0-variable

	.globl	fixed
	.p2align	1
	.type	fixed,@function
fixed:                                  ; @fixed
; BB#0:
	r1 = 1194083328
	r0 = r0 / r1 (f)
	rts
.Lfunc_end1:
	.size	fixed, .Lfunc_end1-fixed

	.globl	times
	.p2align	1
	.type	times,@function
times:                                  ; @times
; BB#0:
	r1 = 935212998
	r0 = r0 * r1 (f)
	rts
.Lfunc_end2:
	.size	times, .Lfunc_end2-times

	.globl	fused_correction
	.p2align	1
	.type	fused_correction,@function
fused_correction:                       ; @fused_correction
; BB#0:
	[--sp] = {rets, r4}
	r4 = r0
	r0 = -1212270650
	r0 = r4 * r0 (f)
	r1 = 1194083328
	r2 = r4
	call fmaf
	r1 = 935212998
	r2 = r4 * r1 (f)
	{rets, r4} = [sp++]
	goto fmaf
.Lfunc_end3:
	.size	fused_correction, .Lfunc_end3-fused_correction


