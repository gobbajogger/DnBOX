#!/usr/bin/env python3
"""Fail-closed proof for explicit XIP calls made from the copied control functions."""
import argparse
import re
import subprocess
from dataclasses import dataclass
from collections import deque
from pathlib import Path

ALLOWED = {
    "s_drum": "master_key plat_ms drum909_trigger drum808_clock_slot",
    "drum808_trigger": (
        "track_sound choke_lane hat_choke bd_trigger sd_trigger tom_trigger rs_trigger cl_trigger ma_trigger "
        "cp_trigger cb_trigger hat_trigger cy_trigger lane_hz d8_exp2_cr d8_midicps bank_ratio cb_ratio cy_ratio"
    ),
    "seq_advance": (
        "seq_bass_poly seq_part_muted seq_rec_cancel bass_release bpart bass_midi_flush clock_source rephase "
        "to_internal clock_lost pause_sound do_stop seq_step_q8 part_rate do_start ext_ticks "
        "metro_advance fire_step restart bass_slide_midi_off midi"
    ),
    "fire_step": (
        "part_rate seq_step_q8 next_pos bpart seq_part_len chain_boundary bar_end chain_slot_open auto_mutate "
        "fire_drum fire_bass swing_q8 brk_step_on dispatch_seq_step dispatch_seq_break"
    ),
    "original_runtime_prepare": (
        "arp_params original_miami_backend_set_tempo original_miami_backend_prepare "
        "original_chicago_backend_tempo original_chicago_backend_prepare runtime_result"
    ),
    "original_runtime_render": (
        "runtime_stale_tick arp_engaged arp_follow_clock S1Sequencer_skipQuiet "
        "S1Sequencer_willFire render_backend S1Sequencer_process"
    ),
    "original_chicago_backend_render": (
        "original_chicago_backend_active original_chicago_voice_control original_chicago_global_mg_quiet_frames "
        "original_chicago_scheduler_quiet original_chicago_scheduler_after_events original_chicago_selected_global_exit "
        "memset original_chicago_voice_owner_render_block original_chicago_backend_frame original_chicago_scheduler_skip"
    ),
    "chicago_fault": "memset",
    "chicago_begin_admitted": (
        "original_engine_events_bind original_math_float original_chicago_program_set original_chicago_program_routing "
        "original_chicago_fx2_wrapper_supports original_chicago_backend_prepare"
    ),
    "chicago_end_admitted": "original_chicago_engine_output_process_zero original_chicago_engine_output_process",
    "original_chicago_voice_render_span": "original_chicago_voice_span",

}

ROW=re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)(.*)$")
TARGET=re.compile(r":\s*([0-9a-f]+)\s*>")
INDIRECT=re.compile(r"\b(call|goto) (r\d+)\b")
FIXED=re.compile(r"^r(\d+) = (0x[0-9a-f]+|[0-9]+)\s*(?:<.*>)?$")
MOV=re.compile(r"^r(\d+) = r(\d+)$")
WRITES=re.compile(r"((?:r\d+_)*r\d+)\s*[-+*/%&|^<>]*=")
POST=re.compile(r"(?:r(\d+)\+\+|r(\d+)--|--r(\d+)|\+\+r(\d+))")
REGISTER=re.compile(r"r(\d+)")

@dataclass
class Instruction:
    pc: int
    raw: str
    text: str
    skip: int | None = None

def native_symbols(elf):
    out=subprocess.check_output(["nm","-anS",elf],text=True,stderr=subprocess.DEVNULL)
    return {w[-1]:(int(w[0],16),int(w[1],16) if len(w)==4 else 0,w[-2])
            for line in out.splitlines() if len(w:=line.split()) in (3,4)
            and re.fullmatch(r"[\da-f]+",w[0])}

