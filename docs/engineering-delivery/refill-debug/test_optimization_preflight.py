"""Offline pre-build contracts; archive fixtures come from the shipped inventory."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

try:
    from optimization_preflight import preflight
except ImportError:
    def preflight(*args, **kwargs):
        return {"decision": "unimplemented", "duplicates": [], "related": [], "warnings": []}

ROOT = Path(os.environ.get("DNBOX_SOURCE_ROOT", str(Path(__file__).resolve().parents[3])))
INVENTORY = Path("docs/engineering-delivery/s1-combined-20261202/dual-arrangement/three-minute-soak/wet-dependency-guard/combined-good/inventory/optimization-inventory.csv")
ARCHIVE = "docs/engineering-delivery/s1-combined-20261202/dual-arrangement/generic-control-outline/generic-control-outline.patch"


def brief():
    return {
        "hypothesis": "Move a newly measured serial control stall out of the deadline path",
        "evidence_refs": [ARCHIVE.replace("generic-control-outline.patch", "README.md"),
                          ARCHIVE.replace("generic-control-outline.patch", "pro-827-first-guard-spans.json")],
        "new_vs_prior": "Prior outlining changed placement; this measures and removes a serial dependency",
        "projected_exposed_critical_path_ms": 0.308,
        "gross_work_ms": 3.930,
        "required_deadline_savings_ms": 0.521,
        "same_work_falsifier": "Reject if identical replay event anchors and callback work do not save 0.521 ms",
    }


class PreflightTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / ARCHIVE).read_text()

    def check(self, raw=None, experiment=None):
        return preflight(self.raw if raw is None else raw,
                         brief() if experiment is None else experiment, ROOT)

    def different(self):
        return self.raw.replace("noinline", "noinline, cold")

    # Removing duplicate checks would incorrectly authorize this real archived attempt.
    def test_actual_archived_generic_control_outline_is_rejected(self):
        result = self.check()
        self.assertEqual(result["decision"], "reject_duplicate")
        match = next(x for x in result["duplicates"] if x["patch"] == ARCHIVE)
        self.assertEqual(match["match"], "exact_bytes")
        self.assertIn("firmware/src/dsp/s1c/s1c.c", match["source_targets"])

    def test_offset_and_context_change_remains_exact_delta_duplicate(self):
        result = self.check(self.raw.replace("-918,6 +918,16", "-1918,6 +1918,16").replace(" #define S1_MAX_KR S1C_KR", " // different unchanged context"))
        self.assertEqual(result["decision"], "reject_duplicate")
        self.assertTrue(any(x["match"] == "exact_delta" for x in result["duplicates"]))

    def test_whitespace_normalized_duplicate_is_rejected_even_with_hypothesis(self):
        result = self.check(self.raw.replace("voice_update_controls(s, v, 0, mono, ft);", "voice_update_controls( s,v,0,mono,ft );"))
        self.assertEqual(result["decision"], "reject_duplicate")
        self.assertTrue(any(x["match"] == "normalized_delta" for x in result["duplicates"]))

    def test_reflow_and_blank_delta_lines_remain_normalized_duplicates(self):
        variants = (
            self.raw.replace("+    voice_update_controls(s, v, 0, mono, ft);",
                             "+    voice_update_controls(s, v,\n+                          0, mono, ft);"),
            self.raw.replace("+    voice_update_controls(s, v, 0, mono, ft);",
                             "+\n+    voice_update_controls(s, v, 0, mono, ft);"),
        )
        for index, raw in enumerate(variants):
            with self.subTest(variant=index):
                result = self.check(raw)
                self.assertEqual(result["decision"], "reject_duplicate")
                self.assertTrue(any(x["match"] == "normalized_delta" for x in result["duplicates"]))

    def test_related_scope_requires_evidence_backed_new_hypothesis(self):
        b = brief()
        del b["new_vs_prior"]
        result = self.check(self.different(), b)
        self.assertEqual(result["decision"], "needs_hypothesis")
        prior = next(x for x in result["related"] if x["patch"] == ARCHIVE)
        self.assertIn("source_scope", prior["reasons"])
        self.assertIn("operations", prior["reasons"])
        self.assertIn(ARCHIVE.replace("generic-control-outline.patch", "README.md"), prior["comparison_refs"])
        self.assertIn(ARCHIVE.replace("generic-control-outline.patch", "pro-827-first-guard-spans.json"),
                      prior["comparison_refs"])

    def test_blanket_allow_and_nonexistent_evidence_cannot_override_related_work(self):
        for value in ([], ["missing-replay.json"], ["../../etc/passwd"]):
            with self.subTest(value=value):
                b = brief(); b["evidence_refs"] = value; b["allow_duplicate"] = True
                self.assertEqual(self.check(self.different(), b)["decision"], "needs_hypothesis")

    def test_supported_new_hypothesis_is_reviewable_not_proven_novel(self):
        result = self.check(self.different())
        self.assertEqual(result["decision"], "ready_for_review")
        self.assertFalse(result["semantic_novelty_proven"])
        self.assertEqual(result["timing"]["maximum_exposed_savings_ms"], 0.308)
        self.assertIn("impossible_deadline_budget", result["warnings"])
        self.assertEqual(result["timing"]["shortfall_ms"], 0.213)

    def test_only_gross_or_overlap_time_warns_and_cannot_satisfy_brief(self):
        b = brief(); del b["projected_exposed_critical_path_ms"]; b["overlap_ms"] = 3.622
        result = self.check(self.different(), b)
        self.assertEqual(result["decision"], "invalid_brief")
        self.assertIn("gross_or_overlap_only", result["warnings"])

    def test_invalid_timing_and_missing_same_work_falsifier_are_rejected(self):
        for field, value in (("projected_exposed_critical_path_ms", -1),
                             ("projected_exposed_critical_path_ms", float("nan")),
                             ("projected_exposed_critical_path_ms", True),
                             ("required_deadline_savings_ms", "0.521"),
                             ("same_work_falsifier", "")):
            with self.subTest(field=field, value=value):
                b = brief(); b[field] = value
                self.assertEqual(self.check(self.different(), b)["decision"], "invalid_brief")

    def test_feasible_exposed_budget_has_no_impossible_warning(self):
        b = brief(); b["required_deadline_savings_ms"] = 0.2
        result = self.check(self.different(), b)
        self.assertEqual(result["decision"], "ready_for_review")
        self.assertNotIn("impossible_deadline_budget", result["warnings"])

    def test_empty_or_unparseable_patch_fails_closed(self):
        for raw in ("", "not a diff"):
            self.assertEqual(self.check(raw)["decision"], "invalid_patch")

    def test_normalization_preserves_literals_and_operator_boundaries(self):
        # These are real inventory patches, not helper-generated signatures.
        examples = (
            ("docs/engineering-delivery/native-ble-prototype/llvm-combined-pro/protected-sram/dry-link.patch",
             '"native Bluetooth exceeds its non-executable RAM"',
             '"nativeBluetooth exceeds its non-executable RAM"'),
            ("docs/engineering-delivery/s1-combined-20261202/dual-arrangement/generic-tile/compact-xip.patch",
             "folded++;", "folded+ +;"),
        )
        for ref, old, new in examples:
            with self.subTest(ref=ref):
                raw = (ROOT / ref).read_text()
                self.assertIn(old, raw)
                self.assertEqual(self.check(raw)["decision"], "reject_duplicate")
                self.assertEqual(self.check(raw.replace(old, new))["decision"], "ready_for_review")

    def test_cli_returns_nonzero_json_without_invoking_compile(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "candidate.patch").write_text(self.raw)
            (p / "brief.json").write_text(json.dumps(brief()))
            run = subprocess.run([sys.executable, str(Path(__file__).with_name("optimization_preflight.py")),
                                  "--source-root", str(ROOT), "--patch", str(p / "candidate.patch"),
                                  "--brief", str(p / "brief.json")], text=True, capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertTrue(run.stdout.strip(), "preflight must emit a JSON result")
            self.assertEqual(json.loads(run.stdout)["decision"], "reject_duplicate")


if __name__ == "__main__":
    unittest.main()
