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

.section .hook.run,"ax",@progbits
 r3 = micro_run
 goto r3
.section .hook.wait,"ax",@progbits
 r3 = micro_wait
 goto r3
.section .hook.busy,"ax",@progbits
 r0 = 0
 rts
.section .marker,"ax",@progbits
.globl fixture_begin
fixture_begin:
 rts
