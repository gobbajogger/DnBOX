"""Compare guarded/default shared-control linked images, including metadata."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

R = Path(__file__).resolve().parent


def identity(p):
    p = Path(p).resolve()
    raw = p.read_bytes()
    return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def elf_image(p):
    raw = Path(p).read_bytes()
    h = struct.unpack_from("<16sHHIIIIIHHHHHH",raw)
    assert h[0][:6] == b"\x7fELF\x01\x01"
    assert h[11] == 40 and h[9] == 32
    headers = [struct.unpack_from("<10I",raw,h[6]+i*h[11]) for i in range(h[12])]
    names = raw[headers[h[13]][4]:headers[h[13]][4]+headers[h[13]][5]]
    sections = {}
    for i, s in enumerate(headers):
        name = names[s[0]:].split(b"\0",1)[0].decode()
        if i == 0:
            continue
        assert name not in sections
        sections[name] = dict(index=i,type=s[1],flags=s[2],address=s[3],offset=s[4],size=s[5],
            link=s[6],info=s[7],alignment=s[8],entry_size=s[9],
            data=raw[s[4]:s[4]+s[5]] if s[1] != 8 else None)
    programs = [struct.unpack_from("<8I",raw,h[5]+i*h[9]) for i in range(h[10])]
    return dict(raw=raw,header=h[1:],sections=sections,program_headers=programs)


def native_symbols(p):
    result = []
    for line in Path(p).read_text().splitlines():
        f = line.split()
        if len(f) == 4 and f[2] in "tTwW" and int(f[1],16):
            result.append(dict(address=int(f[0],16),size=int(f[1],16),kind=f[2],name=f[3]))
    return sorted(result,key=lambda v:(v["name"],v["address"],v["size"],v["kind"]))


def body(image,symbol):
    start,end = symbol["address"],symbol["address"]+symbol["size"]
    candidates = [s for s in image["sections"].values()
                  if s["data"] is not None and s["address"] <= start < end <= s["address"]+s["size"]]
    assert len(candidates)==1, (symbol,len(candidates))
    s = candidates[0]
    return s["data"][start-s["address"]:end-s["address"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model",choices=("elite","pro"))
    args = parser.parse_args()
    d = R/f"shared-control-guard-native/recovery-shared-control-guard-{args.model}"
    old_d = R/f"shared-control-native/recovery-shared-control-{args.model}"
    new,old = [json.loads((p/"receipt.json").read_text()) for p in (d,old_d)]
    assert new["status"]==old["status"]=="PASS"
    assert new["source_after"]["commit"]=="65658f6c24946fa7a64aa8882e9b87694a348eb2"
    assert old["source_after"]["commit"]=="b8aa3f1e566f8b2ec7e0b97858a6348559563ad2"
    assert new["flags"]["sha256"]==old["flags"]["sha256"]=="033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc"
    for receipt in (new,old):
        for name in ("elf","app","app_tail","xdata","unbundled_package"):
            assert identity(receipt["artifacts"][name]["path"])==receipt["artifacts"][name]
    a,b = [elf_image(q["artifacts"]["elf"]["path"]) for q in (old,new)]
    sa,sb = [native_symbols(q["symbols"]["path"]) for q in (old,new)]
    assert len(sa)==len(sb) and [s["name"] for s in sa]==[s["name"] for s in sb]
    code_changes = []
    for before,after in zip(sa,sb):
        ba,bb = body(a,before),body(b,after)
        if before!=after or ba!=bb:
            code_changes.append(dict(before=before,after=after,before_sha256=hashlib.sha256(ba).hexdigest(),
                after_sha256=hashlib.sha256(bb).hexdigest(),bytes_identical=ba==bb))
    assert set(a["sections"])==set(b["sections"])
    sections = []
    for name in a["sections"]:
        before,after = a["sections"][name],b["sections"][name]
        meta_a,meta_b = ({k:v for k,v in s.items() if k!="data"} for s in (before,after))
        sections.append(dict(name=name,allocated=bool(before["flags"]&2),executable=bool(before["flags"]&4),
            data_identical=before["data"]==after["data"],metadata_identical=meta_a==meta_b,
            metadata_changes={k:dict(before=meta_a[k],after=meta_b[k]) for k in meta_a if meta_a[k]!=meta_b[k]},
            before_bytes=before["size"],after_bytes=after["size"],
            before_sha256=hashlib.sha256(before["data"]).hexdigest() if before["data"] is not None else None,
            after_sha256=hashlib.sha256(after["data"]).hexdigest() if after["data"] is not None else None))
    allocated_identical = all(s["data_identical"] and s["metadata_identical"] for s in sections if s["allocated"])
    artifact_equality = {name:old["artifacts"][name]["sha256"]==new["artifacts"][name]["sha256"]
        for name in ("elf","app","app_tail","xdata","unbundled_package","loader_elf","ota","loader")}
    result = dict(status="COMPARED_GUARDED_AND_DEFAULT_NATIVE_IMAGES",model=args.model,
        scope="Exact033e production recipe only; no semantic/timing claim for excluded layouts",
        source_commit=new["source_after"]["commit"],default_source_commit=old["source_after"]["commit"],
        candidate_receipt=identity(d/"receipt.json"),default_receipt=identity(old_d/"receipt.json"),
        candidate_elf=new["artifacts"]["elf"],default_elf=old["artifacts"]["elf"],
        all_named_code_count=len(sa),all_named_code_identical=not code_changes,named_code_changes=code_changes,
        duplicate_native_symbol_names={k:v for k,v in Counter(s["name"] for s in sa).items() if v>1},
        all_allocated_sections_identical=allocated_identical,sections=sections,
        elf_header_identical=a["header"]==b["header"],program_headers_identical=a["program_headers"]==b["program_headers"],
        artifact_bytes_identical=artifact_equality,analyzer=identity(__file__))
    result["status"] = "PRODUCTION_NATIVE_CODE_AND_LAYOUT_IDENTICAL" if not code_changes and allocated_identical and artifact_equality["app"] else "NATIVE_DIFFERENCES_REQUIRE_REVIEW"
    path = d/"native-equivalence.json"
    assert not path.exists()
    path.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(receipt=identity(path),status=result["status"],named_code_count=len(sa),
        changes=code_changes,artifact_equality=artifact_equality,
        section_differences=[s for s in sections if not s["data_identical"] or not s["metadata_identical"]])))
    return 0 if result["status"]=="PRODUCTION_NATIVE_CODE_AND_LAYOUT_IDENTICAL" else 1


if __name__=="__main__":
    raise SystemExit(main())
