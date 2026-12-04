from pathlib import Path
import sys
a=Path(sys.argv[1]); old=Path(sys.argv[2]).read_text()
s=a.read_text()
helper=old.split('@@ -3175,6 +3175,38 @@',1)[1].split('@@',1)[0]
helper='\n'.join(l[1:] for l in helper.splitlines() if l.startswith('+'))
i=s.index('#if DNBOX_DIAG_S1_ROOM_SPAN\n#if !(')
assert 'static inline __attribute__((always_inline)) int wet_dep_fixed' in helper
assert 'wet_dependency_flags' not in s
helper=helper.replace('#if DNBOX_DIAG_S1_FIXED_WET_COEFFS','#if DNBOX_DIAG_S1_FIXED_WET_COEFFS && DNBOX_DIAG_S1_WET_DEPENDENCY_GATE',1)
s=s[:i]+helper+'\n'+s[i:]
def sub(x,y):
 global s
 assert s.count(x)==1, x
 s=s.replace(x,y)
sub('    const int wet_coeffs_fixed = moving_n == 0;\n    const float crush_log','''    const int wet_coeffs_fixed = moving_n == 0;
#if DNBOX_DIAG_S1_WET_DEPENDENCY_GATE
    const unsigned wet_flags = wet_coeffs_fixed ? 3u : FM1_XIP_ENTRY(wet_dependency_flags)(s, c1, c2);
    const int ph_coeffs_fixed = wet_flags & 1u;
    const int room_coeffs_fixed = wet_flags & 2u;
#else
    const int ph_coeffs_fixed = wet_coeffs_fixed;
    const int room_coeffs_fixed = wet_coeffs_fixed;
#endif
    const float crush_log''')
sub('const float ph_step = wet_coeffs_fixed','const float ph_step = ph_coeffs_fixed')
sub('const float ph_gain = wet_coeffs_fixed','const float ph_gain = ph_coeffs_fixed')
sub('wet_coeffs_fixed && P(LRVMIX) == 0.0f;', 'room_coeffs_fixed && P(LRVMIX) == 0.0f;')
sub('.cm = cm, .wet_coeffs_fixed = wet_coeffs_fixed, .room_twin = room_twin,','.cm = cm, .wet_coeffs_fixed = room_coeffs_fixed, .room_twin = room_twin,')
sub('if (wet_coeffs_fixed)\n                s1u_phaser_fixed','if (ph_coeffs_fixed)\n                s1u_phaser_fixed')
a.write_text(s)

