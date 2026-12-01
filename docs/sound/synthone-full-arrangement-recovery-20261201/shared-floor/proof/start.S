.section .text.boot,"ax",@progbits
.globl _start
_start:
 cli
 sp = fixture_sp
 ssp = fixture_ssp
 call fixture
.globl fixture_done
fixture_done:
 goto fixture_done

.section .marker,"ax",@progbits
.globl fixture_begin
fixture_begin:
 rts
