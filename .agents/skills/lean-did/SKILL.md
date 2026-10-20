---
name: lean-did
description: Audit difference-in-differences protocols, papers, code, or proposed designs against explicit assumptions; kernel-check finite staggered-treatment comparison declarations with Lean and report unsupported identification or estimator requirements.
---

# Lean-DiD

Help a researcher turn a DiD idea, paper protocol, or R/Python analysis into a traceable design declaration. The bundled prototype checks finite calendars and comparator eligibility for binary absorbing treatment. It does not establish causal identification or run an estimator.

Use verification as feedback between the researcher and the agent. The human states the scientific target and causal premises; the agent explores designs; formal results become concrete issues and choices for the human to review. Preserve the intended estimand and assumptions through that loop. A rejected comparison can motivate another control or a revised target, but does not authorize silently changing either.

## Researcher workflow

Start with the material the researcher provides: natural language, a paper, a protocol, code, or a data dictionary. Extract the target population/effect, treatment unit and path, calendar, anticipation bound, baseline, target periods, candidate controls, outcome scale, sampling/inference unit, and intended estimator. Retain source passages, page/code locations, and URLs next to each interpretation.

Separate stated assumptions from your inferences and empirical evidence. Explain consequential ambiguity to the researcher and ask for the missing choice; continue auditing independent parts. In particular, do not silently choose zero anticipation, turn repeated treatment into absorbing treatment, infer a treatment calendar from outcome trends, or interpret pretrend nonsignificance as proof of parallel trends. Paper/code/data agreement requires separate review.

Choose the audit level from the evidence available. A **paper audit** takes clearly identified author-reported assumptions and checks as conditional premises, then audits consistency; lack of replication is not itself a failed premise. A **replication audit** compares those declarations with actual code/data and reruns observable checks. Counterfactual assumptions remain asserted in real observational data. A **simulation audit** may inspect constructed treatment paths and known potential outcomes, while distinguishing what the simulation establishes from what Lean proves. Tag evidence `author_reported`, `replicated`, `constructed_in_simulation`, or `unresolved`; do not convert one status into another without evidence.

For the supported contract, read [the schema and guarantee](references/design-contract.md), save a JSON declaration, and run:

```bash
python3 <skill-directory>/scripts/verify_design.py design.json --output-dir /new/output/directory
```

Use Python 3.10+ and an installed Lean/elan shim with the pinned toolchain in `lean/lean-toolchain`. Use a new or empty output directory outside the skill. The script copies the Lean model there and compiles every generated theorem. It never upgrades a failed or unavailable compilation to success.

Read `certificate.json`, `Cases.lean`, and `lean-check.log` before reporting. Preserve invalid targets and empty control sets in the result. Explain exact failure reasons and the finite-pool boundary. The bundled [examples](references/examples.md) include passing, rejected, and paper-derived conditional declarations.

## Communicate the guarantee

Report `kernel_checked`, `structural_status`, and the checked/unchecked scopes. A successful structural check means that the supplied declarations satisfy this contract and each comparator list is exhaustive within the supplied pool. It does not validate the truth of the declarations, untestable assumptions, a published paper's conclusion, or an optimal design. Diagnostic reason labels are produced by Python; Lean proves target validity and exact comparator lists.

If a requested design needs treatment reversals, intensity, multiple treatments, spillovers, covariate-conditioned identification, IV, weights, or inference, record the unsupported obligation explicitly. Preserve the design rather than forcing it into this schema. Describe any package recommendation as a separate literature-informed judgment, check current official package documentation, and state that the prototype has no verified package adapter or estimation pipeline. Do not fabricate a Lean certificate for an unsupported design.

Deliver a source-linked interpretation, machine-check outputs, failed/unresolved obligations, and justified next steps. Execute R/Python estimation or publish externally only within the researcher's requested scope.

For a known-potential-outcome simulation, separate calendar eligibility from checks of untreated changes, zero effects at the required untreated dates, and recovery of the known target. The repository's [complex simulation](https://github.com/vaguiarl/lean-did/blob/main/docs/simulation.md) demonstrates those additional finite checks. That module is available in a full repository checkout; it is not bundled in this standalone calendar-verifier skill.