def objdump(elf, tool, lo, hi, predicates=False):
    out=subprocess.check_output([tool,"-d","--mcpu=r3",f"--start-address={lo:#x}",
                                 f"--stop-address={hi:#x}",elf],text=True)
    found=[]
    pred=[]
    for line in out.splitlines():
        m=ROW.match(line)
        if m:
            pc=int(m[1],16)
            if lo<=pc<hi:
                found.append(Instruction(pc,m[2],m[3].strip()))
                if predicates and found[-1].text.endswith("{"):
                    pred.append(found[-1])
        elif line.strip() == "}" and pred:
            pred.pop().skip=len(found)
    assert not pred, "Unclosed predicated block"
    return found

def direct_target(row):
    m=TARGET.search(row)
    return int(m[1],16) if m else None

def register_write(text, reg):
    n=int(reg[1:])
    if any(int(x)==n for m in POST.finditer(text) for x in m.groups() if x):
        return True
    return any(n==int(x) for m in WRITES.finditer(text) for x in REGISTER.findall(m[1]))

def writes_word(text):
    return bool(re.match(r"^(?:r\d+(?:_r\d+)?|sp|rets|reti|psr|[bwh]?\[.*?\])\s*[-+*/%&|^<>]*=",text))


def restored_registers(text):
    m=re.fullmatch(r"\{([^}]+)\} = \[sp\+\+\]",text)
    if not m:
        return None
    restored=set()
    for token in map(str.strip,m[1].split(",")):
        if token in {"pc","rets","reti","psr"}:
            continue
        regs=[int(r) for r in REGISTER.findall(token)]
        assert len(regs) in (1,2) and token in {f"r{regs[0]}",f"r{regs[0]}-r{regs[-1]}"}
        restored.update(range(min(regs),max(regs)+1))
    return restored


def code_flow(rows, start, end):
    by_pc={r.pc:i for i,r in enumerate(rows)}
    edges=[]
    for i,row in enumerate(rows):
        t=row.text
        following=() if i+1==len(rows) else (i+1,)
        if row.skip is not None:
            assert row.skip<len(rows), "Predicated branch ends at function boundary"
            edges.append((*following,row.skip))
        elif re.search(r"\b(?:rti|rts)\b|^\{pc(?:[,}])|^pc = \[sp\+\+\]|\bgoto r\d+\b",t):
            edges.append(())
        elif re.search(r"\bgoto\b",t):
            target=direct_target(t)
            assert target is not None, f"Unknown branch at {row.pc:#x}"
            taken=(by_pc[target],) if start<=target<end else ()
            edges.append(taken if t.startswith("goto ") else (*following,*taken))
        else:
            edges.append(following)
    return edges


def transfer(row, incoming, decoded):
    registers=list(incoming)
    t=row.text
    if re.search(r"\bcall\b",t):
        # Fixed XIP calls obey the same ABI as ordinary C calls.
        registers[:4]=[None]*4
    elif row.skip is not None or re.search(r"\bgoto\b",t) or t in {"nop","rts","rti"}:
        pass
    elif m:=FIXED.fullmatch(t):
        bit=int(m[2],0)
        meaning=decoded.get(row.pc, "").split()
        i=int(m[1])
        registers[i]=frozenset({(bit,row.pc)}) if meaning==["I", f"r{i}", str(bit)] else None
    elif m:=MOV.fullmatch(t):
        registers[int(m[1])]=incoming[int(m[2])]
    elif (restored:=restored_registers(t)) is not None:
        for i in restored:
            registers[i]=None
    elif writes_word(t):
        for i in range(16):
            if register_write(t,f"r{i}"):
                registers[i]=None
    else:
        # Decline to make any claim about native operations not modeled above.
        registers=[None]*16
    return tuple(registers)


def proven_entry_states(rows, edges, decoded):
    incoming={0:(None,)*16}
    pending=deque([0])
    while pending:
        i=pending.popleft()
        outgoing=transfer(rows[i],incoming[i],decoded)
        for j in edges[i]:
            if j not in incoming:
                incoming[j]=outgoing
                pending.append(j)
                continue
            merged=tuple(None if a is None or b is None else a|b
                         for a,b in zip(incoming[j],outgoing))
            if merged!=incoming[j]:
                incoming[j]=merged
                pending.append(j)
    return incoming


