	.text
	.file	"/tmp/dn-agate/drum-witness/layout.c"
	.p2align	1
	.type	fm_fabsf,@function
fm_fabsf:                               ; @fm_fabsf
; BB#0:
	sp += -8
	[sp+4] = r0
	[sp] = r0
	r0 &= 2147483647
	[sp] = r0
	sp += 8
	rts
.Lfunc_end0:
	.size	fm_fabsf, .Lfunc_end0-fm_fabsf

	.weak	d9_tanh
	.p2align	1
	.type	d9_tanh,@function
d9_tanh:                                ; @d9_tanh
; BB#0:
	[--sp] = rets
	sp += -48
	[sp+16] = r0
	[sp+44] = r0
	call fm_fabsf
	r1 = 0x43000000
	call __mulsf3
	r1 = 0x44800000  #
	[sp+40] = r0
	call __gesf2
	ifs (r0 < 0) goto .LBB1_2
; BB#1:
	r0 = 0x3F800000
	goto .LBB1_3
.LBB1_2:
	r0 = [sp+40]
	call __fixsfsi
	[sp+32] = r0
	call __floatsisf
	r1 = [sp+40]
	r0 = r1  #
	[sp+12] = r0                    ; 4-byte Folded Spill
	r1 = [sp+12]                    ; 4-byte Folded Reload
	call __subsf3
	[sp+28] = r0
	r0 = x0x_tanh_raw
	r1 = [sp+32]
	r1 = [r0+r1<<2]
	[sp+24] = r1
	r0 += 4
	r1 = [sp+32]
	r0 = [r0+r1<<2]
	[sp+20] = r0
	r1 = [sp+24]
	[sp+8] = r1                     ; 4-byte Folded Spill
	call __subsf3
	r1 = [sp+28]
	call __mulsf3
	r1 = [sp+8]                     ; 4-byte Folded Reload
	r0 = r1  #
	[sp+4] = r0                     ; 4-byte Folded Spill
	r1 = [sp+4]                     ; 4-byte Folded Reload
	call __addsf3
.LBB1_3:
	[sp+36] = r0
	r0 = [sp+44]
	r1 = 0
	call __ltsf2
	ifs (r0 > -1) {
		r0 = [sp+36]
	} else {
		r0 = [sp+36]
		r0 ^= -2147483648
	}
	[sp] = r0                       ; 4-byte Folded Spill
	r0 = [sp]                       ; 4-byte Folded Reload
	sp += 48
	pc = [sp++]
.Lfunc_end1:
	.size	d9_tanh, .Lfunc_end1-d9_tanh

	.weak	fm_floorf
	.p2align	1
	.type	fm_floorf,@function
fm_floorf:                              ; @fm_floorf
; BB#0:
	[--sp] = rets
	sp += -16
	[sp+12] = r0
	call __fixsfsi
	[sp+8] = r0
	call __floatsisf
	[sp+4] = r0
	r1 = [sp+12]
	call __gtsf2
	ifs (r0 < 1) goto .LBB2_2
; BB#1:
	r0 = [sp+4]
	r1 = -1082130432
	call __addsf3
	goto .LBB2_3
.LBB2_2:
	r0 = [sp+4]
.LBB2_3:
	[sp] = r0                       ; 4-byte Folded Spill
	r0 = [sp]                       ; 4-byte Folded Reload
	sp += 16
	pc = [sp++]
.Lfunc_end2:
	.size	fm_floorf, .Lfunc_end2-fm_floorf

	.weak	d9_shape_other
	.p2align	1
	.type	d9_shape_other,@function
d9_shape_other:                         ; @d9_shape_other
; BB#0:
	[--sp] = rets
	sp += -172
	[sp+164] = r0
	[sp+160] = r1
	[sp+156] = r2
	r0 = [sp+164]
	r0 = [r0+4] 
	[sp+152] = r0
	r0 = [sp+164]
	r0 = [r0+0] 
	r0 += -1
	[sp+92] = r0                    ; 4-byte Folded Spill
	if (r0 > 5) goto .LBB3_17
; BB#1:
	r0 = [sp+92]                    ; 4-byte Folded Reload
	r1 = r0 << 1
	tbh [r1]
.GJTIL3_0_0_:
	.short	(.LBB3_2-.GJTIL3_0_0_)/2
	.short	(.LBB3_14-.GJTIL3_0_0_)/2
	.short	(.LBB3_15-.GJTIL3_0_0_)/2
	.short	(.LBB3_16-.GJTIL3_0_0_)/2
	.short	(.LBB3_3-.GJTIL3_0_0_)/2
	.short	(.LBB3_11-.GJTIL3_0_0_)/2
.GJTIE3_0_0_:
.LBB3_2:
	r0 = [sp+160]
	r1 = [sp+152]
	call __mulsf3
	r1 = 1051931443
	call __addsf3
	call d9_tanh
	r1 = -1096009216
	call __addsf3
	r1 = 1064648573
	call __mulsf3
	[sp+148] = r0
	goto .LBB3_18
.LBB3_3:
	r0 = [sp+160]
	r1 = [sp+152]
	call __mulsf3
	[sp+144] = r0
	r0 = 0
	[sp+140] = r0
