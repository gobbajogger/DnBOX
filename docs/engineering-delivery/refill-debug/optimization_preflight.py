#!/usr/bin/env python3
"""Offline novelty triage before building an optimization experiment.

Usage: python3 optimization_preflight.py --source-root REPO --patch candidate.patch
    --brief brief.json

The brief requires hypothesis, evidence_refs (existing repository-relative files),
projected_exposed_critical_path_ms, required_deadline_savings_ms, and a
same_work_falsifier. Related attempts also require new_vs_prior. Optional
gross_work_ms and overlap_ms never count as deadline savings. Time is milliseconds
on the exposed serial critical path, not a sum of parallel DSP work.

Exit 0 means ready for HUMAN REVIEW, not semantic novelty or permission to build.
Exit 2 means blocked. This program does not compile, run an emulator, or mutate
source. Evidence references support review; their existence cannot prove a claim.
Only the shipped inventory is searched, so an unlisted attempt can be missed.
"""
import argparse
from collections import defaultdict
import csv
import importlib.util
import json
import math
from pathlib import Path
import re

INVENTORY = Path("docs/engineering-delivery/s1-combined-20261202/dual-arrangement/three-minute-soak/wet-dependency-guard/combined-good/inventory/optimization-inventory.csv")
# Preserve quoted contents, comments, and operator boundaries. Preprocessor lines
# are kept verbatim: whitespace can distinguish function and object macros.
TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|//[^\n]*|/\*.*?\*/|[A-Za-z_]\w*|\d+(?:\.\d*)?|>>=|<<=|\.\.\.|\+\+|--|->|&&|\|\||<<|>>|<=|>=|==|!=|\+=|-=|\*=|/=|%=|&=|\|=|\^=|##|[^\s]', re.DOTALL)
CALL = re.compile(r'\b([A-Za-z_]\w*)\s*\(')
NON_OPERATIONS = {"if", "for", "while", "switch", "sizeof", "defined", "__attribute__", "assert"}


