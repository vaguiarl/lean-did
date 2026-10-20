"""Meaningful finite-population checks independent of the generic CLI tests."""
import csv
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("lean_did_simulation", ROOT / "simulation/run_simulation.py")
simulation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(simulation)


class SimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cohorts = simulation.make_cohorts()
        cls.rows = simulation.generate_rows(cls.cohorts)
        cls.cells = simulation.index_cells(cls.rows)
        cls.designs, cls.requested = simulation.make_designs(cls.cohorts)
        cls.clean = simulation.enumerate_clean(cls.designs, cls.cohorts, cls.cells)

    def test_deterministic_seed_and_nontrivial_noise(self):
        self.assertEqual(self.rows, simulation.generate_rows(self.cohorts))
        self.assertNotEqual(self.rows, simulation.generate_rows(self.cohorts, simulation.SEED + 1))
        self.assertGreater(len({r["paired_noise"] for r in self.rows}), 20)

    def test_known_potential_outcomes_pairing_and_absorbing_paths(self):
        for row in self.rows:
            self.assertEqual(row["y_untreated"], row["unit_fixed_effect"] + row["common_stratum_trend"] + row["paired_noise"])
            self.assertEqual(row["y_under_own_adoption"], row["y_untreated"] + row["effect_own_adoption"])
            if row["adoption"] is None or row["year"] < row["adoption"] - 1:
                self.assertEqual(row["effect_own_adoption"], 0)
            self.assertEqual(row["treatment_active"], int(row["adoption"] is not None and row["year"] >= row["adoption"]))
            self.assertEqual(row["anticipation_active"], int(row["adoption"] is not None and row["year"] == row["adoption"] - 1))
            self.assertEqual(row["y_observed"], row["y_under_own_adoption"] if row["observed"] else "")
        for cell in self.cells.values():
            self.assertEqual(len(cell), 40)
            self.assertEqual(sum(row["baseline_covariate"] for row in cell), 0)
            self.assertEqual(sum(row["paired_noise"] for row in cell), 0)

    def test_all_clean_comparisons_equal_known_att_and_pool_is_exhaustive(self):
        self.assertGreater(len(self.clean), 500)
        by_id = {c["id"]: c for c in self.cohorts}
        expected = set()
        for design in self.designs:
            for target in design["targets"]:
                for control in design["cohorts"]:
                    c = by_id[control["id"]]
                    if simulation.eligible(by_id[target["cohort"]], c, target["baseline"], target["period"]):
                        expected.add((target["cohort"], c["id"], target["baseline"], target["period"]))
        actual = {(c["cohort"], c["control"], c["baseline"], c["period"]) for c in self.clean}
        self.assertEqual(expected, actual)
        for item in self.clean:
            did, att = simulation.contrast(self.cells, item["cohort"], item["control"], item["baseline"], item["period"])
            self.assertEqual(did, att)
            self.assertEqual(did, item["did_numerator"])
            target_post, target_base, control_post, control_base = [self.cells[(cohort, year)]
                for cohort, year in ((item["cohort"], item["period"]), (item["cohort"], item["baseline"]),
                                     (item["control"], item["period"]), (item["control"], item["baseline"]))]
            self.assertEqual(sum(r["y_untreated"] for r in target_post) - sum(r["y_untreated"] for r in target_base),
                             sum(r["y_untreated"] for r in control_post) - sum(r["y_untreated"] for r in control_base))
            for cell in (target_base, control_base, control_post):
                self.assertTrue(all(r["effect_own_adoption"] == 0 for r in cell))

    def test_unsupported_requested_targets_are_retained(self):
        supported = [r for r in self.requested if r["supported"]]
        rejected = [r for r in self.requested if not r["supported"]]
        self.assertEqual(len(self.requested), 240)
        self.assertGreater(len(rejected), 0)
        self.assertEqual(len(supported), sum(len(d["targets"]) for d in self.designs))
        self.assertTrue(all(r["reasons"] for r in rejected))
        self.assertTrue(any(r["period"] == 2019 and "2015" in r["cohort"] for r in rejected))

    def test_deliberate_bad_comparisons_are_rejected_and_realized_bias_is_nonzero(self):
        cases = simulation.make_stress_cases(self.cohorts, self.cells)
        self.assertEqual(len(cases), 4)
        for case in cases:
            self.assertFalse(case["eligible_under_simulation_contract"])
            if case["name"] == "missing_control_baseline":
                self.assertIsNone(case["realized_bias_numerator"])
            else:
                self.assertNotEqual(case["realized_bias_numerator"], 0)

    def test_serialized_csv_and_lean_source_preserve_unit_mapping(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            summary = simulation.run(output, skip_lean=True)
            with (output / "microdata.csv").open(newline="") as handle:
                serialized = list(csv.DictReader(handle))
            self.assertEqual(len(serialized), 640 * 27)
            self.assertEqual(len({(r["unit_id"], r["year"]) for r in serialized}), len(serialized))
            for original, saved in zip(self.rows, serialized):
                self.assertEqual(original["unit_id"], saved["unit_id"])
                self.assertEqual(str(original["y_observed"]), saved["y_observed"])
            self.assertFalse(summary["verification"]["kernel_checked"])
            lean_source = (output / "FinitePopulation.lean").read_text()
            lean_cells = re.findall(r"^def cell_(\d+) : List Int := \[([^\]]*)\]$", lean_source, re.MULTILINE)
            self.assertEqual(len(lean_cells), len(self.cells))
            csv_cells = {}
            for row in serialized:
                if row["observed"] == "1":
                    csv_cells.setdefault((row["cohort"], int(row["year"])), []).append(int(row["y_observed"]))
            for (index, literal), (_, values) in zip(lean_cells, sorted(csv_cells.items())):
                self.assertEqual([int(v) for v in re.findall(r"-?\d+", literal)], values)
            for lean_suffix, row_field in (("untreated", "y_untreated"), ("effect", "effect_own_adoption")):
                serialized_lists = re.findall(rf"^def cell_(\d+)_{lean_suffix} : List Int := \[([^\]]*)\]$", lean_source, re.MULTILINE)
                self.assertEqual(len(serialized_lists), len(self.cells))
                for (index, literal), (cell_key, cell_rows) in zip(serialized_lists, sorted(self.cells.items())):
                    expected_values = [r[row_field] for r in cell_rows]
                    self.assertEqual([int(v) for v in re.findall(r"-?\d+", literal)], expected_values)
            saved_summary = json.loads((output / "simulation-summary.json").read_text())
            self.assertEqual(saved_summary["clean_comparisons"], len(self.clean))
            before = (output / "simulation-summary.json").read_bytes()
            with self.assertRaisesRegex(RuntimeError, "new or empty"):
                simulation.run(output, skip_lean=True)
            self.assertEqual(before, (output / "simulation-summary.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
