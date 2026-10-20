# Roadmap

The central development experiment is a sophisticated simulated staggered design with known potential outcomes. It allows comparison discovery to be assessed against a known DGP before empirical workflows are automated. The repository also supplies a portable Codex skill, a finite Lean comparison checker and evidence-linked paper audits.

Maintain two audit levels throughout: paper-only internal consistency conditional on authors' premises, and replication/local-workflow verification of actual data/code and observable checks. Attach `author_reported`, `replicated`, `constructed_in_simulation`, or `unresolved` evidence status to each obligation, alongside its formal-check status.

| Stage | Deliverable | Acceptance condition |
|---|---|---|
| Current prototype | Binary absorbing calendars, anticipation-safe comparison discovery, soundness/completeness proofs | Generated finite declarations compile; unsupported paths and horizons remain visible |
| Implemented simulation benchmark | 640 units, 16 cohorts, 584 clean contrasts and explicit potential outcomes | Calendar plans and 1,559 finite premise/decomposition/recovery/counterexample statements compile; source translation remains tested and hashed |
| Identification | A minimal two-period potential-outcomes theorem, then cohort-time extensions | An explicit target follows from named premises; sample support and population restrictions are distinguished |
| Protocol extraction | Evidence-linked design cards from papers and code | Every consequential field has a source or researcher declaration; ambiguities and assistant interpretations remain reviewable |
| Aggregation | Fixed target populations, horizon support and transparent weights | Prove that admissible cell effects compose to the declared estimand; report any trimming or population change |
| Statistical adapters | Versioned R/Python implementations with execution manifests | Reconcile actual sample, treatment coding, cells, weights and uncertainty method with the declared protocol |
| Design construction | Compare admissible plans under prespecified criteria | Preserve the estimand and record changes in assumption burden; justify any precision objective |
| Complex design families | Repeated doses, reversals, cohort intensity, DDD, interference, distributional and IV targets | A separate formal contract and theorem supports each route; unsupported combinations remain explicit |
| Wider benchmark | More published protocols and authorized replications | Accept author-reported premises for the paper-only question; distinguish reproduced checks from conditional counterfactual restrictions |

The first identification theorem should be small enough to inspect end to end. Known potential outcomes make simulation-specific equalities checkable; they do not turn every empirical assumption into an observable test. Package routing should follow a supported theorem and capability contract.

The five-paper [benchmark](paper-audit.md) suggests practical priorities: announcement versus implementation dates; annual and monthly partial exposure; outcome counts versus rates; survival risk sets; repeated policy changes; continuous cohort intensity; and separate IV targets.

Contributions are especially useful when they add one narrow, auditable link: a theorem with exact premises, a sourced protocol, an informative rejection example, or a backend reconciliation against a known design. Record the evidence and scope alongside the implementation. See [design](design.md) and [verification boundaries](verification-boundaries.md).
