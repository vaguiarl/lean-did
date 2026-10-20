"""Behavioral checks for the distributable finite-calendar skill."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents" / "skills" / "lean-did"
SPEC = importlib.util.spec_from_file_location("lean_did_verifier", SKILL / "scripts" / "verify_design.py")
verifier = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verifier)


def fixture(name="card-krueger.json"):
    return json.loads((SKILL / "examples" / name).read_text())


def pinned_lean_available():
    if not shutil.which("lean"):
        return False
    try:
        # Checking elan's local inventory avoids a test-triggered compiler download.
        installed = subprocess.run(["elan", "toolchain", "list"], capture_output=True,
                                   text=True, timeout=5, check=False)
        pin = (SKILL / "lean" / "lean-toolchain").read_text().strip()
        return installed.returncode == 0 and pin in installed.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False


class SchemaTests(unittest.TestCase):
    def assert_invalid(self, design):
        with self.assertRaises(verifier.DesignError):
            verifier.validate_design(design)

    def test_rejects_malformed_or_unsupported_declarations(self):
        mutations = [
            lambda d: d.update(anticipation=True),
            lambda d: d.update(anticipation=-1),
            lambda d: d.update(anticipation=0.5),
            lambda d: d.update(design_family="reversible"),
            lambda d: d.update(schema_version="2"),
            lambda d: d.update(cohorts={}),
            lambda d: d.update(targets=[]),
            lambda d: d.update(provenance="a paper"),
            lambda d: d.update(assumptions={}),
            lambda d: d.update(audit_level="causal_truth"),
            lambda d: d.update(weights="ignored?"),
            lambda d: d["cohorts"][0].update(adoption=True),
            lambda d: d["cohorts"][0].update(observed=[0, True]),
            lambda d: d["cohorts"][0].update(observed=[0, 0]),
            lambda d: d["cohorts"][0].update(id=" "),
            lambda d: d["cohorts"][0].update(id="\ud800"),
            lambda d: d["cohorts"][1].update(id="NJ"),
            lambda d: d["targets"][0].update(cohort="absent"),
            lambda d: d["targets"][0].update(baseline=False),
            lambda d: d["targets"].append(copy.deepcopy(d["targets"][0])),
        ]
        for i, mutate in enumerate(mutations):
            with self.subTest(mutation=i):
                design = fixture()
                mutate(design)
                self.assert_invalid(design)

    def test_rejects_duplicate_json_keys_and_nonstandard_constants(self):
        for raw in (b'{"schema_version":"0.1","schema_version":"0.2"}', b'{"x":NaN}', b'{"x":1e9999}'):
            with self.subTest(raw=raw), self.assertRaises(verifier.DesignError):
                verifier.load_design(raw)

    def test_preserves_paper_premises_without_automatic_failure(self):
        design = fixture()
        design["audit_level"] = "paper"
        design["assumptions"] = [{"name": "parallel_trends", "evidence": "author_reported"}]
        validated = verifier.load_design(json.dumps(design).encode())
        self.assertEqual(validated["assumptions"], design["assumptions"])
        self.assertEqual(verifier.propose(validated)[0]["status"], "eligible_controls_found")

    def test_invalid_targets_are_results_not_dropped_or_parse_errors(self):
        design = verifier.validate_design(fixture("staggered.json"))
        results = verifier.propose(design)
        self.assertEqual(len(results), 36)
        self.assertEqual(sum(len(r["comparators"]) for r in results), 98)
        self.assertEqual(sum(r["status"] == "invalid_target" for r in results), 3)
        self.assertEqual(results[-1]["target_diagnostic_reasons"], ["target_period_unobserved"])

    def test_future_adopter_is_excluded_at_anticipation_boundary(self):
        design = fixture("unsafe-control.json")
        at_boundary = verifier.propose(design)[0]
        self.assertTrue(at_boundary["target_valid"])
        self.assertEqual(at_boundary["status"], "no_eligible_controls")
        self.assertIn("control_period_in_treatment_or_anticipation_window",
                      at_boundary["candidates"][1]["diagnostic_reasons"])
        design["targets"][0]["period"] = 3
        before_boundary = verifier.propose(design)[0]
        self.assertEqual(before_boundary["comparators"], ["soon"])

    def test_never_treated_target_and_unsafe_baseline_rejected(self):
        design = fixture()
        design["targets"][0]["cohort"] = "PA"
        self.assertIn("target_never_treated", verifier.propose(design)[0]["target_diagnostic_reasons"])
        design = fixture()
        design["targets"][0]["baseline"] = 2
        self.assertIn("target_baseline_in_treatment_or_anticipation_window",
                      verifier.propose(design)[0]["target_diagnostic_reasons"])

    def test_axiom_audit_rejects_unapproved_or_missing_reports(self):
        with self.assertRaises(RuntimeError):
            verifier.audit_axioms("'test' depends on axioms: [sorryAx]", ["test"])
        with self.assertRaises(RuntimeError):
            verifier.audit_axioms("", ["test"])
        self.assertEqual(verifier.audit_axioms("'test' does not depend on any axioms", ["test"]), [])


class OperationalTests(unittest.TestCase):
    def test_missing_compiler_writes_unverified_certificate_and_preserves_annotations(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "run"
            cert, code = verifier.run_verification(SKILL / "examples" / "card-krueger.json", out,
                                                 lean_executable="/nonexistent/lean-did-test-compiler")
            self.assertEqual(code, 2)
            self.assertEqual(cert["status"], "toolchain_unavailable")
            self.assertFalse(cert["kernel_checked"])
            self.assertFalse(cert["finite_structure_verified"])
            self.assertFalse(cert["targets"][0]["kernel_checked"])
            self.assertFalse(cert["source_annotations"]["validated"])
            self.assertTrue(cert["source_annotations"]["assumptions"])
            self.assertEqual(json.loads((out / "certificate.json").read_text()), cert)
            self.assertEqual(cert["artifacts_sha256"]["input.json"],
                             verifier._sha256(SKILL / "examples" / "card-krueger.json"))

    def test_failed_compiler_cannot_pass(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(verifier.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess(["lean"], 1, "", "compiler failed")
            cert, code = verifier.run_verification(SKILL / "examples" / "card-krueger.json", Path(temp) / "run")
            self.assertEqual(code, 2)
            self.assertEqual(cert["status"], "lean_failed")
            self.assertFalse(cert["finite_structure_verified"])

    def test_malformed_input_is_recorded_without_running_lean(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(verifier.subprocess, "run") as run:
            source = Path(temp) / "bad.json"
            source.write_text('{"not":"supported"}')
            cert, code = verifier.run_verification(source, Path(temp) / "run")
            self.assertEqual(code, 2)
            self.assertEqual(cert["status"], "invalid_input")
            self.assertFalse(cert["kernel_checked"])
            run.assert_not_called()

    def test_timeout_is_unverified(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(verifier.subprocess, "run") as run:
            run.side_effect = subprocess.TimeoutExpired(["lean"], 1)
            cert, code = verifier.run_verification(SKILL / "examples" / "card-krueger.json", Path(temp) / "run", timeout=1)
            self.assertEqual(code, 2)
            self.assertEqual(cert["status"], "lean_timeout")
            self.assertFalse(cert["kernel_checked"])

    def test_existing_output_and_skill_directory_cannot_be_mutated(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            marker = out / "marker"
            marker.write_text("preserve")
            with self.assertRaises(ValueError):
                verifier.run_verification(SKILL / "examples" / "card-krueger.json", out)
            self.assertEqual(marker.read_text(), "preserve")
        with self.assertRaises(ValueError):
            verifier.run_verification(SKILL / "examples" / "card-krueger.json", SKILL / "bad-output")
        self.assertFalse((SKILL / "bad-output").exists())


@unittest.skipUnless(pinned_lean_available(), "pinned Lean toolchain is not installed")
class LeanIntegrationTests(unittest.TestCase):
    def test_supported_full_and_unsafe_examples(self):
        scenarios = [
            ("card-krueger.json", 0, 1, 1),
            ("staggered-supported.json", 0, 33, 98),
            ("staggered.json", 1, 36, 98),
            ("unsafe-control.json", 1, 1, 0),
        ]
        with tempfile.TemporaryDirectory() as temp:
            for i, (name, expected_code, cells, links) in enumerate(scenarios):
                with self.subTest(example=name):
                    cert, code = verifier.run_verification(SKILL / "examples" / name, Path(temp) / str(i))
                    self.assertEqual(code, expected_code, cert.get("error"))
                    self.assertTrue(cert["kernel_checked"])
                    self.assertEqual(cert["finite_structure_verified"], expected_code == 0)
                    self.assertEqual(cert["counts"]["target_cells"], cells)
                    self.assertEqual(cert["counts"]["eligible_links"], links)
                    self.assertEqual(cert["causal_identification"], "not_formalized")
                    self.assertTrue(set(cert["axioms_reported"]) <= verifier.ALLOWED_AXIOMS)

    def test_lean_rejects_tampered_python_comparator_proposal(self):
        design = fixture("unsafe-control.json")
        results = verifier.propose(design)
        results[0]["comparators"] = ["soon"]
        with tempfile.TemporaryDirectory() as temp, patch.object(verifier, "propose", return_value=results):
            cert, code = verifier.run_verification(SKILL / "examples" / "unsafe-control.json", Path(temp) / "run")
            self.assertEqual(code, 2)
            self.assertEqual(cert["status"], "lean_failed")
            self.assertFalse(cert["kernel_checked"])
            self.assertFalse(cert["finite_structure_verified"])

    def test_unicode_and_negative_dates_are_safely_encoded(self):
        design = fixture()
        design["cohorts"] = [
            {"id": 'τ"\n#eval 123', "adoption": -1, "observed": [-2, 0]},
            {"id": "比較", "adoption": None, "observed": [-2, 0]},
        ]
        design["targets"] = [{"cohort": design["cohorts"][0]["id"], "baseline": -2, "period": 0}]
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "input.json"
            source.write_text(json.dumps(design))
            cert, code = verifier.run_verification(source, Path(temp) / "run")
            self.assertEqual(code, 0, cert.get("error"))
            self.assertTrue(cert["kernel_checked"])
            self.assertEqual(cert["targets"][0]["comparators"], ["比較"])


if __name__ == "__main__":
    unittest.main()
