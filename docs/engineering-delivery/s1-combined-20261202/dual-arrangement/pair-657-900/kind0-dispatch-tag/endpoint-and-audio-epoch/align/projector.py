"""Pinned Pro control only: terminal Synth One A voice/control projection v1."""
import hashlib, importlib.util, json, os, re, struct, subprocess, sys
from pathlib import Path

RAM=0x01c00000
LAYOUT=(5344,5340,5341,3720,3336,184,840,2840,96,100,101,184,6,37,40,41,44)
EXPECTED={
 "k0-packed-tag": ("packedtag-0-8500","1adb2958555d3bb0051d951a8a7831c4683bc369f01a397c5360a008cf3d4712"),
 "poly-glide-fixed": ("glidefix-0-8500","61921be2c821fb728ebcd64c104c507cce47a080ef9bb3066a311c74e2c651d5"),
}
GLOBAL=(("smoothed_f32_46",0,184),("targets_f32_150",184,600),
        ("sample_rate_and_port_c2_f32",784,8),("lfo_state_2x4_f32",792,32),
        ("mono_f_s_and_glide_c2_h_f32",824,16),("held_map",1944,8*2),
        ("held_meta",1960,4),("recent_roots",1964,8),("recent_count_damper",1972,2))
VOICE=(("freq_vamp_amp_fenv_f32",0,16),("osc_phase_q32",16,12),
       ("fm_phase_q32",28,8),("moog_butter_state_f32",36,28),("amp_env_f32",64,12),
       ("amp_env_mode_u8",76,1),("filter_env_f32",80,12),("filter_env_mode_u8",92,1),
       ("gate_f32",96,4),("root_stage_sustained_u8",100,3))
HEADERS={
 "app/original_runtime.h":"6c6c59bfee163d79f1d44fb57729ce2f8c1017f576da1b80fb93634acee9a6ca",
 "dsp/s1c/s1c.h":"6424e9f8dedf2483392cf587b02381d533f759e7ba29815e575511f1d5bc2559",
 "dsp/s1c/s1c_config.h":"e70d26783deb4ebc86c9744c182b5a845b44490ec3511dbf85a766140f72c421",
}
def require(ok, why):
    if not ok:
        raise ValueError(why)
def sha(b):
    return hashlib.sha256(b).hexdigest()
