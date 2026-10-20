#!/usr/bin/env python3
"""Propose and kernel-check finite DiD comparator lists using only Python's stdlib.

The Lean predicate is intentionally about declared calendars, not causal truth.
Run ``python3 verify_design.py design.json --output-dir /new/output/directory``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parents[1]
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
GENERIC_THEOREMS = [
    "LeanDidPilot.check_sound", "LeanDidPilot.discover_sound",
    "LeanDidPilot.discover_complete", "LeanDidPilot.discovered_future_adoption",
]
CHECKED_SCOPE = [
    "Nonnegative declared anticipation and supported target timing/observations",
    "Distinct declared target/control cohort identifiers",
    "Declared control observations at baseline and target period",
    "Declared control adoption strictly after each date plus anticipation",
    "Exact enumeration of all eligible cohorts within the supplied finite pool",
]
UNCHECKED_SCOPE = [
    "Faithfulness of paper, protocol, code, and data extraction",
    "Truth of treatment paths and the binary absorbing-treatment model",
    "Truth of no anticipation, parallel trends, overlap, and other causal assumptions",
    "Causal identification, potential outcomes, and estimation consistency",
    "Outcome scales, data quality, missingness, spillovers, covariate adjustment",
    "Estimator implementation, aggregation weights, uncertainty, and inference",
    "Optimality or superiority of an eligible comparison or design",
]


class DesignError(ValueError):
    """An input does not satisfy the supported declaration schema."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise DesignError(message)


def _keys(value: dict[str, Any], required: set[str], optional: set[str], path: str) -> None:
    missing = required - value.keys()
    unknown = value.keys() - required - optional
    _require(not missing, f"{path}: missing fields {sorted(missing)}")
    _require(not unknown, f"{path}: unsupported fields {sorted(unknown)}")


def validate_design(value: Any) -> dict[str, Any]:
    """Validate types and references; target timing is a checkable result, not a parse error."""
    _require(type(value) is dict, "design must be a JSON object")
    _keys(value, {"schema_version", "design_family", "anticipation", "cohorts", "targets"},
          {"provenance", "assumptions", "audit_level"}, "design")
    _require(value["schema_version"] == "0.1", "schema_version must be '0.1'")
    _require(value["design_family"] == "binary_absorbing",
             "unsupported design_family: only 'binary_absorbing' is formalized")
    if "audit_level" in value:
        _require(value["audit_level"] in ("paper", "replication", "simulation"),
                 "audit_level must be 'paper', 'replication', or 'simulation'")
    _require(type(value["anticipation"]) is int and value["anticipation"] >= 0,
             "anticipation must be an integer >= 0 (booleans are not integers)")
    for field in ("cohorts", "targets"):
        _require(type(value[field]) is list and len(value[field]) > 0,
                 f"{field} must be a nonempty array")
    for field in ("provenance", "assumptions"):
        if field in value:
            _require(type(value[field]) is list, f"{field} must be an array; its contents are unverified")
    ids: set[str] = set()
    for i, cohort in enumerate(value["cohorts"]):
        path = f"cohorts[{i}]"
        _require(type(cohort) is dict, f"{path} must be an object")
        _keys(cohort, {"id", "adoption", "observed"}, set(), path)
        cid = cohort["id"]
        _require(type(cid) is str and bool(cid.strip()), f"{path}.id must be a nonblank string")
        _require(not any(0xD800 <= ord(ch) <= 0xDFFF for ch in cid),
                 f"{path}.id must contain Unicode scalar values")
        _require(cid not in ids, f"duplicate cohort id: {cid!r}")
        ids.add(cid)
        _require(cohort["adoption"] is None or type(cohort["adoption"]) is int,
                 f"{path}.adoption must be an integer or null")
        dates = cohort["observed"]
        _require(type(dates) is list, f"{path}.observed must be an integer array")
        _require(all(type(date) is int for date in dates),
                 f"{path}.observed must contain integers only")
        _require(len(dates) == len(set(dates)), f"{path}.observed contains duplicate dates")
    seen_targets: set[tuple[str, int, int]] = set()
    for i, target in enumerate(value["targets"]):
        path = f"targets[{i}]"
        _require(type(target) is dict, f"{path} must be an object")
        _keys(target, {"cohort", "baseline", "period"}, set(), path)
        _require(type(target["cohort"]) is str and target["cohort"] in ids,
                 f"{path}.cohort references an unknown cohort id")
        for field in ("baseline", "period"):
            _require(type(target[field]) is int, f"{path}.{field} must be an integer")
        key = (target["cohort"], target["baseline"], target["period"])
        _require(key not in seen_targets, f"{path}: duplicate target cell")
        seen_targets.add(key)
    return value


