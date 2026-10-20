# Published-paper development benchmark

This purposive **paper-only audit**, dated October 20, 2026, covers five empirical studies and one published correction. Authors' stated identifying assumptions and reported checks are accepted as `author_reported` premises. The question is whether each reported specification is internally consistent conditional on those premises. This is not a representative survey of published validity or a replication audit. No statistical replication was executed, and no paper received a complete Lean certificate.

“Conditionally compatible” accepts the authors' reported premises; it does not require independent verification of every counterfactual assumption. Use `unresolved` for missing or conflicting declarations. “Unsupported” identifies missing formal coverage, not a flaw in the study. A replication/local-workflow audit would inspect actual data/code and label reproduced checks `replicated`; real counterfactual assumptions would remain conditional.

| Study and evaluated specification | Result |
|---|---|
| Card–Krueger (AER 1994), balanced NJ–PA comparison | Coarse timing checked in Lean; conditional comparison structure; anticipation declaration and uncertainty contract need clarification |
| Duflo (AER 2001), district intensity × birth cohort; separate IV | Outside the binary absorbing contract |
| Miller–Johnson–Wherry (QJE 2021), restricted/common-cohort and interaction-weighted alternatives | Source-backed conditional compatibility; timing and survival contracts needed |
| Cengiz et al. (QJE 2019), event-specific clean-control alternatives | Repeated-event and distributional contracts needed |
| Wood–Tyler–Papachristos (PNAS 2020; correction 2021) | Original issue acknowledged in correction; revised analysis remains conditional |

## Card and Krueger

The balanced-store contrast is Table 3, row 4, journal p. 780. Survey and policy dates are on pp. 773–774. The [published article](https://davidcard.berkeley.edu/papers/min-wage-ff-nj.pdf#page=10) also reports a continuous wage-gap specification in equation (1b), which needs a different target.

Lean checks only the projection baseline `0`, adoption `1`, post `2`, with PA untreated in the study window and anticipation declared zero. The paper's comparative argument enters conditionally. Legislation preceded baseline, so an explicit anticipation declaration is needed; the projection's zero is an auditor-supplied premise. Sample/closure choices must match the selected row, and the inspected notes do not specify a policy-level uncertainty contract. [Detailed record](../audit/canonical_papers.json).

## Duflo

Outcomes are measured in one adult cross-section. District school-building intensity interacts with cohort eligibility; this is not a repeated individual panel. See [equations (1)–(3), pp. 799–801](https://www.openphilanthropy.org/wp-content/uploads/Duflo01-1.pdf#page=5), and the separate schooling-IV argument on pp. 806–809.

Accepting the paper's identifying argument conditionally still requires the correct formal family: distinguish dose-level effects from slopes, record the acknowledged older-cohort exposure, and separate program effects from IV returns to schooling. Binary staggered ATT routing would change the design's meaning. Coverage is currently unsupported; that is not a conditional rejection of the paper. [Detailed record](../audit/canonical_papers.json).

## Miller, Johnson and Wherry

The [January 2021 author version, section IV, p. 8, equation (1) and footnote 14](https://www.nber.org/papers/w26081.pdf#page=10) documents annual coding. Late-year expansion can precede the coded treatment year. The [appendix, section 5, pp. 6–7](https://back.nber.org/appendix/w26081/ACA_Mortality_Paper_Appendix_final.pdf#page=6) reports common-cohort and interaction-weighted alternatives.

Accepting the authors' identifying premises and reported robustness checks, the restricted comparisons are conditionally compatible with suitable contracts. The pooled baseline is not automatically an unrestricted heterogeneous-effects ATT. A formal card must preserve the survivor risk-set target and annual exposure convention. Restricted linked microdata were not accessed; reported checks therefore remain `author_reported`. [Detailed record](../audit/modern_papers.json).

## Cengiz, Dube, Lindner and Zipperer

The [published article, equation (1), p. 1415](https://www.russellsage.org/sites/default/files/Effects%20of%20Minimum%20Wage%20on%20Low-Wage%20Jobs.pdf#page=11) uses repeated minimum-wage increases and wage-bin outcomes. Its [event-specific clean controls, equation (4), p. 1444](https://www.russellsage.org/sites/default/files/Effects%20of%20Minimum%20Wage%20on%20Low-Wage%20Jobs.pdf#page=40) require treatment-history restrictions.

Accept the stated distributional-trends argument conditionally. The formal card must preserve five-year aggregation and normalization; covariance across repeated states needs a matching contract. [Accepted-manuscript Appendix D, pp. 82–87](https://discovery.ucl.ac.uk/id/eprint/10072209/1/CDLZ_qje.pdf#page=83) supplies reported robustness evidence. Its clustering descriptions require reconciliation, and exact identity with the final published supplement was not established. [Detailed record](../audit/modern_papers.json).

## Wood, Tyler and Papachristos

The original [equation [1], Methods p. 6](https://gwood.me/pubs/pdf/procedural_justice.pdf#page=6) fits interactive fixed effects to training-cluster counts. The [published correction](https://www.pnas.org/doi/10.1073/pnas.2110138118), first-page paragraphs 1–4, acknowledges an application-specific comparability problem involving cohort size and secular declines. Unequal cluster sizes alone do not invalidate interactive fixed effects.

The correction retains evidence of reduced force while removing statistically significant evidence for the complaint outcomes. The [author-coauthored reanalysis, pp. 2–4](https://www.jonathandroth.com/assets/files/wood-et-al-revisited.pdf) is a research note, not a separate peer-reviewed article. Its identification premises enter conditionally. A formal card must preserve revised support and the selected population; monthly exposure and inference details need reconciliation. Static code inspection is not replication, and historical publication commits were not authenticated. [Detailed record](../audit/stress_papers.json).

The raw records and [initial audit report](reports/lean-did-published-paper-audit.pdf) are preserved pre-release snapshots. Their references to unverified assumptions describe the absence of independent evidence; in the paper-only level, a clearly stated author premise is accepted conditionally. The complementary simulation experiment can label known-potential-outcome checks `constructed_in_simulation`; see [design](design.md) and [verification boundaries](verification-boundaries.md).
