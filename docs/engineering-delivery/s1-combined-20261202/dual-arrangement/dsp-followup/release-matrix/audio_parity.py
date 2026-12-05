"""Validate provenance-bound *receipts*, not raw sound or reference validity."""
import re

CLOCK = 2880000000
MATCH = ("case", "model", "duration_ms", "phase_ms", "fixture_sha256",
         "runner_sha256", "pcm_schema", "state_schema_sha256",
         "pcm_halves", "pcm_sha256", "state_sha256")

def sha(x):
    return isinstance(x, str) and re.fullmatch(r"[a-f0-9]{64}", x) is not None

def clean(x):
    if not isinstance(x,dict):
        return False
    n, m = x.get("pcm_halves"), x.get("dma_scored_halves")
    end, dur = x.get("witness_end_tick"), x.get("duration_ms")
    return (
       all(sha(x.get(k)) for k in ("fixture_sha256","runner_sha256","elf_sha256",
                                  "pcm_sha256","state_sha256","state_schema_sha256","dma_sha256"))
       and x.get("pcm_schema") == "dac-s16le-full-halves-v1"
       and x.get("witness_clock_hz") == CLOCK
       and x.get("dma_refill_verified") is True
       and type(n) is int and type(m) is int and n == m+2 and m > 0
       and type(end) is int and type(dur) is int and dur > 0 and end*1000 >= dur*CLOCK
       and all(type(x.get(k)) is int and x[k] == 0
               for k in ("firmware_xruns","guard_activations","dma_failed_edge_count")))

def trial_parity_ok(row, evidence, approved_reference):
    if not isinstance(evidence,dict) or evidence.get("kind") != "native-clean-v1":
        return False
    ref = evidence.get("reference")
    return (clean(row) and clean(ref) and isinstance(approved_reference,dict)
            and ref == approved_reference and ref.get("kind") == "native-clean-v1"
            and ref.get("load_verified") is True
            and ref["elf_sha256"] != row["elf_sha256"]
            and all(row.get(k) is not None and row.get(k) == ref.get(k) for k in MATCH))

def isolated_parity_ok(evidence, approved):
    """Lab evidence only. Never an alternative to a whole-arrangement reference."""
    if not isinstance(evidence,dict) or not isinstance(approved,dict) or evidence != approved:
        return False
    e = evidence
    n = e.get("record_count")
    keys = ("fixture_sha256", "reference_executable_sha256", "candidate_executable_sha256",
            "comparator_sha256", "state_schema_sha256", "reference_pcm_sha256",
            "candidate_pcm_sha256", "reference_state_sha256", "candidate_state_sha256")
    return (e.get("kind") == "isolated-deterministic-v1"
            and isinstance(e.get("case"),str) and bool(e["case"])
            and type(n) is int and n > 0 and all(sha(e.get(k)) for k in keys)
            and e["candidate_executable_sha256"] != e["reference_executable_sha256"]
            and e["candidate_pcm_sha256"] == e["reference_pcm_sha256"]
            and e["candidate_state_sha256"] == e["reference_state_sha256"])

def release_audio_failures(cases, rows, approved_by_case_model):
    """Separately apply after the exact matrix audit; all rows must be covered."""
    approved = approved_by_case_model if isinstance(approved_by_case_model,dict) else {}
    by_key = {(row["case"],row["model"]): row for row in rows}
    rejected = []
    for case in cases:
        key=(case["case"],case["model"])
        nested=approved.get(key[0])
        ref=nested.get(key[1]) if isinstance(nested,dict) else None
        row=by_key.get(key,{})
        minimum=case["min_dma_scored_halves"]
        if (not trial_parity_ok(row,row.get("audio_parity"),ref)
                or min(row["dma_scored_halves"],ref["dma_scored_halves"]) < minimum):
            rejected.append((*key,"native clean PCM/state parity"))
    return rejected

def measure_artifacts(pcm_path, canonical_state_path, strict_dma_path):
    """Bind actual files for a trusted receipt producer; does not replace DMA scoring."""
    import hashlib
    def digest_size(p):
        size = 0
        h = hashlib.sha256()
        with open(p,"rb") as f:
            while block := f.read(65536):
                size += len(block)
                h.update(block)
        if not size:
            raise ValueError("empty audio/state/witness artifact")
        return h.hexdigest(), size
    pcm, size = digest_size(pcm_path)
    if size % 2048:
        raise ValueError("DAC must contain only complete stereo 512-frame halves")
    return dict(pcm_schema="dac-s16le-full-halves-v1",pcm_halves=size//2048,
                pcm_sha256=pcm,state_sha256=digest_size(canonical_state_path)[0],
                dma_sha256=digest_size(strict_dma_path)[0])
