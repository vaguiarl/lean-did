# Lean-DiD

**A verifier as an interface between researchers and AI agents constructing complex difference-in-differences designs.**

The human supplies the research question and causal reasoning. The agent explores designs and comparisons. The verifier exposes precise obligations, incompatible comparisons and missing support, which the agent turns into decisions the researcher can understand. This feedback loop is the philosophy behind Lean-DiD: make design automation easier to inspect as its complexity grows. [Read the philosophy](docs/philosophy.md).

The working demonstration has **640 units, 16 cohorts, two strata, 27 years, anticipation, heterogeneous effects and uneven observation windows**. Its 584 clean contrasts recover the known finite-population effects. Lean checks the exported simulated premises, comparison plans and exact recovery. [Explore the simulation](docs/simulation.md).

![The simulated staggered adoption design](docs/assets/staggered-design.png)

Give the skill a paper, protocol, existing code, or study description:

> Use $lean-did to extract this study's target and assumptions, inspect its comparisons, and check the supported design obligations. Show the evidence and unresolved choices.

The researcher works in natural language. The skill builds a source-linked declaration; Lean checks supported formal statements. R and Python estimation adapters belong to the planned execution layer.

**Status: experimental.** The reusable verifier checks declared calendars for binary absorbing treatment with a common anticipation window. A separate simulation module checks constructed finite data and conditional algebra. General empirical identification, estimation and inference remain separate development work.

## Run the main simulation

With the requirements below installed:

```bash
python3 simulation/run_simulation.py --output-dir artifacts/complex-simulation
```

This generates synthetic microdata with both potential-outcome paths, retains requested targets and exclusions, compiles finite outcome proofs, and checks both within-stratum comparison plans through the skill's verifier. Use a new output directory for each run. `simulation-summary.json` records the result, scope and hashes.

There are 240 requested baseline–target combinations, 216 supported combinations representing 108 distinct cohort-time effects, and 24 explicit rejections. The 584 contrasts are alternative comparisons, not independent effect estimates. Paired disturbances make untreated cohort-mean changes exactly parallel within each stratum in this finite teaching population.

## Try the working verifier

Requires Python 3.10+ and [elan](https://github.com/leanprover/elan), with the pinned Lean 4.35.0 toolchain. The verifier uses only Python's standard library and Lean's `Std`; no mathlib or statistical package is required.

```bash
git clone https://github.com/vaguiarl/lean-did.git
cd lean-did
elan toolchain install leanprover/lean4:v4.35.0

python3 .agents/skills/lean-did/scripts/verify_design.py \
  .agents/skills/lean-did/examples/staggered-supported.json \
  --output-dir artifacts/supported
```

The output records the input, generated Lean statements, compiler log, source hashes, proof dependencies and scoped certificate. Read the certificate's checked and unchecked fields before interpreting its status.

The original 36-target demonstration deliberately includes three horizons outside the observed calendar:

```bash
python3 .agents/skills/lean-did/scripts/verify_design.py \
  .agents/skills/lean-did/examples/staggered.json \
  --output-dir artifacts/full-demo
```

Expect exit status **1** for these rejected targets even when the Lean compilation succeeds. It examines 288 target/control candidates and finds 98 structurally eligible links. The supported subset removes the three unsupported targets. These counts describe synthetic declarations, not treatment-effect estimates or empirical validation rates.

## Use it as a Codex skill

Codex discovers the project skill under `.agents/skills/lean-did` when working in this checkout. For use in other projects, copy the self-contained folder into your personal skills directory:

```bash
mkdir -p "$HOME/.agents/skills"
# Stop first if a skill with this name already exists; preserve your local version.
test ! -e "$HOME/.agents/skills/lean-did" && \
  cp -R .agents/skills/lean-did "$HOME/.agents/skills/lean-did"
```

Then invoke `$lean-did` with a paper, protocol, code or a design question. The skill does source-grounded analysis and calls its bundled verifier for supported declarations. Extraction is an agent task; the Lean proof does not certify that the interpretation of a paper is correct.

See the [skill instructions](.agents/skills/lean-did/SKILL.md), [input contract](.agents/skills/lean-did/references/design-contract.md), and [official Codex skill documentation](https://learn.chatgpt.com/docs/build-skills). Claude integration is a portability goal; it has not been validated here.

## What is checked today?

There are two evidence levels for auditing a paper. A **paper-only audit** accepts clearly stated author-reported assumptions and checks as conditional premises and examines the written argument. A **replication or local-workflow audit** also inspects the data and code and reproduces observable checks. The absence of a replication package does not itself make an author's premise fail. Real counterfactual assumptions remain conditional; a simulation with known potential outcomes allows additional direct checks.

| Implemented | Boundary |
| --- | --- |
| Target baseline and post-period eligibility | Calendar declarations, not raw treatment records |
| Observed-date availability | No population overlap or sampling proof |
| Safe never-treated and not-yet-treated comparisons | Under the declared anticipation rule |
| Soundness and completeness of finite comparison discovery | Relative to the supplied candidate pool |
| Exact candidate-list proofs compiled in Lean | No causal identification or inference theorem |
| Provenance and assumptions carried in the record | Their truth and semantic fidelity remain unverified |

For adoption date `G`, a control is safe at time `s` only if `G > s + a`, where `a` is the declared anticipation window. A target adopting at `g` requires a baseline `b` with `b + a < g` and a post period `t >= g`. The checker also requires observations at the needed dates and a distinct control cohort.

For example, at `t=2019` with `a=1`, a control adopting in 2020 is ineligible. A control adopting in 2021 clears this path condition; its counterfactual credibility still requires a substantive argument.

## Documentation and evidence

- [Design and researcher workflow](docs/design.md)
- [Human–agent–verifier philosophy](docs/philosophy.md)
- [Complex simulation and exact proof scope](docs/simulation.md)
- [Verification boundaries and trust](docs/verification-boundaries.md)
- [Five published-paper audits](docs/paper-audit.md)
- [Literature map](docs/literature.md) and [63-reference bibliography](research/evidence/lean-did-bibliography.json)
- [Roadmap for richer designs and execution](docs/roadmap.md)
- [LinkedIn article](docs/article.md) and [short launch post](docs/linkedin-post.md)
- [Initial literature/design dossier](docs/reports/lean-did-literature-and-design.pdf) and [paper-audit report](docs/reports/lean-did-published-paper-audit.pdf)

The reports and research evidence are dated development snapshots. In particular, the initial literature report predates implementation. The current skill, tests and certificates establish the present implementation scope.

The paper audits distinguish conditional compatibility, unsupported contracts, unresolved information and documented issues. Only a coarse Card-Krueger timing declaration was machine-checked in the initial audit; none of the five papers received a full causal certificate. The earlier reproducible pilot remains under `verification/` and `audit/` as a research record.

## Development

```bash
python3 -m unittest discover -s tests -v
```

Candidate contributions include precise theorem contracts, independently justified comparison families, source-linked paper extractions and backend conformance checks. A larger comparison set need not be more credible or more precise. Design search should preserve a stated target and use prespecified criteria rather than statistical significance.

## License

[MIT](LICENSE) for original project code and documentation. Referenced papers and third-party software retain their own licenses; journal PDFs and research microdata are excluded.