def encode(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def module(path):
    s=importlib.util.spec_from_file_location(path.stem,path)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    return m
def project(part):
    require(len(part)==LAYOUT[0] and part[5340:5342]==bytes((2,1)), "not the ready Synth One lane")
    require(struct.unpack_from("<H",part,3336)[0]==826 and part[3720]==0, "wrong program or ARP state")
    voices=[]
    roots=[]
    for i in range(6):
        v=part[840+i*184:840+(i+1)*184]
        root,stage=struct.unpack_from("<bB",v,100)
        gate,=struct.unpack_from("<f",v,96)
        require(gate>0 and stage>0,"voice is not held and active")
        roots.append(root)
        voices.append({k:v[o:o+n].hex() for k,o,n in VOICE})
    require(sorted(roots)==[48,52,55,59,62,65], "wrong held roots")
    wet=[struct.unpack_from("<f",part,184+4*i)[0] for i in (37,40,41,44)]
    require(all(0<v<=1 for v in wet),"wet controls not active")
    state=dict(schema="s1-pro-terminal-voice-control-partial-v1",kind=2,status=1,
               catalog=827,arp_on=0,voice_slots=voices,
               control={k:part[o:o+n].hex() for k,o,n in GLOBAL})
    return state,roots,wet
def compare(r):
    r=r.resolve()
    nm=os.environ["DNBOX_NM"]
    rawlayout=(r/"layout/target-layout.bin").read_bytes()
    require(sha(rawlayout)=="dc0e77484c0539922e517cf1e13e20e59a8f5705d4f2015fe5d8f87a8a2d38a4"
            and struct.unpack("<17I",rawlayout)==LAYOUT,"layout mismatch")
    fixture=(r/"inputs/p827-chi.objects").read_bytes()
    require(sha(fixture)=="31390738c4db803e8ecdec792388838326a2c92ebef043adc13f9267d1314f13","wrong project fixture")
    strict=module(r/"matrix-next-156/strict_witness.py")
    scorer=module(r/"src/docs/engineering-delivery/synth-one-realtime-handoff/fixture/dma_score.py")
    comparison={}
    matched=[]
    for cfg,(run_name,expected_elf) in EXPECTED.items():
        for h,digest in HEADERS.items():
            require(sha((r/cfg/"firmware/src"/h).read_bytes())==digest,"header mismatch: "+h)
        elf=r/cfg/"build/nightly-direct-pro/smk37/x0x.elf"
        require(sha(elf.read_bytes())==expected_elf,"unapproved ELF")
        stage=r/(cfg+"-pro-p827-chi")
        run=stage/run_name
        seed=(stage/"flash.bin").read_bytes()
        final=(run/"flash.bin").read_bytes()
        require(len(seed)==1048576 and final==seed,"NOR changed/invalid")
        p=0
        import zlib
        for i in range(7):
            size,=struct.unpack_from("<I",fixture,p)
            p+=4
            data=fixture[p:p+size]
            p+=size
            off=0x9d000+i*8192
            if size:
                hdr=struct.pack("<IHH5I",0x30583058,i,0,1,size,zlib.crc32(data),0xffffffff,0xffffffff)
                hdr+=struct.pack("<I",zlib.crc32(hdr))
                require(seed[off:off+32]==hdr and seed[off+256:off+256+size]==data,"unexpected project object")
        require(p==len(fixture),"incomplete project extraction")
        # Both independent outside-app sample and preset regions; boot/app/fittab excluded.
        media=seed[0xc2000:0xf4000]
        log=(run/"run.log").read_text()
        tape=re.findall(r"^\[\s*(\d+) ms\] usb out: ([\da-f ]+)$",log,re.M)
        require(tape==[(str(4400+3*i),f"91 {n:02x} 58") for i,n in enumerate([48,52,55,59,62,65])],"wrong six-note input tape")
        transport=re.findall(r"^\[ *\d+ ms\] usb in:  (fa|fc)$",log,re.M)
        require(transport==["fa"],"missing start or unexpected stop")
        names={"original_bass":2*LAYOUT[0],"abuf":8192,"eng_guard_count":4,"audio_xruns":4,"x0x_dbg":52}
        syms={}
        for l in subprocess.check_output([nm,"-nS",elf],text=True).splitlines():
            z=l.split()
            if len(z)==4 and z[-1] in names:
                require(z[-1] not in syms and int(z[1],16)==names[z[-1]],"invalid symbol size")
                syms[z[-1]]=int(z[0],16)
        require(set(syms)==set(names),"missing required symbols")
        ram=(run/"ram.bin").read_bytes()
        def region(sym):
            at=syms[sym]-RAM
            require(0<=at<=len(ram)-names[sym],"RAM symbol bounds")
            return ram[at:at+names[sym]]
        guard,xrun=(struct.unpack("<I",region(k))[0] for k in ("eng_guard_count","audio_xruns"))
        require(guard==xrun==0,"guarded or XRUN replay cannot be a clean audio oracle")
        dib=struct.unpack("<13I",region("x0x_dbg"))
        require(dib[0]==0x44424731 and dib[4] in (0,1) and dib[5]==0,"invalid callback witness")
        raw=(run/"dma.jsonl").read_bytes()
        pcm=(run/"dac.s16le").read_bytes()
        rows=[json.loads(l) for l in raw.splitlines()]
        pcm_halves=strict.strict_geometry(rows,len(pcm),8500)
        score=scorer.score_dma_trace(run/"dma.jsonl",syms["abuf"],pcm_halves)
        require(score["dma_refill_verified"] and score["dma_failed_edge_count"]==0
                and score["dma_scored_halves"]>=600,"failed independent strict DMA replay")
        a=region("original_bass")
        require(a[LAYOUT[0]+5340:LAYOUT[0]+5342]==bytes((0,1)),"wrong lane B")
        state,roots,wet=project(a[:LAYOUT[0]])
        result=dict(elf_sha256=expected_elf,raw_ram_sha256=sha(ram),raw_nor_sha256=sha(final),
                    raw_pcm_sha256=sha(pcm),raw_dma_sha256=sha(raw),pcm_halves=pcm_halves,
                    guard_activations=guard,firmware_xruns=xrun,projection_sha256=sha(encode(state)),
                    roots=roots,wet_controls=wet,run=run_name,
                    completed_callbacks=dib[1],peak_us=dib[2],in_audio=dib[4],
                    witness_end_tick=rows[-1]["tick"], arm_tick=rows[1]["tick"],
                    last_active_fingerprint=rows[-1]["active_fingerprint"],**score)
        comparison["base" if not comparison else "trial"]=result
        matched.append((pcm,media,state,tape))
    pcm0,media0,st0,tape0=matched[0]
    pcm1,media1,st1,tape1=matched[1]
    require((pcm0,media0,tape0)==(pcm1,media1,tape1),"actual PCM, pinned media or tape mismatch")
    fields=[f"control.{k}" for k in st0["control"] if st0["control"][k]!=st1["control"][k]]
    fields.extend(f"voice_slots[{i}].{k}" for i,(v0,v1) in enumerate(zip(st0["voice_slots"],st1["voice_slots"]))
                  for k in v0 if v0[k]!=v1[k])
    both_quiescent=all(v["in_audio"]==0 for v in comparison.values())
    same_count=comparison["base"]["completed_callbacks"]==comparison["trial"]["completed_callbacks"]
    comparison.update(case="p827-chi",model="pro",duration_ms=8500,phase_ms=0,
                      schema="s1-pro-terminal-voice-control-partial-v1",
                      absolute_global_fields=GLOBAL,voice_slot_relative_fields=VOICE,
                      source_headers=HEADERS,project_fixture_sha256=sha(fixture),
                      outside_app_sample_preset_sha256=sha(matched[0][1]),
                      same_complete_dac=True,same_partial_terminal_state=st0==st1,
                    differing_state_fields=fields,
                    callback_boundary_admissible=both_quiescent and same_count,
                    scope="partial Synth One voice/control state only")
    return comparison

if __name__=="__main__":
    output=compare(Path(sys.argv[1]))
    print(json.dumps(output,indent=2,sort_keys=True))
    if "--require-state" in sys.argv[2:] and not (
            output["callback_boundary_admissible"] and output["same_partial_terminal_state"]):
        sys.exit(1)