def _parser(root):
    spec = importlib.util.spec_from_file_location("optimization_inventory", root / INVENTORY.parent / "optimization-inventory.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _normalized_delta(lines):
    groups = []
    for line in lines:
        if not groups or groups[-1][0] != line[0]:
            groups.append((line[0], []))
        groups[-1][1].append(line[1:])
    normalized = []
    for sign, bodies in groups:
        tokens = []
        ordinary = []
        directive = False
        for body in bodies:
            if directive or body.lstrip().startswith("#"):
                tokens.extend(("token", t) for t in TOKEN.findall("\n".join(ordinary)))
                ordinary = []
                tokens.append(("directive", body.strip()))
                directive = body.rstrip().endswith("\\")
            else:
                ordinary.append(body)
        tokens.extend(("token", t) for t in TOKEN.findall("\n".join(ordinary)))
        if tokens:
            normalized.append((sign, tokens))
    return normalized


def _signature(sections, parser, normalized=False):
    flat = defaultdict(list)
    for section in sections:
        flat[section["path"]].extend(section["delta"])
    if normalized:
        flat = {path: _normalized_delta(lines) for path, lines in flat.items()}
    return parser.key(sorted(flat.items()))


def _operations(sections):
    return set(CALL.findall("\n".join(s["context"] + "\n" + "\n".join(s["delta"]) for s in sections))) - NON_OPERATIONS


def _repo_file(root, ref):
    if not isinstance(ref, str) or not ref.strip() or Path(ref).is_absolute():
        return None
    path = (root / ref).resolve()
    return path if path.is_relative_to(root) and path.is_file() else None


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _duration(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def preflight(raw, brief, source_root):
    """Return public-safe triage with archive/source references, never source text."""
    root = Path(source_root).resolve()
    result = {"decision": "invalid_patch", "semantic_novelty_proven": False,
              "duplicates": [], "related": [], "warnings": [], "errors": [],
              "inventory_ref": INVENTORY.as_posix(), "timing": {}}
    try:
        parser = _parser(root)
        sections = parser.parse(raw)
        if not sections:
            result["errors"].append("candidate has no parsed code deltas")
            return result
        signature = _signature(sections, parser)
        normalized = _signature(sections, parser, True)
        paths = {s["path"] for s in sections}
        operations = _operations(sections)
        families = set(parser.targets(paths))
        with (root / INVENTORY).open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        if not rows:
            raise ValueError("empty shipped inventory")
        for row in rows:
            ref = row["patch"]
            archive = _repo_file(root, ref)
            if archive is None:
                raise ValueError("inventory patch missing or outside source root: " + ref)
            prior_raw = archive.read_text(errors="replace")
            prior = parser.parse(prior_raw)
            if not prior or _signature(prior, parser) != row["delta SHA-256"]:
                raise ValueError("inventory delta does not match archive: " + ref)
            source_targets = [p.strip() for p in row["source targets"].split(";") if p.strip()]
            entry = {"patch": ref, "source_targets": source_targets,
                     "delta_sha256": row["delta SHA-256"]}
            if raw == prior_raw:
                match = "exact_bytes"
            elif signature == row["delta SHA-256"]:
                match = "exact_delta"
            elif normalized == _signature(prior, parser, True):
                match = "normalized_delta"
            else:
                match = None
            if match:
                result["duplicates"].append(dict(entry, match=match))
            reasons = []
            if paths.intersection(source_targets):
                reasons.append("source_scope")
            common_operations = operations.intersection(_operations(prior))
            if common_operations:
                reasons.append("operations")
            if families.intersection(p.strip() for p in row["work families"].split(";")):
                reasons.append("work_family")
            if reasons:
                # Nearby reports expose previous comparisons without dumping any
                # code, audio, logs, firmware packages, or private local paths.
                reports = sorted(p.relative_to(root).as_posix() for p in archive.parent.iterdir()
                                 if p.is_file() and p.suffix in {".md", ".json", ".txt", ".csv"})
                result["related"].append(dict(entry, reasons=reasons,
                    operations=sorted(common_operations), comparison_refs=reports))
    except (OSError, ValueError, KeyError, ImportError) as exc:
        result["decision"] = "inventory_error"
        result["errors"].append(str(exc))
        return result

    if not isinstance(brief, dict):
        brief = {}
    exposed = brief.get("projected_exposed_critical_path_ms")
    needed = brief.get("required_deadline_savings_ms")
    for field in ("projected_exposed_critical_path_ms", "required_deadline_savings_ms"):
        if not _duration(brief.get(field)):
            result["errors"].append("required finite nonnegative milliseconds: " + field)
    if exposed is None and any(k in brief for k in ("gross_work_ms", "overlap_ms")):
        result["warnings"].append("gross_or_overlap_only")
    for field in ("gross_work_ms", "overlap_ms"):
        if field in brief and not _duration(brief[field]):
            result["errors"].append("invalid milliseconds: " + field)
    if _duration(exposed) and _duration(needed):
        result["timing"] = {"maximum_exposed_savings_ms": exposed,
                            "required_deadline_savings_ms": needed,
                            "shortfall_ms": round(max(0, needed - exposed), 9)}
        if needed > exposed:
            result["warnings"].append("impossible_deadline_budget")
        if _duration(brief.get("gross_work_ms")) and exposed > brief["gross_work_ms"]:
            result["warnings"].append("exposed_exceeds_gross_work")
    for field in ("hypothesis", "same_work_falsifier"):
        if not _text(brief.get(field)):
            result["errors"].append("required nonempty text: " + field)
    refs = brief.get("evidence_refs")
    evidence_ok = isinstance(refs, list) and bool(refs) and all(_repo_file(root, ref) for ref in refs)
    if not evidence_ok:
        result["errors"].append("evidence_refs must name existing repository files")
    if result["duplicates"]:
        result["decision"] = "reject_duplicate"
    elif result["related"] and (not _text(brief.get("new_vs_prior")) or not evidence_ok or not _text(brief.get("hypothesis"))):
        result["decision"] = "needs_hypothesis"
    elif result["errors"]:
        result["decision"] = "invalid_brief"
    else:
        result["decision"] = "ready_for_review"
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", required=True, type=Path)
    cli.add_argument("--patch", required=True, type=Path)
    cli.add_argument("--brief", required=True, type=Path)
    args = cli.parse_args()
    try:
        result = preflight(args.patch.read_text(), json.loads(args.brief.read_text()), args.source_root)
    except (OSError, ValueError) as exc:
        result = {"decision": "invalid_input", "errors": [str(exc)]}
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["decision"] == "ready_for_review" else 2


if __name__ == "__main__":
    raise SystemExit(main())
