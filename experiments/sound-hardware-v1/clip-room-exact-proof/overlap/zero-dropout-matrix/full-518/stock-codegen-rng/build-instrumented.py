import json,os,sys
import tools.build as b
tc=b.tc
def run(tool,*args):
    if tool=="cc" and any(str(a).endswith("/s1c.c") for a in args):
        if os.getenv("S1_OPT")=="2": args=tuple("-O2" if a=="-O3" else a for a in args)
        if os.getenv("S1_OPT")=="obj": args=tuple(a for a in args if a!="-flto")
        open(os.environ["RECEIPT"]+"/s1c-flags.json","w").write(json.dumps(list(map(str,args)),indent=2)+"\n")
    return tc(tool,*args)
b.tc=run
b.CFLAGS.extend(("-DX0X_CORE_PLAN=19 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_SPLIT_START=2 -DS1C_SPLIT_SPAN=256u -DDNBOX_S1_COMMIT_TILE=1 -DDNBOX_S1_PREFILL_LOWER=1 -DDNBOX_S1_LAZY_SLOT_A=1 -DDNBOX_S1_SPLIT_RNG=1 -DDNBOX_S1_RNG_PREFILL=1 -DDNBOX_S1_PHASE_ABI=1 -DDNBOX_S1_PHASE_CACHE=1 -DDNBOX_BREAK_PEER_JOURNAL=1 "+os.getenv("EXTRA","")).split())
b.ORIGINAL_SYNTH_O2_UNITS.update(["s1c","s1u"])
sys.argv=sys.argv[:1]+["--board","smk37","--nightly-version","0.0.0","--git-sha","e00f689dcab38f396dc23325e0f8eef515925489"]
raise SystemExit(b.main())