def _object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise DesignError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def load_design(raw: bytes) -> dict[str, Any]:
    def reject_constant(value: str) -> None:
        raise DesignError(f"nonstandard JSON constant: {value}")
    def finite_float(token: str) -> float:
        value = float(token)
        if not math.isfinite(value):
            raise DesignError(f"JSON floating point number exceeds finite supported range: {token}")
        return value
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_object_pairs,
                           parse_constant=reject_constant, parse_float=finite_float)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DesignError(f"invalid UTF-8 JSON: {exc}") from exc
    return validate_design(value)


def target_reasons(cohort: dict[str, Any], b: int, t: int, a: int) -> list[str]:
    reasons = []
    if b not in cohort["observed"]:
        reasons.append("target_baseline_unobserved")
    if t not in cohort["observed"]:
        reasons.append("target_period_unobserved")
    g = cohort["adoption"]
    if g is None:
        reasons.append("target_never_treated")
    else:
        if b + a >= g:
            reasons.append("target_baseline_in_treatment_or_anticipation_window")
        if t < g:
            reasons.append("target_period_precedes_adoption")
    return reasons


def propose(design: dict[str, Any]) -> list[dict[str, Any]]:
    """Produce deterministic proposals in input cohort order; Lean checks their exactness."""
    by_id = {c["id"]: c for c in design["cohorts"]}
    a = design["anticipation"]
    results = []
    for i, target in enumerate(design["targets"]):
        cohort = by_id[target["cohort"]]
        b, t = target["baseline"], target["period"]
        invalid = target_reasons(cohort, b, t, a)
        comparators, candidates = [], []
        for control in design["cohorts"]:
            reasons = ["invalid_target"] if invalid else []
            if cohort["id"] == control["id"]:
                reasons.append("self_comparison")
            if b not in control["observed"]:
                reasons.append("control_baseline_unobserved")
            if t not in control["observed"]:
                reasons.append("control_period_unobserved")
            g = control["adoption"]
            if g is not None:
                if b + a >= g:
                    reasons.append("control_baseline_in_treatment_or_anticipation_window")
                if t + a >= g:
                    reasons.append("control_period_in_treatment_or_anticipation_window")
            if not reasons:
                comparators.append(control["id"])
            candidates.append({"cohort": control["id"], "eligible": not reasons,
                               "diagnostic_reasons": reasons})
        status = ("invalid_target" if invalid else
                  "eligible_controls_found" if comparators else "no_eligible_controls")
        results.append({"index": i, **target, "anticipation": a,
                        "target_valid": not invalid, "status": status,
                        "target_diagnostic_reasons": invalid,
                        "comparators": comparators, "candidates": candidates,
                        "kernel_checked": False,
                        "theorems": [f"target_{i}_validity", f"target_{i}_comparators"]})
    return results


def _lean_int(value: int) -> str:
    return str(value) if value >= 0 else f"({value})"


def _lean_string(value: str) -> str:
    # Literal-free encoding prevents all identifiers, including Unicode/control characters,
    # from becoming executable Lean syntax. It also avoids JSON/Lean escape differences.
    return "(String.ofList [" + ", ".join(f"Char.ofNat {ord(ch)}" for ch in value) + "])"


def generate_lean(design: dict[str, Any], results: list[dict[str, Any]]) -> str:
    indices = {c["id"]: i for i, c in enumerate(design["cohorts"])}
    lines = ["import LeanDidPilot", "open LeanDidPilot", "set_option maxRecDepth 100000",
             "set_option maxHeartbeats 0", ""]
    for i, cohort in enumerate(design["cohorts"]):
        adoption = "none" if cohort["adoption"] is None else f"(some {_lean_int(cohort['adoption'])})"
        observed = ", ".join(_lean_int(d) for d in cohort["observed"])
        lines.append(f"def cohort_{i} : Cohort := {{ id := {_lean_string(cohort['id'])}, "
                     f"adoption := {adoption}, observed := [{observed}] }}")
    lines.append("def candidatePool : List Cohort := [" + ", ".join(
        f"cohort_{i}" for i in range(len(design["cohorts"]))) + "]")
    for result in results:
        i = result["index"]
        c = f"cohort_{indices[result['cohort']]}"
        args = " ".join(_lean_int(result[k]) for k in ("baseline", "period", "anticipation"))
        expected = "[" + ", ".join(f"cohort_{indices[cid]}" for cid in result["comparators"]) + "]"
        validity = str(result["target_valid"]).lower()
        lines.extend([
            f"theorem target_{i}_validity : decide (TargetValid {c} {args}) = {validity} := by decide",
            f"theorem target_{i}_comparators : discover {c} candidatePool {args} = {expected} := by decide",
            f"#print axioms target_{i}_validity", f"#print axioms target_{i}_comparators",
        ])
    return "\n".join(lines) + "\n"


