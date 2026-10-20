# Design: a research protocol that can be checked

Lean-DiD is a researcher-facing Codex skill for checking and constructing research designs. Its motivating use case is a sophisticated staggered design: heterogeneous effects, anticipation, covariate strata and uneven observation windows. Enumerating admissible comparisons makes these choices explicit and reviewable.

The [project philosophy](philosophy.md) is a feedback loop: human causal intent, agent design/search, formal checks, then concrete researcher-facing issues and decisions. Verification gives an agent structured feedback it can use while a design grows more complex.

The researcher starts with a question, a paper, a protocol, or R/Python code. The workflow is:

> Read the design → produce an evidence-linked design card → check explicit formal obligations → propose an appropriate statistical implementation.

The implemented core checks finite comparison eligibility for absorbing binary treatment. Simulation adds a controlled setting in which potential outcomes can be known. A known-DGP claim and a finite calendar theorem are distinct verification objects; [verification boundaries](verification-boundaries.md) describes what each establishes.

## Two audit levels

**Paper-only audit.** Read the authors' protocol and accept their stated identifying assumptions as premises, labeled `author_reported`. Check whether the design, estimand and estimator are internally consistent conditional on those premises. A substantive assumption does not become a failed obligation simply because the auditor has not independently established it. Missing or conflicting declarations remain `unresolved`; unsupported formal coverage is reported separately.

**Replication or local-workflow audit.** Inspect the actual data and code, repeat observable checks, and reconcile treatment histories, sample, weights and uncertainty calculations with the protocol. Successful reproduced checks are labeled `replicated`. Real counterfactual restrictions remain conditional even after replication. In simulation, explicitly available potential outcomes support `constructed_in_simulation` claims about the chosen DGP.

## The design card

A complete research protocol should record:

| Component | What the researcher declares |
|---|---|
| Scientific target | Population, outcome and scale, treatment contrast, cohort/time effects, horizon, aggregation weights |
| Treatment and observation | Assignment unit, adoption or treatment history, announcement dates, exposure convention, available observations |
| Comparisons | Candidate controls, baseline dates, anticipation window, support restrictions |
| Identification | The exact parallel-trends or alternative restrictions, covariate timing, spillovers, selection and consistency |
| Estimation and inference | Estimator, sample construction, nuisance estimation, dependence model, uncertainty method |
| Evidence | Source passages, code locations, data checks, researcher declarations and unresolved questions |

Each statement needs its provenance and evidence status: `author_reported`, `replicated`, `constructed_in_simulation`, or `unresolved`. Record assistant interpretations and researcher declarations explicitly. These statuses describe the evidence; a separate field names the exact Lean theorem checked. A researcher reviews consequential translations before interpreting the formal claims.

The executable `0.1` schema represents a small part of this card: `design_family: "binary_absorbing"`, a nonnegative integer `anticipation`, cohorts with `id`, `adoption` and `observed`, and targets with `cohort`, `baseline` and `period`. `adoption: null` denotes no adoption in the declared study horizon. Optional assumption and provenance records document context; their contents do not become proved facts.

Try [the staggered example](../.agents/skills/lean-did/examples/staggered.json) with [the verifier](../.agents/skills/lean-did/scripts/verify_design.py). The [skill instructions](../.agents/skills/lean-did/SKILL.md) explain the researcher workflow.

## Constructing richer comparisons

For each specified target, the core enumerates all controls satisfying the declared calendar contract within the supplied candidate pool. Observation windows and anticipation can make eligibility differ across cohorts and horizons. The initial calendar-only example yields 98 eligible links across 36 target cells; these are control-cohort links, not observations or estimated effects.

The [implemented complex simulation](simulation.md) exposes untreated paths and treatment effects for 640 units in 16 cohorts. Lean checks 584 clean contrasts, their finite identifying premises, and recovery of the known target. This is the central development experiment: design complexity can increase while the comparison rules and identifying argument remain explicit. A successful check establishes its named finite or DGP claim; transfer to empirical data requires a separate argument.

This is a foundation for constructing complex staggered designs. A future search should hold the scientific estimand fixed and compare plans using prespecified criteria: supported horizons, composition stability, justified assumption burden, or precision under an explicit model. Maximizing statistical significance is not a design criterion. Adding controls can change the parallel-trends assumptions and need not improve bias or precision.

Continuous doses, repeated events, reversals, triple differences, interference and changing risk sets require their own definitions and identification results. Their complexity cannot be represented faithfully by relabeling every first exposure as absorbing binary adoption. The [literature map](literature.md) and [roadmap](roadmap.md) organize these extensions.
