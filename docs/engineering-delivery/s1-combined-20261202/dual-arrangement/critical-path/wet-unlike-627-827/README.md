# Wet #627 + #827 held diagnostic sentinels

Host build and project-save/load validated; no native stage or replay ran.
Regenerate with bash build.sh then bash gen.sh (gen requires fresh object
names; its C writer refuses overwrites). The derived generator pins verified
project-wet.c, only generalizes the selected lane, and verifies that the peer's
factory Wet levels remain unchanged through reload. The original wet Chicago
companion is reproduced byte-identically.

Coordinate disk before staging. stage-one.sh <cfg> <board> <A> <B> <new-output>
checks object hashes and writes a fresh direct-image staging directory without
touching any baseline. Use p627-wet-827-directpair or p827-627-wet-directpair in
the basename for the existing witness-mixed.sh, whose naming rules feed both
channels on these two names. Release rows must be separately assigned and pinned.

After native execution using the intended both-channel six-note tape:
python3 -B check.py <A> <B> <ELF> <RAM>. Requires exact six native held roots
per lane, #627 Delay on/.755 and Room on/.775, #827 Delay on/.0551219 and
Room on/.131122, positive pool allocations and held meters, 11 triggered
rows per kit, and exactly five loaded BREAK loops. Terminal evidence does not
prove simultaneous active contributions or wet returns per window, and it does
not certify DMA, timing or audio parity. An independent strict witness remains
required.