def audit_axioms(log: str, expected_theorems: list[str]) -> list[str]:
    reports: dict[str, set[str]] = {}
    for name, deps in re.findall(r"'([^']+)' depends on axioms: \[([^\]]*)\]", log):
        reports[name] = {x.strip() for x in deps.split(",") if x.strip()}
    for name in re.findall(r"'([^']+)' does not depend on any axioms", log):
        reports[name] = set()
    missing = set(expected_theorems) - reports.keys()
    if missing:
        raise RuntimeError("Missing axiom reports for: " + ", ".join(sorted(missing)))
    dependencies = set().union(*(reports[name] for name in expected_theorems))
    rejected = dependencies - ALLOWED_AXIOMS
    if rejected:
        raise RuntimeError("Unapproved axiom dependencies: " + ", ".join(sorted(rejected)))
    return sorted(dependencies)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def run_verification(input_path: Path, output_dir: Path, *, lean_executable: str = "lean",
                     timeout: int = 120) -> tuple[dict[str, Any], int]:
    """Write one immutable run bundle. Return certificate and CLI exit code."""
    output_dir = output_dir.resolve()
    if output_dir == SKILL_ROOT or SKILL_ROOT in output_dir.parents:
        raise ValueError("output directory must be outside the installed skill")
    output_dir.mkdir(parents=True, exist_ok=True)
    if any(output_dir.iterdir()):
        raise ValueError("output directory must be new or empty; existing artifacts are never overwritten")
    if type(timeout) is not int or timeout <= 0:
        raise ValueError("timeout must be a positive integer")
    certificate: dict[str, Any] = {
        "certificate_schema_version": "0.1", "status": "not_checked", "kernel_checked": False,
        "finite_structure_verified": False, "structural_status": "not_kernel_checked",
        "causal_identification": "not_formalized", "estimation": "not_implemented",
        "inference": "not_formalized", "checked_scope": CHECKED_SCOPE,
        "unchecked_scope": UNCHECKED_SCOPE,
        "diagnostic_scope": "Reason labels are Python diagnostics; Lean proves target validity and exact comparator lists.",
        "axiom_whitelist": sorted(ALLOWED_AXIOMS), "axioms_reported": [],
        "source_annotations": {"validated": False, "provenance": [], "assumptions": []},
        "artifacts_sha256": {}, "commands": [], "targets": [],
    }
    log_parts: list[str] = []
    exit_code = 2
    try:
        raw = input_path.read_bytes()
        (output_dir / "input.json").write_bytes(raw)
        design = load_design(raw)
        certificate["audit_level"] = design.get("audit_level", "declaration")
        certificate["source_annotations"] = {
            "validated": False, "provenance": design.get("provenance", []),
            "assumptions": design.get("assumptions", []),
        }
        _write_json(output_dir / "normalized-design.json", design)
        results = propose(design)
        certificate["targets"] = results
        certificate["counts"] = {
            "cohorts": len(design["cohorts"]), "target_cells": len(results),
            "candidate_control_checks": len(results) * len(design["cohorts"]),
            "eligible_links": sum(len(r["comparators"]) for r in results),
            "invalid_targets": sum(r["status"] == "invalid_target" for r in results),
            "targets_without_eligible_controls": sum(r["status"] == "no_eligible_controls" for r in results),
        }
        for name in ("LeanDidPilot.lean", "lean-toolchain"):
            shutil.copyfile(SKILL_ROOT / "lean" / name, output_dir / name)
        source = generate_lean(design, results)
        model = (output_dir / "LeanDidPilot.lean").read_text(encoding="utf-8")
        # Defense in depth: the bundled model and generated cases must use kernel proofs.
        for forbidden in ("sorry", "sorryAx", "native_decide", "axiom"):
            # #print axioms is intentional; declarations of axioms are forbidden.
            pattern = r"\baxiom\b" if forbidden == "axiom" else rf"\b{forbidden}\b"
            if re.search(pattern, model + "\n" + source):
                raise RuntimeError(f"Forbidden proof construct in sources: {forbidden}")
        (output_dir / "Cases.lean").write_text(source, encoding="utf-8")
        toolchain = (output_dir / "lean-toolchain").read_text().strip()
        _require(bool(re.fullmatch(r"leanprover/lean4:v\d+\.\d+\.\d+", toolchain)),
                 "bundled toolchain is not an exact stable Lean version pin")
        certificate["toolchain"] = toolchain
        compiler = [lean_executable, "+" + toolchain]
        env = dict(os.environ, LEAN_PATH=str(output_dir))

        def compile_step(arguments: list[str]) -> subprocess.CompletedProcess[str]:
            command = compiler + arguments
            certificate["commands"].append(command)
            log_parts.append("$ " + " ".join(command) + "\n")
            completed = subprocess.run(command, cwd=output_dir, env=env, text=True,
                                       capture_output=True, timeout=timeout, check=False)
            log_parts.extend([completed.stdout, completed.stderr])
            if completed.returncode:
                raise RuntimeError(f"Lean command failed with exit code {completed.returncode}")
            return completed

        version = compile_step(["--version"]).stdout.strip()
        certificate["lean_version"] = version
        expected_version = toolchain.split(":v", 1)[1]
        if not re.search(rf"\bversion {re.escape(expected_version)}(?:[, )]|$)", version):
            raise RuntimeError("Lean executable version does not match pinned toolchain")
        compile_step(["-o", "LeanDidPilot.olean", "LeanDidPilot.lean"])
        compile_step(["Cases.lean"])
        expected = GENERIC_THEOREMS + [name for r in results for name in r["theorems"]]
        certificate["axioms_reported"] = audit_axioms("".join(log_parts), expected)
        certificate["kernel_checked"] = True
        for result in results:
            result["kernel_checked"] = True
        passed = all(r["status"] == "eligible_controls_found" for r in results)
        certificate.update(status="kernel_checked", finite_structure_verified=passed,
                           structural_status="passed" if passed else "failed")
        exit_code = 0 if passed else 1
    except DesignError as exc:
        certificate.update(status="invalid_input", error=str(exc))
        log_parts.append(str(exc) + "\n")
    except FileNotFoundError as exc:
        certificate.update(status="toolchain_unavailable" if certificate["commands"] else "input_unavailable",
                           error=str(exc))
        log_parts.append(str(exc) + "\n")
    except subprocess.TimeoutExpired as exc:
        certificate.update(status="lean_timeout", error=f"Lean command exceeded {timeout} seconds")
        for part in (exc.stdout, exc.stderr):
            if part:
                log_parts.append(part.decode(errors="replace") if isinstance(part, bytes) else part)
    except (OSError, RuntimeError, ValueError) as exc:
        certificate.update(status="lean_failed", error=str(exc))
        log_parts.append(str(exc) + "\n")
    finally:
        (output_dir / "lean-check.log").write_text("".join(log_parts), encoding="utf-8")
        for path in sorted(output_dir.iterdir()):
            if path.is_file() and path.name != "certificate.json":
                certificate["artifacts_sha256"][path.name] = _sha256(path)
        certificate["verifier_sha256"] = _sha256(Path(__file__))
        _write_json(output_dir / "certificate.json", certificate)
    return certificate, exit_code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="schema 0.1 JSON design declaration")
    parser.add_argument("--output-dir", type=Path, required=True, help="new or empty directory outside the skill")
    parser.add_argument("--lean", default="lean", help="Lean/elan shim executable (still uses the pinned toolchain)")
    parser.add_argument("--timeout", type=int, default=120, help="maximum seconds per Lean command (default: 120)")
    args = parser.parse_args(argv)
    try:
        certificate, code = run_verification(args.input, args.output_dir,
                                             lean_executable=args.lean, timeout=args.timeout)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"lean-did: {exc}\n")
    summary = {key: certificate[key] for key in ("status", "kernel_checked", "finite_structure_verified", "structural_status")}
    if "counts" in certificate:
        summary["counts"] = certificate["counts"]
    if "error" in certificate:
        summary["error"] = certificate["error"]
    summary["certificate"] = str(args.output_dir.resolve() / "certificate.json")
    print(json.dumps(summary, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
