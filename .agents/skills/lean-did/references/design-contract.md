# Declaration schema and verification guarantee

The executable accepts schema `0.1` and `design_family: "binary_absorbing"` only. See [design.schema.json](design.schema.json) for the machine-readable shape. Runtime validation additionally enforces unique cohort IDs, unique observed dates, valid cohort references, unique target cells, and Unicode scalar cohort IDs. Python uses no third-party dependencies. Boolean values are rejected wherever an integer is required. Duplicate JSON keys and nonstandard NaN/infinity values are rejected. Unknown fields are rejected to prevent unsupported requirements being silently ignored.

```json
{
  "schema_version": "0.1",
  "design_family": "binary_absorbing",
  "anticipation": 0,
  "cohorts": [
    {"id": "treated", "adoption": 2, "observed": [1, 2, 3]},
    {"id": "never", "adoption": null, "observed": [1, 2, 3]}
  ],
  "targets": [{"cohort": "treated", "baseline": 1, "period": 3}],
  "provenance": [],
  "assumptions": []
}
```

Dates are integers on one common time scale; negative dates are supported. The anticipation bound `a` is a nonnegative integer in the same units. Cohort and target arrays must be nonempty. `observed` may be empty, which makes targets in that cohort invalid. Date ordering in `observed` does not matter. Adoption `null` declares untreated status for all dates under consideration; it is a modeling assertion, not a verified historical claim. One cohort record represents one shared declared calendar, not individual-level treatment data.

Optional `provenance` and `assumptions` must be arrays. Their contents are retained verbatim in the certificate and are explicitly unvalidated; they do not change the Lean predicate. Recommended provenance entries identify a source URL/path, page/line, source passage or paraphrase, extracted field, and review status. Recommended assumption entries distinguish declared, evidence-supported, unresolved, and unsupported claims.

Optional `audit_level` is `paper`, `replication`, or `simulation`; if omitted the certificate labels the run `declaration`. This is workflow metadata, not a different formal guarantee. At paper level, clearly identified author-reported assumptions/checks may be accepted as conditional premises when auditing consistency. They need not be replicated to be usable premises. At replication level, inspect actual code/data and rerun observable checks; counterfactual assumptions in real observational data still remain asserted. A simulation can make constructed potential outcomes and treatment paths directly inspectable. Record evidence statuses `author_reported`, `replicated`, `constructed_in_simulation`, and `unresolved` in annotations. The script preserves these labels without independently verifying them; the Lean model still covers only the finite calendar contract.

## Exact supported predicate

For target cohort `T`, baseline `b`, period `t`, anticipation `a`, and control `C`:

1. `a >= 0`; `b` and `t` are in `T.observed`.
2. `T.adoption = g` for an integer `g`; `b + a < g <= t`.
3. `T.id != C.id`; `b` and `t` are in `C.observed`.
4. At **both** `b` and `t`, `C` is declared never treated or the date plus `a` is strictly below `C.adoption`.

Python proposes controls in input cohort order. For every requested cell, Lean proves the exact Boolean target-validity result and an equality between the proposed list and `discover`, a filter over the entire supplied cohort pool. The generic `discover_sound` and `discover_complete` theorems prove structural admissibility of selected controls and completeness within that finite pool. `discovered_future_adoption` proves that selected future adopters satisfy `t + a < adoption`.

The input calendar is the boundary of this guarantee. There are no potential outcomes, treatment-path observations, identification theorem, effect weights, estimator, standard errors, or causal-truth check in this model. An eligible control is a possible comparison under declared timing; eligibility alone does not make it credible, precise, or better than another design. The reason labels in the certificate are Python diagnostics, not individually proved Lean propositions.

## Outputs and statuses

The output directory must be new or empty and outside the installed skill. Existing artifacts are never overwritten. A run writes `certificate.json`, the exact `input.json`, `normalized-design.json`, the copied model and `lean-toolchain`, generated `Cases.lean`, compiled `LeanDidPilot.olean`, and `lean-check.log` when the corresponding stages succeed. Input errors and missing compilers still yield a certificate and log. All written artifacts except the certificate itself receive SHA-256 hashes; the verifier source receives a separate hash. The certificate records compiler commands, exact toolchain, reported Lean version, whitelisted and observed axioms, scopes, unverified annotations, counts, and every target result.

| Field | Meaning |
|---|---|
| `kernel_checked` | All generated target/list theorems compiled and expected axiom reports passed. This may include proved rejections. |
| `structural_status: "passed"` | Kernel check succeeded and every target has valid timing and at least one eligible control. |
| `structural_status: "failed"` | Kernel check succeeded and at least one target is invalid or has no eligible control. |
| `structural_status: "not_kernel_checked"` | Compilation/input/audit failed or was unavailable. |
| `finite_structure_verified` | True only for a kernel-checked structural pass. It has only the scope defined above. |
| `causal_identification` / `inference` | Always `"not_formalized"` in this prototype. |
| `estimation` | Always `"not_implemented"` in this prototype. |

Each target has status `eligible_controls_found`, `invalid_target`, or `no_eligible_controls`; `kernel_checked` states whether that result was checked. Missing/failing compilers leave all such results provisional. Top-level failure `status` values include `invalid_input`, `input_unavailable`, `toolchain_unavailable`, `lean_failed`, and `lean_timeout`. A missing elan toolchain may manifest as a failed Lean command; both unavailable and failed statuses remain unverified. The CLI exits **0** for a structural pass, **1** for a kernel-checked structural rejection, and **2** for input/compiler/operational failures. A nonempty output directory is rejected without modifying it.

The only allowed theorem dependencies are standard Lean `propext`, `Classical.choice`, and `Quot.sound`. Every expected theorem must have an axiom report. `sorry`, `sorryAx`, `native_decide`, custom axiom declarations, unexpected dependencies, and version mismatches fail closed. This is an audit of a trusted Lean compiler and bundled model; file hashes support inspection and reproducibility, not authenticity or a signed proof service. Recompiling the generated files remains the independent check.

## CLI options

```text
verify_design.py input.json --output-dir DIR [--lean LEAN_SHIM] [--timeout SECONDS]
```

The default executable is `lean`, invoked with `+leanprover/lean4:v4.35.0`. `--lean` may specify an elan-compatible shim path; the exact pin and reported version are still enforced. Default timeout is 120 seconds for each of the version/model/cases commands. The verifier does not install or download a compiler itself; elan may fetch a requested missing toolchain under its normal configuration. No R/Python estimator packages are needed for this finite checker.
