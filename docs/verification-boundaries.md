# What a successful check establishes

Lean-DiD separates the audit's premises, the evidence for them, and the exact formal statement checked. The current calendar core proves finite structural eligibility. A simulated DGP can support additional claims because both observed and counterfactual outcomes are available.

## Audit level and evidence status

In a **paper-only audit**, the authors' stated assumptions enter as premises. The question is whether their protocol is internally consistent conditional on those premises. Lack of independent data access does not itself make a stated assumption fail.

In a **replication or local-workflow audit**, actual code and data can establish observable facts and reproduced diagnostics. They cannot generally reveal untreated posttreatment potential outcomes. Those counterfactual restrictions remain conditional.

| Evidence status | Meaning |
|---|---|
| `author_reported` | The source states the premise or reports a check; accepted conditionally in the paper-only audit |
| `replicated` | The stated observable check or computation was reproduced on the specified data/code |
| `constructed_in_simulation` | The premise or fact follows from, or is checked against, the specified simulated DGP and available potential outcomes |
| `unresolved` | Required information is absent, ambiguous or contradictory, or the relevant check has not been completed |

These labels are not proof-strength rankings. A theorem can be fully checked conditional on `author_reported` premises. A reproduced pretrend test is still a diagnostic rather than a proof of population parallel trends. A simulation claim applies to its DGP. Attach the theorem name and scope separately from evidence status.

## The implemented contract

Let the target adopt at integer time `g`, with baseline `b`, target period `t`, and anticipation window `a`. Eligibility requires:

- `a ≥ 0`; the target is observed at `b` and `t`; and `b + a < g ≤ t`.
- The control has a different cohort ID and is observed at both dates.
- The control never adopts within the declared horizon, or its adoption `G` satisfies both `b + a < G` and `t + a < G`.

These strict inequalities define the convention. The units of time must be consistent across the input. Listing an observed date does not establish positive population overlap or validate an underlying dataset. Representing treatment by a first-adoption date assumes an absorbing path; the core does not inspect raw histories for reversals.

The generic results in [LeanDidPilot.lean](../verification/LeanDidPilot.lean) are:

| Theorem | Guarantee |
|---|---|
| `check_sound` | A successful executable check implies the eligibility proposition. |
| `discover_sound` | Every returned control is eligible. |
| `discover_complete` | Every eligible control in the supplied finite pool is returned. |
| `discovered_future_adoption` | A returned eventually treated control adopts after `t + a`. |

Completeness is relative to that pool and this predicate. It does not establish that every scientifically useful comparison has been considered. Multiple entries can represent the same real population incorrectly unless input construction prevents that error.

## The trust boundary

| Layer | Current status |
|---|---|
| Paper or code → design declaration | Human/assistant interpretation; author-reported premises accepted conditionally; provenance and review required |
| Supplied calendars → structural comparisons | Executable predicate with Lean proofs |
| Raw data → truthful calendars and valid sample | Requires a replication/local-workflow audit; not established by the calendar core |
| General population assumptions → causal identification | Not formalized; separate finite-DGP algebra and instance checks are implemented |
| Statistical code → intended estimator | Not certified |
| Standard errors and confidence intervals | Not certified |

Parallel trends, no anticipation and no relevant spillovers can be accepted as stated premises in a paper-only audit. A declared anticipation window lets the checker enforce calendar compatibility with that declaration. In empirical data, the declaration does not independently establish absence of anticipatory behavior.

## Known-DGP verification

A simulation can supply `Y(0)` and treatment-response schedules directly. Then parallel untreated changes, anticipation exclusions and recovery of a specified effect become checkable DGP statements. Keep three claims separate: the generator produced particular values; the exported finite comparisons satisfy Lean's calendar predicate; and a named identification theorem proves an estimand equality under stated premises. Report only the claims actually implemented and checked. A Python equality check alone is not a Lean causal-identification proof.

The [current complex simulation](simulation.md) adds 1,559 compiled finite statements: 388 cell outcome decompositions/lengths, 584 identifying-premise conjunctions, 584 recovery equalities, and three realized biased alternatives. Three generic integer identities describe clean cancellation, control-effect contamination and differential trends. These results concern equal-size finite cohort cells in a constructed population. CSV-to-Lean translation and generator correctness are tested and hashed, rather than formally verified.

The [initial run record](../audit/lean-pilot-results.json) reports Lean 4.35.0, source/log hashes, four generic theorems, 36 synthetic lists and eight rejection cases. Reported proof dependencies are standard Lean `propext`, `Classical.choice` and `Quot.sound`; the recorded run uses no `sorryAx`, custom axioms or `native_decide`. Re-run the verifier to obtain evidence for the current checkout.

The only paper-derived compiled statement is Card–Krueger’s coarse timing declaration with declared anticipation zero. It does not verify the paper’s full design. See the [paper audit](paper-audit.md).