.LBB3_4:                                ; =>This Inner Loop Header: Depth=1
	r0 = [sp+140]
	ifs (r0 > 2) goto .LBB3_10
; BB#5:                                 ;   in Loop: Header=BB3_4 Depth=1
	r1 = 0x3F800000  #
	r0 = [sp+144]
	call __gtsf2
	ifs (r0 < 1) goto .LBB3_7
; BB#6:                                 ;   in Loop: Header=BB3_4 Depth=1
	r0 = 0x40000000  #
	r1 = [sp+144]
	call __subsf3
	[sp+144] = r0
.LBB3_7:                                ;   in Loop: Header=BB3_4 Depth=1
	r0 = [sp+144]
	r1 = -1082130432
	call __ltsf2
	ifs (r0 > -1) goto .LBB3_9
; BB#8:                                 ;   in Loop: Header=BB3_4 Depth=1
	r0 = 0xC0000000  #
	r1 = [sp+144]
	call __subsf3
	[sp+144] = r0
.LBB3_9:                                ;   in Loop: Header=BB3_4 Depth=1
	r0 = sp + 140
	[r0+0] += 1
	goto .LBB3_4
.LBB3_10:
	r0 = [sp+160]
	r1 = [sp+152]
	call __mulsf3
	r1 = 0x3F800000  #
	[sp+136] = r0
	call __gtsf2
	ifs (r0 >= 1) {
		r0 = 0x3F800000
		[sp+136] = r0
	}
	r0 = [sp+136]
	r1 = -1082130432
	call __ltsf2
	ifs (r0 <= -1) {
		r0 = -1082130432
		[sp+136] = r0
	}
	r0 = [sp+144]
	r1 = 1058977874
	call __mulsf3
	r1 = [sp+136]
	r2 = 1052938076
	r0 = r1  #
	[sp+88] = r0                    ; 4-byte Folded Spill
	r1 = r2
	call __mulsf3
	r1 = [sp+88]                    ; 4-byte Folded Reload
	r0 = r1  #
	[sp+84] = r0                    ; 4-byte Folded Spill
	r1 = [sp+84]                    ; 4-byte Folded Reload
	call __addsf3
	[sp+144] = r0
	goto .LBB3_18
.LBB3_11:
	r0 = [sp+164]
	r1 = [r0+12] 
	r0 = [sp+160]
	call __mulsf3
	r1 = 0x3F000000
	call __addsf3
	call fm_floorf
	r1 = [sp+164]
	r1 = [r1+8] 
	call __mulsf3
	r2 = 0x3F800000  #
	[sp+132] = r0
	r0 = [sp+156]
	r1 = [r0+4] 
	r0 = r1  #
	[sp+80] = r0                    ; 4-byte Folded Spill
	r1 = r2
	call __addsf3
	r1 = [sp+80]                    ; 4-byte Folded Reload
	[r1+4] = r0
	r0 = [sp+156]
	r0 = [r0+4] 
	r2 = [sp+164]
	r1 = [r2+16] 
	call __gesf2
	ifs (r0 < 0) goto .LBB3_13
; BB#12:
	r0 = [sp+156]
	r1 = [r0+4] 
	r2 = [sp+164]
	r2 = [r2+16] 
	r0 = r1  #
	[sp+76] = r0                    ; 4-byte Folded Spill
	r1 = r2
	call __subsf3
	r1 = [sp+76]                    ; 4-byte Folded Reload
	[r1+4] = r0
	r0 = [sp+156]
	r2 = [sp+132]
	[r0+0] = r2
.LBB3_13:
	r0 = [sp+156]
	r0 = [r0+0] 
	goto .LBB3_20
.LBB3_14:
	r0 = [sp+160]
	r1 = [sp+152]
	[sp+72] = r0                    ; 4-byte Folded Spill
	call __mulsf3
	r1 = [sp+164]
	r1 = [r1+12] 
	r0 = r1  #
	[sp+68] = r0                    ; 4-byte Folded Spill
	r1 = [sp+72]                    ; 4-byte Folded Reload
	call __mulsf3
	r1 = [sp+72]                    ; 4-byte Folded Reload
	call __mulsf3
	r1 = [sp+68]                    ; 4-byte Folded Reload
	r0 = r1  #
	[sp+64] = r0                    ; 4-byte Folded Spill
	r1 = [sp+64]                    ; 4-byte Folded Reload
	call __addsf3
	[sp+128] = r0
	[sp+60] = r0                    ; 4-byte Folded Spill
	call fm_fabsf
	r1 = 0x3F800000
	[sp+56] = r1                    ; 4-byte Folded Spill
	call __addsf3
	r1 = [sp+60]                    ; 4-byte Folded Reload
	r0 = r1  #
	[sp+52] = r0                    ; 4-byte Folded Spill
	r1 = [sp+52]                    ; 4-byte Folded Reload
	call __divsf3
	[sp+124] = r0
	r0 = [sp+164]
	r0 = [r0+16] 
	[sp+120] = r0
	r1 = 1059481190
	[sp+48] = r0                    ; 4-byte Folded Spill
	call __mulsf3
	r1 = [sp+56]                    ; 4-byte Folded Reload
	r0 = r1  #
	[sp+44] = r0                    ; 4-byte Folded Spill
	r1 = [sp+44]                    ; 4-byte Folded Reload
	call __subsf3
	r1 = [sp+160]
	call __mulsf3
	r1 = [sp+48]                    ; 4-byte Folded Reload
	call __mulsf3
	r1 = [sp+124]
	r2 = [sp+44]                    ; 4-byte Folded Reload
	r0 = r2  #
	[sp+40] = r0                    ; 4-byte Folded Spill
	call __mulsf3
	r1 = 1068289229
	call __mulsf3
	r1 = [sp+40]                    ; 4-byte Folded Reload
	r0 = r1  #
	[sp+36] = r0                    ; 4-byte Folded Spill
	r1 = [sp+36]                    ; 4-byte Folded Reload
	call __addsf3
	[sp+116] = r0
	goto .LBB3_18