def approved_calls(elf, tool, decoder, extra=None, scope=None):
    sym=native_symbols(elf)
    load,end=(sym[n][0] for n in ("_s1_hot_load","_s1_hot_load_end"))
    policy=ALLOWED if extra is None else extra
    result={}
    entire_island=objdump(elf,tool,load,end)
    for name,names in policy.items():
        if name not in sym:
            continue
        start,size,_=sym[name]
        if scope and name not in scope: continue
        if not load<=start<start+size<=end:
            continue
        for row in entire_island:
            if start<=row.pc<start+size or not re.search(r"\b(?:call|goto)\b",row.text):
                continue
            target=direct_target(row.text)
            assert target is None or not start<target<start+size, (
                f"{name}: foreign branch at {row.pc:#x} enters root mid-function at {target:#x}")
        rows=objdump(elf,tool,start,start+size,predicates=True)
        assert rows and rows[0].pc==start,f"Missing native code for {name}"
        assert all("<unknown instruction>" not in row.text for row in rows)
        assert all(not re.search(r"\btb[bhdw]\b",row.text) for row in rows),f"Computed table in {name}"
        for row in rows:
            if re.search(r"\b(?:pc|rti|reti)\b",row.text):
                assert re.fullmatch(r"(?:pc|\{pc(?:, [^}]+)?\}) = \[sp\+\+\]",row.text), (
                    f"{name}: unknown PC transfer at {row.pc:#x}: {row.text}")
        allowed={}
        for symbol in names.split():
            if symbol not in sym: continue
            address,_,kind=sym[symbol]
            if kind in "tT" and 0x02000120<=address<sym["_etext"][0] and not load<=address<end:
                allowed[address]=symbol
        native_inputs="\n".join(f"{r.pc:x}: {r.raw}" for r in rows)+"\n"
        desc=subprocess.check_output([decoder,"--describe","/dev/stdin"],text=True,input=native_inputs)
        decoded={int(l.split("|",1)[0],16):l.split("|",1)[1] for l in desc.splitlines()}
        edges=code_flow(rows,start,start+size)
        entry=proven_entry_states(rows,edges,decoded)
        for i,row in enumerate(rows):
            if (m:=INDIRECT.search(row.text)) is not None:
                assert m.group(0)==row.text, f"{name}: compound register control at {row.pc:#x}"
                register=int(m[2][1:])
                native_opcode=(0xc0 if m[1]=="call" else 0xd0)|register
                assert bytes.fromhex(row.raw)==bytes((native_opcode,0)), (
                    f"{name}+{row.pc-start:#x}: unrecognized register control encoding")
                evidence=entry.get(i,(None,)*16)[register]
                if not evidence:
                    raise AssertionError(f"{name}+{row.pc-start:#x}: unproven {row.text}")
                for address,source in evidence:
                    if address not in allowed:
                        raise AssertionError(f"{name}+{row.pc-start:#x}: {address:#x} is not an admitted XIP target")
                result[row.pc]=[(name,allowed[address],address,source) for address,source in sorted(evidence)]
            elif re.search(r"\b(?:call|goto)\b",row.text):
                target=direct_target(row.text)
                if target is None or not load<=target<end:
                    raise AssertionError(f"{name}+{row.pc-start:#x}: direct control leaves island: {row.text}")
    return result

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("elf",type=Path)
    a.add_argument("objdump",type=Path)
    a.add_argument("decoder",type=Path)
    args=a.parse_args()
    for pc, sites in sorted(approved_calls(args.elf,args.objdump,args.decoder).items()):
        for caller,symbol,address,source in sites:
            print(f"{pc:#010x} {caller} absolute {symbol} {address:#010x} from {source:#010x}")

if __name__=="__main__": main()
