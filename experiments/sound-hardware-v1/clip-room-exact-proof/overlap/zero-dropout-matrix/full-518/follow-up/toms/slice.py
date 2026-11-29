"""Inlined region attribution for the exact e41 Pro ELF only."""
import collections,json,sys
pc=collections.Counter()
for line in open(sys.argv[1]):
 c,addr,ticks=line.split()
 if c=='1':pc[int(addr,16)]+=int(ticks)
spans=(('kick',0x2060a82,0x2060ebc),('snare',0x2060ebc,0x2061320),('toms',0x2061320,0x206187e),('rim',0x206187e,0x2061c92),('clap_inline_dispatch',0x2061c92,0x2061ce6),('cymbals',0x2061ce6,0x2062236),('emit',0x20605c0,0x20606ae),('clap',0x20606ae,0x206097e),('warm',0x2060558,0x20605c0),('setup_noise',0x206097e,0x2060a82))
print(json.dumps(dict(core1_total=sum(pc.values()),comparators={'git':'e41a5c4e','elf':'645b7cf0b8fe39888617ee6e3e054f28fede78148b2146a16256f26b7d8e695f'},regions={n:sum(v for k,v in pc.items() if a<=k<b) for n,a,b in spans}),indent=2,sort_keys=True))
