"""One-case orchestration. Only a combined, pinned receipt can complete a case."""
import argparse, hashlib, json, os, re, subprocess, tempfile
from pathlib import Path

SHA = re.compile(r"[0-9a-f]{64}\Z")
ARTIFACTS = ("ram.bin", "dac.s16le", "dma.jsonl", "load.json", "metrics.json")

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def obj(path):
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError(f"not an object: {path}")
    return value

def number(o, key, minimum=0):
    value = o[key]
    if type(value) is not int or value < minimum:
        raise ValueError(f"invalid metric: {key}")
    return value

def evaluate(run, case, strict):
    for name in ARTIFACTS:
        if not (run / name).is_file() or (run / name).stat().st_size == 0:
            raise ValueError(f"missing or empty witness artifact: {name}")
    load, metrics = (obj(run / n) for n in ("load.json", "metrics.json"))
    if load.get("load_verified") is not True:
        raise ValueError("native workload was not verified")
    refill_verified = strict.get("dma_refill_verified")
    if type(refill_verified) is not bool:
        raise ValueError("missing or nonboolean DMA refill status")
    halves = number(strict, "dma_scored_halves", case["min_halves"])
    end_tick = number(strict, "witness_end_tick", 1)
    if number(strict, "witness_clock_hz") != 2880000000:
        raise ValueError("unexpected witness clock")
    if end_tick * 1000 < number(case, "duration_ms", 1) * 2880000000:
        raise ValueError("truncated witness elapsed time")
    bad = number(strict, "dma_failed_edge_count")
    if bad > halves:
        raise ValueError("more bad edges than scored halves")
    if refill_verified != (bad == 0):
        raise ValueError("DMA refill status contradicts failed edge count")
    hashes = {name: sha(run / name) for name in ARTIFACTS}
    if any(strict.get(field) != hashes[file] for field, file in
           (("raw_pcm_sha256", "dac.s16le"), ("raw_dma_sha256", "dma.jsonl"))):
        raise ValueError("strict scorer does not bind actual artifacts")
    peak = number(metrics, "peak_us", 1)
    guard = number(metrics, "guard_activations")
    xruns = number(metrics, "firmware_xruns")
    return dict(case, classification="discovery-only", load_evidence=load,
                load_verified=True, dma_witness_complete=True,
                dma_refill_verified=refill_verified,
                dma_scored_halves=halves, witness_end_tick=end_tick,
                witness_clock_hz=2880000000, peak_us=peak, guard_activations=guard,
                firmware_xruns=xruns, dma_failed_edge_count=bad,
                meets_screen_bar=peak <= 10809 and not (guard or xruns or bad),
                artifacts_sha256=hashes)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for opt in ("case", "stage", "replay", "strict", "scorer", "scratch", "output", "elf", "runner", "fixture"):
        p.add_argument("--" + opt, type=Path, required=True)
    p.add_argument("--abuf", required=True)
    a = p.parse_args()
    case = obj(a.case)
    if case.get("model") not in ("elite", "pro") or not case.get("case"):
        raise ValueError("invalid case/model")
    for k in ("duration_ms", "phase_ms", "min_halves"):
        number(case, k, 0 if k == "phase_ms" else 1)
    sources = {k: getattr(a, k).resolve(strict=True)
               for k in ("elf", "runner", "fixture", "stage", "replay", "strict", "scorer")}
    pins = {k + "_sha256": sha(v) for k, v in sources.items()}
    for k in ("elf", "runner", "fixture"):
        if case.get(k + "_sha256") != pins[k + "_sha256"]:
            raise ValueError(f"{k} pin mismatch")
    case.update(pins)
    if a.output.exists():
        raise FileExistsError("receipt already exists; use fresh receipt path")
    with tempfile.TemporaryDirectory(prefix="dnbox-discovery-", dir=a.scratch) as tmp:
        run = Path(tmp)
        env = dict(os.environ, DN_SCREEN_CASE=str(a.case.resolve()),
                   **{"DN_SCREEN_" + k.upper(): str(v) for k, v in sources.items()})
        for key in ("stage", "replay"):
            subprocess.run([str(sources[key]), str(run)], env=env, check=True)
        strict = json.loads(subprocess.check_output([
            "python3", str(sources["strict"]), str(run / "dma.jsonl"), str(run / "dac.s16le"),
            a.abuf, str(case["duration_ms"]), "--scorer", str(sources["scorer"])
        ], text=True))
        receipt = evaluate(run, case, strict)
        # Create temporary file in output directory, then publish without overwriting.
        with tempfile.NamedTemporaryFile(mode="w", dir=a.output.parent, delete=False) as f:
            tmp_receipt = Path(f.name)
            json.dump(receipt, f, sort_keys=True)
            f.write("\n")
        try:
            os.link(tmp_receipt, a.output)
        finally:
            tmp_receipt.unlink()

if __name__ == "__main__":
    main()
