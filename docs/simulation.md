# Complex staggered DiD with known potential outcomes

The main demonstration constructs a complicated design and checks that its chosen comparisons are clean under a specified finite data-generating process. It illustrates the [human–agent–verifier feedback loop](philosophy.md): propose a plan, surface its obligations and failures, then inspect a reproducible record.

```bash
python3 simulation/run_simulation.py --output-dir artifacts/complex-simulation
```

Use Python 3.10+, elan and Lean `leanprover/lean4:v4.35.0`. No third-party Python packages are needed. The full run compiles the proofs; `--skip-lean` generates a Python-only record with `kernel_checked: false`. Each run requires a new or empty output directory.

![Staggered treatment calendars](assets/staggered-design.png)

## The constructed design

| Component | Specification |
| --- | --- |
| Units and calendar | 640 units, 16 cohorts, 27 years (2000–2026) |
| Strata | Two strata with different nonlinear untreated trends |
| Adoption | Six treated cohorts per stratum: 2006, 2009, 2012, 2015, 2018 and 2021 |
| Controls | Two never-treated cohorts per stratum, including one entering observation late |
| Anticipation | Treatment effects can begin one period before adoption |
| Heterogeneity | Effects vary with adoption cohort, stratum, duration and a baseline covariate |
| Observation gaps | The 2012 cohorts enter in 2007; late controls enter in 2014; 2015 cohorts lack 2019 observations |
| Candidate baselines | Two anticipation-safe choices, `g−2` and `g−3` |
| Requested horizons | Event times 0 through 9 |

The generator writes 17,280 rows of synthetic potential outcomes, of which 15,520 are observed. Unobserved outcomes remain available as simulation truth, with the observed outcome field left blank. The full requested target ledger is retained.

## DGP and known assumptions

For unit `i` in cohort `c`, stratum `s`, and year `t`, the untreated outcome is:

```text
Y0(i,t) = unit_fixed_effect(i) + trend(s,t) + paired_noise(i,t)
trend(s,t) = 2*d^2 + 5*d + 3*(d mod 4) + s*(3*d^2 + 2*d)
d = t - 2000
```

The baseline covariates and disturbances occur in positive/negative pairs within each complete 40-unit cohort-time cell. Disturbances therefore average exactly to zero in each cell. Unit fixed effects differ but remain constant over time. Untreated cohort-mean changes are exactly parallel **within a stratum** in this finite population. Different strata have different trends, so their controls cannot be pooled under the same premise.

Each adoption path adds a heterogeneous effect to `Y0`. It is zero before `g−1`, can be nonzero at `g−1`, and changes with duration after adoption. Never-treated units have zero effects. The individual outcome formula has no interference terms. The generator and CSV mapping receive Python checks; the claims about the exported finite lists are also checked in Lean.

Paired disturbances make this an exact finite teaching example. The result is not a Monte Carlo claim about sampling performance or confidence-interval coverage.

## What Lean checks

The simulation combines two formal modules:

1. The skill's reusable calendar verifier checks each explicit within-stratum comparison pool. Its soundness and completeness guarantees are relative to that pool and its anticipation/observation rule. The strata are declared from the DGP; the program does not learn them from outcomes.
2. [KnownDGP.lean](../simulation/KnownDGP.lean) proves generic integer identities for clean DiD cancellation, contamination by control effects, and differential trends. A generated finite file checks actual exported lists of 40 unit outcomes and effects.

The finite checks comprise:

- **388 cell theorems:** observed outcomes equal untreated potential outcomes plus own-path effects, element by element; all relevant lists have length 40.
- **584 premise theorems:** untreated target/control changes are equal, and the target baseline plus both control dates have identically zero treatment-effect lists.
- **584 recovery theorems:** each clean DiD outcome-sum contrast equals its known target-effect sum.
- **Three counterexample theorems:** selected contaminated comparisons have a nonzero realized discrepancy from the known effect.

These are 1,559 finite statements plus three generic algebraic identities. Equal 40-unit cell sizes allow the sum identities to be divided by 40 to interpret the contrast as an average treatment effect for the finite target cohort and date. The two structural certificates cover exactly the comparison set used in the finite outcome checks.

Lean verifies the supplied formal data and statements. The Python generator, CSV parser and source-to-Lean serialization are outside the kernel; tests check their correspondence, and hashes bind the exported artifacts. Recompilation checks the proof files independently.

## Results and surfaced issues

| Result | Count |
| --- | ---: |
| Requested baseline–target combinations | 240 |
| Supported combinations | 216 |
| Explicitly rejected requests | 24 |
| Distinct supported cohort-time effects | 108 |
| Candidate controls examined for supported combinations | 1,728 |
| Clean contrasts | 584 |

Two baseline choices and several controls can estimate the same cohort-time effect. The 584 contrasts are not independent effect estimates. Completeness holds within the supplied pools; estimator optimality and statistical efficiency are not established.

The deliberate stress cases show concrete feedback:

| Proposal | Result in this DGP |
| --- | --- |
| Control inside its anticipation window | Excluded; realized mean bias `−8` |
| Already-treated control | Excluded; realized mean bias `−64` |
| Missing control baseline | Python availability diagnostic; contrast cannot be computed |
| Control from the other trend stratum | Outside the declared pool; realized mean bias `−152` |

The three numeric bias examples have finite Lean inequality proofs. The separate missing-baseline example is a Python diagnostic and is not one of the compiled stress comparisons. The numeric biases are particular finite counterexamples, not universal values for invalid comparisons. The 24 unsupported requests remain in `requested-targets.json`, including horizons outside observation and the internal missing year. They are not silently redefined into other effects.

## Inspect the evidence

The output directory includes `microdata.csv`, `manifest.json`, `requested-targets.json`, `clean-comparisons.csv`, `stress-cases.json`, per-stratum declarations and structural certificates, generated `FinitePopulation.lean`, logs and `simulation-summary.json` with scopes, versions and hashes.

Run `python3 -m unittest discover -s tests -v` for regression checks. The optional figure can be regenerated with `tools/render_simulation_figure.py` after installing `tools/requirements-figures.txt`; plotting dependencies are separate from the verifier.