.LBB3_15:
	r0 = [sp+164]
	r1 = [r0+16] 
	r0 = [sp+160]
	call __mulsf3
	r1 = 1046562734
	call __addsf3
	[sp+112] = r0
	[sp+32] = r0                    ; 4-byte Folded Spill
	call fm_fabsf
	r1 = 0x3F800000
	[sp+28] = r1                    ; 4-byte Folded Spill
	call __addsf3
	r1 = [sp+32]                    ; 4-byte Folded Reload
	r0 = r1  #
	[sp+24] = r0                    ; 4-byte Folded Spill
	r1 = [sp+24]                    ; 4-byte Folded Reload
	call __divsf3
	r1 = -1103583123
	call __addsf3
	r1 = 1065772646
	call __mulsf3
	[sp+108] = r0
	r0 = [sp+164]
	r0 = [r0+12] 
	[sp+104] = r0
	r1 = [sp+28]                    ; 4-byte Folded Reload
	r0 = r1  #
	[sp+20] = r0                    ; 4-byte Folded Spill
	r1 = [sp+20]                    ; 4-byte Folded Reload
	call __subsf3
	r1 = [sp+160]
	call __mulsf3
	r1 = [sp+108]
	r2 = [sp+20]                    ; 4-byte Folded Reload
	r0 = r2  #
	[sp+16] = r0                    ; 4-byte Folded Spill
	call __mulsf3
	r1 = [sp+16]                    ; 4-byte Folded Reload
	r0 = r1  #
	[sp+12] = r0                    ; 4-byte Folded Spill
	r1 = [sp+12]                    ; 4-byte Folded Reload
	call __addsf3
	goto .LBB3_20
.LBB3_16:
	r0 = [sp+160]
	r1 = [sp+152]
	call __mulsf3
	r1 = 1039516303
	call __addsf3
	r1 = 0x3F800000  #
	[sp+100] = r0
	call __gtsf2
	ifs (r0 >= 1) {
		r0 = 0x3F800000
		[sp+100] = r0
	}
	r0 = [sp+100]
	r1 = -1082130432
	call __ltsf2
	ifs (r0 <= -1) {
		r0 = -1082130432
		[sp+100] = r0
	}
	r0 = 1039438994
	[sp+96] = r0
	r1 = [sp+100]
	r0 = r1  #
	[sp+8] = r0                     ; 4-byte Folded Spill
	[sp+4] = r1                     ; 4-byte Folded Spill
	call __mulsf3
	r1 = [sp+4]                     ; 4-byte Folded Reload
	call __mulsf3
	r1 = -1096111445
	call __mulsf3
	r1 = [sp+4]                     ; 4-byte Folded Reload
	r0 = r1  #
	[sp] = r0                       ; 4-byte Folded Spill
	r1 = [sp]                       ; 4-byte Folded Reload
	call __addsf3
	r1 = [sp+8]                     ; 4-byte Folded Reload
	call __subsf3
	r1 = 1065472324
	goto .LBB3_19
.LBB3_17:
	r0 = [sp+152]
	r1 = [sp+160]
	call __mulsf3
	call d9_tanh
.LBB3_18:
	r1 = [sp+164]
	r1 = [r1+8] 
.LBB3_19:
	call __mulsf3
.LBB3_20:
	[sp+168] = r0
	r0 = [sp+168]
	sp += 172
	pc = [sp++]
.Lfunc_end3:
	.size	d9_shape_other, .Lfunc_end3-d9_shape_other

	.type	drum_layout,@object     ; @drum_layout
	.section	.rodata,"a",@progbits
	.globl	drum_layout
	.p2align	2
drum_layout:
	.long	3628                    ; 0xe2c
	.long	7612                    ; 0x1dbc
	.long	1556                    ; 0x614
	.long	1500                    ; 0x5dc
	.long	1800                    ; 0x708
	.long	1744                    ; 0x6d0
	.long	100                     ; 0x64
	.long	2460                    ; 0x99c
	.long	2180                    ; 0x884
	.long	292                     ; 0x124
	.long	3564                    ; 0xdec
	.long	3580                    ; 0xdfc
	.long	136                     ; 0x88
	.size	drum_layout, 52


