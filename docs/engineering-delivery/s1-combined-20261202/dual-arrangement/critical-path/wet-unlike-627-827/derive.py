"""Derive only lane selection from the already verified wet edit fixture."""
from pathlib import Path
import hashlib
import sys
raw=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=="e2f695a52b0b9fd2f7ebabca9233c9bdc306fb5fd18b25dfb65d9dde6d278313"
s=raw.decode()
s=s.replace('    assert(kind[0] == ORIGINAL_SOUND_SYNTHONE && preset == 627);', '''    assert(kind[0] == ORIGINAL_SOUND_SYNTHONE);
    const unsigned lane = preset == 627 ? 0u : 1u;
    assert(lane == 0 || preset_b == 627);
    const unsigned peer = lane ^ 1u;
    s1_patch_value peer_on[4];
    static const unsigned peer_parameters[4] = {
        S1C_P_DLON, S1C_P_DLMIX, S1C_P_RVON, S1C_P_RVMIX
    };
    if (kind[peer] == ORIGINAL_SOUND_SYNTHONE) {
        assert((lane ? preset : preset_b) == 827);
        for (unsigned i=0;i<4;++i)
            assert(engine_s1_patch_read(peer, peer_parameters[i], &peer_on[i]) &&
                   peer_on[i].preset == 827 && peer_on[i].physical > 0);
    } else assert(lane == 0 && kind[1] == ORIGINAL_SOUND_CHICAGO);
''')
a=s.index('    s1_patch_value on, mix, time, fb, room, roommix;')
b=s.index('    FILE *f = fopen',a)
patch=s[a:b].replace('engine_s1_patch_read(0,','engine_s1_patch_read(lane,').replace('engine_s1_patch_set(0,','engine_s1_patch_set(lane,')
s=s[:a]+patch+'''    if (kind[peer] == ORIGINAL_SOUND_SYNTHONE) {
        for (unsigned i=0;i<4;++i)
            assert(engine_s1_patch_read(peer, peer_parameters[i], &value) &&
                   value.preset == 827 && value.physical == peer_on[i].physical);
        fprintf(stderr, "peer #827 unchanged: delay=%g mix=%g room=%g mix=%g\\n",
                peer_on[0].physical, peer_on[1].physical, peer_on[2].physical, peer_on[3].physical);
    }
'''+s[b:]
sys.stdout.write(s)
