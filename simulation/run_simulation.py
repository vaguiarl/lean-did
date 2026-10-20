#!/usr/bin/env python3
"""Reproduce a finite-population staggered DiD design and Lean certificates.

Only Python's standard library and the repository's pinned Lean toolchain are
required. Generated microdata are synthetic and contain known potential outcomes.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import time
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261020
YEARS = tuple(range(2000, 2027))
ADOPTIONS = (2006, 2009, 2012, 2015, 2018, 2021)
UNITS_PER_COHORT = 40
ANTICIPATION = 1
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_cohorts() -> list[dict[str, Any]]:
    cohorts = []
    for stratum in range(2):
        for k, adoption in enumerate((*ADOPTIONS, None, None)):
            suffix = str(adoption) if adoption is not None else ("never" if k == 6 else "never_late")
            observed = [year for year in YEARS
                        if not (adoption == 2012 and year < 2007)
                        and not (k == 7 and year < 2014)
                        and not (adoption == 2015 and year == 2019)]
            cohorts.append({"id": f"s{stratum}_{suffix}", "stratum": stratum,
                            "adoption": adoption, "adoption_index": k,
                            "observed": observed})
    return cohorts


def trend(stratum: int, year: int) -> int:
    d = year - YEARS[0]
    return 2 * d * d + 5 * d + 3 * (d % 4) + stratum * (3 * d * d + 2 * d)


def treatment_effect(cohort: dict[str, Any], year: int, covariate: int) -> int:
    adoption = cohort["adoption"]
    if adoption is None or year < adoption - ANTICIPATION:
        return 0
    k, s = cohort["adoption_index"], cohort["stratum"]
    if year == adoption - 1:
        return 6 + 2 * k + s + covariate
    h = year - adoption
    return 8 + 7 * k + 5 * s + 4 * (h + 1) + h * h + (h + 1) * covariate


def generate_rows(cohorts: list[dict[str, Any]], seed: int = SEED) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    rows = []
    for cohort in cohorts:
        # Covariates and time-varying disturbances occur in +/- pairs, so each
        # complete cohort-time cell has exactly zero mean for these terms.
        unit_data = []
        for pair in range(UNITS_PER_COHORT // 2):
            x = rng.randint(1, 5)
            for sign in (1, -1):
                unit_data.append((f"{cohort['id']}_u{len(unit_data):02d}",
                                  sign * x, rng.randint(-200, 200)))
        for year in YEARS:
            noises = []
            for pair in range(UNITS_PER_COHORT // 2):
                noise = rng.randint(-12, 12)
                noises.extend((noise, -noise))
            for (uid, x, alpha), noise in zip(unit_data, noises):
                effect = treatment_effect(cohort, year, x)
                y0 = alpha + trend(cohort["stratum"], year) + noise
                observed = year in cohort["observed"]
                rows.append({"unit_id": uid, "cohort": cohort["id"],
                             "stratum": cohort["stratum"], "year": year,
                             "adoption": cohort["adoption"], "baseline_covariate": x,
                             "unit_fixed_effect": alpha, "common_stratum_trend": trend(cohort["stratum"], year),
                             "paired_noise": noise, "observed": int(observed),
                             "treatment_active": int(cohort["adoption"] is not None and year >= cohort["adoption"]),
                             "anticipation_active": int(cohort["adoption"] is not None and year == cohort["adoption"] - 1),
                             "y_untreated": y0, "effect_own_adoption": effect,
                             "y_under_own_adoption": y0 + effect,
                             "y_observed": y0 + effect if observed else ""})
    return rows


def make_designs(cohorts: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    designs, requested = [], []
    for s in range(2):
        pool = [c for c in cohorts if c["stratum"] == s]
        targets = []
        for cohort in pool:
            if cohort["adoption"] is None:
                continue
            for baseline in (cohort["adoption"] - 2, cohort["adoption"] - 3):
                for horizon in range(10):
                    period = cohort["adoption"] + horizon
                    reasons = []
                    if baseline not in cohort["observed"]:
                        reasons.append("target_baseline_unobserved")
                    if period not in cohort["observed"]:
                        reasons.append("target_period_unobserved")
                    target = {"cohort": cohort["id"], "baseline": baseline, "period": period}
                    requested.append({**target, "stratum": s, "horizon": horizon,
                                      "supported": not reasons, "reasons": reasons})
                    if not reasons:
                        targets.append(target)
        designs.append({"schema_version": "0.1", "design_family": "binary_absorbing",
                        "audit_level": "simulation", "anticipation": ANTICIPATION,
                        "cohorts": [{k: c[k] for k in ("id", "adoption", "observed")} for c in pool],
                        "targets": targets,
                        "provenance": [{"kind": "synthetic", "seed": SEED,
                                        "description": "Explicit within-stratum candidate pool; full requested targets and exclusions retained separately."}],
                        "assumptions": [{"name": "within_stratum_parallel_untreated_mean_changes", "status": "constructed_in_simulation",
                                         "evidence": "Unit fixed effects, shared stratum trend, paired zero-mean disturbances.",
                                         "how_checked": "Python checks row formulas and pairing; Lean checks untreated cohort-sum changes for every clean comparison."},
                                        {"name": "one_period_anticipation_bound", "status": "constructed_in_simulation",
                                         "evidence": "Individual treatment-effect formula is zero before adoption minus one.",
                                         "how_checked": "Python checks all generated rows; Lean checks zero individual effects in each clean target baseline and control cell."},
                                        {"name": "no_interference", "status": "constructed_in_simulation",
                                         "evidence": "Each outcome formula depends on its own unit, cohort, stratum and period.",
                                         "how_checked": "Established by the simulation definition; no separate universal no-interference theorem is formalized."}]})
    return designs, requested


def eligible(target: dict[str, Any], control: dict[str, Any], baseline: int, period: int) -> bool:
    adoption = target["adoption"]
    return (adoption is not None and baseline + ANTICIPATION < adoption <= period
            and baseline in target["observed"] and period in target["observed"]
            and target["id"] != control["id"] and target["stratum"] == control["stratum"]
            and baseline in control["observed"] and period in control["observed"]
            and (control["adoption"] is None or period + ANTICIPATION < control["adoption"]))


def index_cells(rows: list[dict[str, Any]]) -> dict[tuple[str, int], list[dict[str, Any]]]:
    cells: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for row in rows:
        if row["observed"]:
            cells.setdefault((row["cohort"], row["year"]), []).append(row)
    return cells


def contrast(cells: dict, target: str, control: str, baseline: int, period: int) -> tuple[int, int]:
    values = [cells[(cohort, year)] for cohort, year in
              ((target, period), (target, baseline), (control, period), (control, baseline))]
    if any(len(cell) != UNITS_PER_COHORT for cell in values):
        raise ValueError("A comparison must use complete equal-size cohort-time cells")
    sums = [sum(row["y_observed"] for row in cell) for cell in values]
    did_sum = sums[0] - sums[1] - sums[2] + sums[3]
    effect_sum = sum(row["effect_own_adoption"] for row in values[0])
    return did_sum, effect_sum


def enumerate_clean(designs: list[dict], cohorts: list[dict], cells: dict) -> list[dict[str, Any]]:
    by_id = {c["id"]: c for c in cohorts}
    clean = []
    for design in designs:
        for target in design["targets"]:
            for control in design["cohorts"]:
                c = by_id[control["id"]]
                if not eligible(by_id[target["cohort"]], c, target["baseline"], target["period"]):
                    continue
                did_sum, effect_sum = contrast(cells, target["cohort"], c["id"], target["baseline"], target["period"])
                if did_sum != effect_sum:
                    raise AssertionError("Constructed clean comparison failed its known finite ATT")
                clean.append({"index": len(clean), **target, "control": c["id"],
                              "stratum": c["stratum"], "did_numerator": did_sum,
                              "known_att_numerator": effect_sum, "denominator": UNITS_PER_COHORT})
    return clean


def make_stress_cases(cohorts: list[dict], cells: dict) -> list[dict[str, Any]]:
    by_id = {c["id"]: c for c in cohorts}
    definitions = [
        ("anticipating_control", "s0_2006", "s0_2009", 2004, 2008,
         "control_period_in_treatment_or_anticipation_window"),
        ("already_treated_control", "s0_2012", "s0_2006", 2010, 2014,
         "control_baseline_and_period_treated"),
        ("missing_control_baseline", "s0_2018", "s0_never_late", 2013, 2020,
         "control_baseline_unobserved"),
        ("cross_stratum_control", "s0_2006", "s1_never", 2004, 2008,
         "outside_explicit_within_stratum_candidate_pool"),
    ]
    results = []
    for name, target, control, baseline, period, reason in definitions:
        item = {"name": name, "cohort": target, "control": control,
                "baseline": baseline, "period": period, "reason": reason,
                "eligible_under_simulation_contract": eligible(by_id[target], by_id[control], baseline, period),
                "realized_bias_numerator": None, "denominator": UNITS_PER_COHORT}
        if (control, baseline) in cells:
            did_sum, effect_sum = contrast(cells, target, control, baseline, period)
            item.update(did_numerator=did_sum, known_att_numerator=effect_sum,
                        realized_bias_numerator=did_sum - effect_sum)
            if did_sum == effect_sum:
                raise AssertionError(f"Chosen stress case {name} did not exhibit its intended bias")
        results.append(item)
    return results


def lean_list(values: list[int]) -> str:
    return "[" + ", ".join(str(v) if v >= 0 else f"({v})" for v in values) + "]"


def generate_finite_lean(cells: dict, clean: list[dict], stress: list[dict]) -> str:
    """Serialize observed unit outcomes, never Python-computed cell means."""
    lines = ["import Std", "namespace LeanDidSimulationFinite", "set_option maxRecDepth 100000",
             "set_option maxHeartbeats 0", ""]
    cell_names = {}
    for i, ((cohort, year), rows) in enumerate(sorted(cells.items())):
        name = f"cell_{i}"
        cell_names[(cohort, year)] = name
        lines.extend([f"-- {cohort}, {year}: all {len(rows)} observed unit outcomes, in CSV order.",
                      f"def {name} : List Int := {lean_list([r['y_observed'] for r in rows])}",
                      f"def {name}_untreated : List Int := {lean_list([r['y_untreated'] for r in rows])}",
                      f"def {name}_effect : List Int := {lean_list([r['effect_own_adoption'] for r in rows])}",
                      f"theorem {name}_decomposition : {name}.length = 40 ∧ {name}_untreated.length = 40 ∧ {name}_effect.length = 40 ∧ {name} = List.zipWith (fun (y0 effect : Int) => y0 + effect) {name}_untreated {name}_effect := by decide",
                      f"#print axioms {name}_decomposition"])
    lines.append("")
    comparisons = []
    for item in clean:
        i, target, control, b, t = item["index"], item["cohort"], item["control"], item["baseline"], item["period"]
        effect_name = f"{cell_names[(target, t)]}_effect"
        target_post, target_base, control_post, control_base = (
            cell_names[key] for key in ((target, t), (target, b), (control, t), (control, b)))
        lines.extend([f"-- comparison {i}: {target} against {control}, baseline {b}, target {t}",
                      f"theorem clean_comparison_{i}_premises :",
                      f"    ({target_post}_untreated.sum - {target_base}_untreated.sum = {control_post}_untreated.sum - {control_base}_untreated.sum) ∧",
                      f"    {target_base}_effect = List.replicate 40 (0 : Int) ∧",
                      f"    {control_base}_effect = List.replicate 40 (0 : Int) ∧",
                      f"    {control_post}_effect = List.replicate 40 (0 : Int) := by decide",
                      f"#print axioms clean_comparison_{i}_premises"])
        expression = f"(({cell_names[(target, t)]}.sum - {cell_names[(target, b)]}.sum) - ({cell_names[(control, t)]}.sum - {cell_names[(control, b)]}.sum))"
        lines.extend([f"theorem clean_comparison_{i} : {expression} = {effect_name}.sum := by decide",
                      f"#print axioms clean_comparison_{i}"])
        comparisons.append(f"clean_comparison_{i}")
    for i, item in enumerate(stress):
        if item["realized_bias_numerator"] is None:
            continue
        target, control, b, t = (item[k] for k in ("cohort", "control", "baseline", "period"))
        effect = lean_list([r["effect_own_adoption"] for r in cells[(target, t)]])
        expression = f"(({cell_names[(target, t)]}.sum - {cell_names[(target, b)]}.sum) - ({cell_names[(control, t)]}.sum - {cell_names[(control, b)]}.sum))"
        lines.extend([f"-- Realized counterexample: {item['name']}; this is not a claim about every invalid comparison.",
                      f"theorem stress_comparison_{i}_biased : {expression} ≠ ({effect} : List Int).sum := by decide",
                      f"#print axioms stress_comparison_{i}_biased"])
    lines.extend(["end LeanDidSimulationFinite", ""])
    return "\n".join(lines)


def audit_axioms(log: str, expected: list[str]) -> list[str]:
    reports: dict[str, set[str]] = {}
    for name, deps in re.findall(r"'([^']+)' depends on axioms: \[([^\]]*)\]", log):
        reports[name] = {x.strip() for x in deps.split(",") if x.strip()}
    for name in re.findall(r"'([^']+)' does not depend on any axioms", log):
        reports[name] = set()
    if set(expected) - reports.keys():
        raise RuntimeError("Lean log is missing expected axiom reports")
    dependencies = set().union(*(reports[name] for name in expected))
    if dependencies - ALLOWED_AXIOMS:
        raise RuntimeError(f"Unexpected axiom dependencies: {dependencies - ALLOWED_AXIOMS}")
    return sorted(dependencies)


def run_lean(output: Path, designs: list[dict], clean: list[dict], stress: list[dict], observed_cell_count: int) -> dict[str, Any]:
    started = time.monotonic()
    if not shutil.which("lean"):
        raise RuntimeError("Lean is required for the default run; install the pinned toolchain or use --skip-lean")
    toolchain = (ROOT / "verification/lean-toolchain").read_text().strip()
    if not re.fullmatch(r"leanprover/lean4:v\d+\.\d+\.\d+", toolchain):
        raise RuntimeError("The verification toolchain must be pinned to an exact stable Lean release")
    local_toolchain = output / "lean-toolchain"
    local_toolchain.write_text(toolchain + "\n")
    compiler = ["lean", "+" + toolchain]
    version_run = subprocess.run(compiler + ["--version"], cwd=output, capture_output=True,
                                 text=True, timeout=30, check=True)
    version = version_run.stdout.strip()
    if not re.search(rf"\bversion {re.escape(toolchain.split(':v', 1)[1])}(?:[, )]|$)", version):
        raise RuntimeError("Lean executable does not match the pinned toolchain")
    logs, dependencies = {}, set()
    for label, source, expected in [
        ("KnownDGP", ROOT / "simulation/KnownDGP.lean", [f"LeanDidSimulation.{n}" for n in
          ("clean_did_identity", "contaminated_control_identity", "differential_trend_identity")]),
        ("FinitePopulation", output / "FinitePopulation.lean",
         [f"LeanDidSimulationFinite.cell_{i}_decomposition" for i in range(observed_cell_count)] +
         [f"LeanDidSimulationFinite.clean_comparison_{i}{suffix}" for i in range(len(clean)) for suffix in ("_premises", "")] +
         [f"LeanDidSimulationFinite.stress_comparison_{i}_biased" for i, item in enumerate(stress)
          if item["realized_bias_numerator"] is not None]),
    ]:
        source_text = source.read_text()
        if re.search(r"\b(sorry|sorryAx|native_decide|axiom)\b", source_text):
            raise RuntimeError("A simulation proof contains a forbidden proof construct")
        completed = subprocess.run(compiler + [str(source.resolve())], cwd=output,
                                   capture_output=True, text=True, timeout=300)
        log = completed.stdout + completed.stderr
        (output / f"{label}.lean.log").write_text(log)
        if completed.returncode:
            raise RuntimeError(f"{label} Lean compilation failed; see {output / (label + '.lean.log')}")
        dependencies.update(audit_axioms(log, expected))
        logs[label] = {"theorems": len(expected), "log_sha256": sha256(output / f"{label}.lean.log")}
    structural = []
    script = ROOT / ".agents/skills/lean-did/scripts/verify_design.py"
    for s in range(len(designs)):
        verification_output = output / f"stratum-{s}-verification"
        completed = subprocess.run([sys.executable, str(script), str(output / f"design-stratum-{s}.json"),
                                    "--output-dir", str(verification_output)], capture_output=True,
                                   text=True, cwd=ROOT, timeout=300)
        (output / f"stratum-{s}-verification.log").write_text(completed.stdout + completed.stderr)
        if completed.returncode:
            raise RuntimeError(f"Stratum {s} structural verification failed; see generated log")
        certificate = json.loads((verification_output / "certificate.json").read_text())
        if not certificate.get("kernel_checked") or not certificate.get("finite_structure_verified"):
            raise RuntimeError(f"Stratum {s} did not produce a passing kernel-checked certificate")
        structural_dependencies = set(certificate.get("axioms_reported", []))
        if structural_dependencies - ALLOWED_AXIOMS:
            raise RuntimeError("Structural certificate reports unexpected axiom dependencies")
        dependencies.update(structural_dependencies)
        structural_links = {(target["cohort"], control, target["baseline"], target["period"])
                            for target in certificate["targets"] for control in target["comparators"]}
        finite_links = {(item["cohort"], item["control"], item["baseline"], item["period"])
                        for item in clean if item["stratum"] == s}
        if structural_links != finite_links:
            raise RuntimeError("Structural comparator certificate and finite-outcome proof cover different comparisons")
        structural.append({"stratum": s, "certificate": f"stratum-{s}-verification/certificate.json",
                           "certificate_sha256": sha256(verification_output / "certificate.json"),
                           "status": certificate.get("status"), "kernel_checked": certificate.get("kernel_checked"),
                           "matches_finite_comparison_set": True, "eligible_links": len(structural_links)})
    return {"kernel_checked": True, "toolchain": toolchain, "lean_version": version,
            "axiom_dependencies": sorted(dependencies), "formal_checks": logs,
            "structural_certificates": structural,
            "verification_seconds": round(time.monotonic() - started, 3)}


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(output: Path, skip_lean: bool = False, seed: int = SEED) -> dict[str, Any]:
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise RuntimeError("Output directory must be new or empty; existing run bundles are preserved")
    source_hashes = {"simulation/run_simulation.py": sha256(Path(__file__)),
                     "simulation/KnownDGP.lean": sha256(ROOT / "simulation/KnownDGP.lean"),
                     "verification/lean-toolchain": sha256(ROOT / "verification/lean-toolchain")}
    cohorts = make_cohorts()
    rows = generate_rows(cohorts, seed)
    cells = index_cells(rows)
    designs, requested = make_designs(cohorts)
    clean = enumerate_clean(designs, cohorts, cells)
    stress = make_stress_cases(cohorts, cells)
    write_csv(output / "microdata.csv", rows)
    write_csv(output / "clean-comparisons.csv", clean)
    write_json(output / "requested-targets.json", requested)
    write_json(output / "stress-cases.json", stress)
    for s, design in enumerate(designs):
        # The actual generation seed is recorded even for test variants.
        design["provenance"][0]["seed"] = seed
        write_json(output / f"design-stratum-{s}.json", design)
    finite_source = generate_finite_lean(cells, clean, stress)
    (output / "FinitePopulation.lean").write_text(finite_source)
    supported = [item for item in requested if item["supported"]]
    distinct_effect_cells = {(item["cohort"], item["period"]) for item in supported}
    mean_effects = [sum(r["effect_own_adoption"] for r in cells[key]) // UNITS_PER_COHORT
                    for key in distinct_effect_cells]
    manifest = {"name": "Complex finite-population staggered DiD demonstration",
                "seed": seed, "years": [min(YEARS), max(YEARS)], "strata": 2,
                "cohorts_per_stratum": 8, "adoption_years": list(ADOPTIONS),
                "units_per_cohort": UNITS_PER_COHORT, "anticipation_periods": ANTICIPATION,
                "requested_horizons": [0, 9], "baseline_offsets": [-2, -3],
                "observation_exceptions": ["2012 cohorts first observed in 2007",
                    "late never-treated cohorts first observed in 2014", "2015 cohorts unobserved in 2019"],
                "dgp": {"untreated_outcome": "unit_fixed_effect + common_stratum_trend + paired_noise",
                    "common_stratum_trend": "2*d^2 + 5*d + 3*(d mod 4) + stratum*(3*d^2 + 2*d), d=year-2000",
                    "pre_anticipation_effect": "0 for year < adoption-1; never-treated effect is always 0",
                    "anticipation_effect": "6 + 2*adoption_index + stratum + baseline_covariate",
                    "post_adoption_effect": "8 + 7*adoption_index + 5*stratum + 4*(h+1) + h^2 + (h+1)*baseline_covariate, h=year-adoption",
                    "pairing": "covariates and disturbances sum to zero within each complete 40-unit cohort-time cell",
                    "interference": "absent from individual outcome formula"},
                "scope": "Finite constructed population and explicit within-stratum candidate pools; no sampling-inference or empirical causal-validity certificate."}
    write_json(output / "manifest.json", manifest)
    verification = {"kernel_checked": False, "reason": "--skip-lean explicitly requested"}
    if not skip_lean:
        verification = run_lean(output, designs, clean, stress, len(cells))
    summary = {"seed": seed, "units": len(cohorts) * UNITS_PER_COHORT, "cohorts": len(cohorts),
               "strata": 2, "years": len(YEARS), "potential_outcome_rows": len(rows),
               "observed_rows": sum(r["observed"] for r in rows), "observed_cohort_time_cells": len(cells),
               "requested_baseline_target_cells": len(requested),
               "supported_baseline_target_cells": len(supported),
               "rejected_baseline_target_cells": len(requested) - len(supported),
               "distinct_supported_cohort_period_effects": len(distinct_effect_cells),
               "candidate_comparisons": sum(len(d["cohorts"]) * len(d["targets"]) for d in designs),
               "clean_comparisons": len(clean), "known_att_range": [min(mean_effects), max(mean_effects)],
               "finite_proof_counts": {"observed_cell_decompositions": len(cells),
                                       "comparison_premise_conjunctions": len(clean),
                                       "exact_recovery_equalities": len(clean),
                                       "realized_bias_inequalities": sum(item["realized_bias_numerator"] is not None for item in stress)},
               "python_exact_recovery": all(c["did_numerator"] == c["known_att_numerator"] for c in clean),
               "stress_cases": stress, "verification": verification,
               "files_sha256": {name: sha256(output / name) for name in
                    ("microdata.csv", "clean-comparisons.csv", "FinitePopulation.lean", "manifest.json",
                     "design-stratum-0.json", "design-stratum-1.json", "requested-targets.json", "stress-cases.json")},
               "sources_sha256": source_hashes,
               "source_translation_boundary": "Python generates and serializes the DGP and maps CSV rows to Lean literals. This translation is covered by source hashes and mapping tests, not itself formally verified. Lean checks the serialized finite values and declared candidate pools.",
               "interpretation": "Every supported within-stratum comparison recovers its known finite-population ATT in this constructed DGP. Completeness is only within the declared candidate pools. Alternative baselines are separate contrasts, not additional independent effects. No estimator optimality or sampling inference is established."}
    write_json(output / "simulation-summary.json", summary)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "artifacts/complex-simulation")
    parser.add_argument("--skip-lean", action="store_true", help="Generate and Python-check only; no verification certificate is claimed")
    args = parser.parse_args(argv)
    try:
        summary = run(args.output_dir, skip_lean=args.skip_lean)
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"Simulation failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({key: summary[key] for key in
          ("units", "observed_rows", "supported_baseline_target_cells", "clean_comparisons", "python_exact_recovery", "verification")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
