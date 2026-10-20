# Lean-DiD: Mathematical verification for research agents

I was at CESG in Vancouver this past weekend, and it was great. I came away impressed by the growth of the difference-in-differences literature and thinking about its increasing complexity.

We can construct increasingly sophisticated designs, with more choices about treatment timing, comparison groups, anticipation, and the effects we want to recover. Keeping those choices and their assumptions transparent becomes more demanding as designs grow. Transparency and verifiability need to scale alongside the methods.

That experience sharpened the motivation behind Lean-DiD: bring tools from mathematical verification into the way researchers and AI agents construct and review DiD designs.

Mathematics offers a model for trusting what AI agents produce: make their reasoning independently checkable.

For readers new to it, **Lean is a proof assistant**: software for expressing mathematical statements and checking their proofs. It is also an open-source programming language. You specify the objects you are reasoning about, the assumptions you start from, and the conclusion you want to establish. A proof connects those premises to that conclusion using precise logical rules. [Lean's language reference](https://lean-lang.org/doc/reference/latest/) introduces the system.

Think of it as a mathematical language with a strict referee. Its core proof checker, called the **kernel**, checks whether a supplied proof establishes the exact statement under its definitions, assumptions, and axioms. The same checking mechanism applies whether a human or an AI agent constructed the proof. The meaning of the statement and the premises still need review. [Lean's proof-validation documentation](https://lean-lang.org/doc/reference/latest/ValidatingProofs/) explains this guarantee and its boundaries.

This is why Lean plays an important role in AI mathematics. It gives systems that generate mathematical arguments an environment in which attempts can be checked and revised. Verified outcomes can also guide learning. Google DeepMind's AlphaProof, for example, learns to construct proofs by interacting with Lean, and its completed proofs undergo a final verification step. The [AlphaProof research paper](https://www.nature.com/articles/s41586-025-09833-y) describes how this feedback supports both learning and proof search.

That separation between generating a proposal and checking its justification is the foundation of Lean-DiD, a research prototype I am developing as a Codex skill. An agent can read a paper, propose comparisons, write code, and explore a large design space. Lean supplies a mathematical engine for checking the obligations we have formalized.

**This is the role I see for Lean: the engine of a discriminator at scale.** By discriminator, I mean a formal acceptance rule for declared requirements. An agent generates candidate designs. The verifier distinguishes candidates that satisfy the encoded requirements from candidates with a demonstrated violation. Missing evidence or an unsuccessful proof attempt remains unresolved. The agent can use that feedback as it explores more complicated designs.

The mathematical connection to DiD is direct. With an unaffected target baseline, a DiD contrast decomposes into the target effect, a difference in untreated outcome changes, and contamination from changes in the control's treatment effect. Equal untreated changes and unaffected control dates remove the additional terms. The contrast then equals the target effect. Lean can check this cancellation as a formal identity; our simulation also checks the relevant premises and recovery equalities for explicit finite potential outcomes.

Trust therefore attaches to a particular checked claim under stated premises. The researcher still judges whether the formal statement captures the intended study and whether its causal assumptions are defensible. A certificate makes the agent's reasoning inspectable at that boundary; it does not certify every action or every line of statistical code the agent generates.

This is also how a verifier can improve the conversation between an agent and a researcher. The human brings the causal question, institutional knowledge, and scientific judgment. The agent proposes, formalizes, and explains. Lean checks the supported mathematical obligations.

The workflow starts with a human stating the target effect, population, and assumptions they are willing to defend. The agent translates these into a reviewable design and searches for comparison plans. The verifier checks the supported formal obligations. Its results return to the researcher as concrete decisions: this comparison meets the declared timing rule; this horizon lacks observation support; this proposed control enters its anticipation window.

The agent’s role is to translate between those formal results and the research question. The researcher can then revise the design, supply a missing justification, collect additional data, or accept that a requested effect is unsupported by the current plan. Each revision can be checked again.

This is the feedback loop I want Lean-DiD to make practical. Verification constrains the agent’s search, and clear feedback helps the human steer it. The agent should preserve the target and assumptions through that search. A checker failure does not authorize silently shortening the anticipation horizon, changing the population, or inventing a stronger assumption.

Consider a cohort adopting in 2018, with an effect requested in 2019 and one period of possible anticipation. Under the implemented convention, 2016 is an anticipation-safe baseline. A comparison cohort must adopt strictly after 2020, or never adopt, to remain safely untreated at the required dates.

If the agent proposes a control adopting in 2020, the checker can reject its eligibility: that control is already inside its anticipation window in 2019. The useful response is an explanation of the conflict and the available choices. Another control might work; an earlier target date changes the scientific horizon; a shorter anticipation window requires substantive justification.

This becomes more valuable as a design grows. Researchers may want several baselines, many cohorts, long event horizons, heterogeneous effects, and different observation windows. The current core has checked proofs that its enumeration returns eligible controls and includes every eligible control in the supplied finite pool. The same formal rule can therefore govern many candidate comparisons. This is the scaling mechanism: agents expand the search, while reusable mathematical checks constrain what the workflow accepts. More comparisons still require arguments about credibility, aggregation, and precision.

I built a simulation to make this philosophy concrete. It contains 640 units, 16 cohorts, two strata, and 27 years. Treatment effects vary by cohort, duration, and a unit covariate. Outcomes can respond one period before adoption. Observation windows differ, with missing cohort-year observations.

Untreated mean outcomes share a nonlinear path within each stratum, while the paths differ across strata. This creates a consequential research choice: a control can satisfy the calendar rule while following the wrong untreated trend. The comparison pools therefore explicitly restrict controls to the same stratum.

The requested design uses two anticipation-safe baselines and ten horizons per treated cohort. Of 240 requested baseline-and-target combinations, 216 have observation support; 24 are explicitly excluded. Within the declared pools, Lean-DiD enumerates 584 clean contrasts. They represent alternative controls and baselines for shared target effects.

Because we generate the potential outcomes, we can inspect the counterfactual paths and the true effects. Paired disturbances sum to zero within complete cohort-time cells, so the specified mean-trend restriction holds exactly in this constructed population.

Lean checks the finite comparison premises—including equal untreated mean changes and zero treatment effects at the required untreated dates—and the outcome equalities recovering the known finite-population ATT for every clean contrast. It also checks selected examples of biased comparisons. This supplies concrete feedback an agent can use to explain why a proposed comparison succeeds or fails.

The [simulation walkthrough](https://github.com/vaguiarl/lean-did/blob/main/docs/simulation.md) describes the experiment and its scope. These results apply to the constructed population. They establish no sampling-inference or optimality claim, and the source-to-formal translation remains a separate trust boundary.

For published research, the workflow has two useful levels.

In a **paper-only audit**, the authors’ reported assumptions enter as premises. We reconstruct their protocol and check its internal logic conditional on those premises, recording missing declarations and formal coverage still to be built. Lack of independent data access does not itself make an assumption fail.

In a **replication audit**, we also inspect code and data. We can check treatment histories, samples, observation windows, and implementation choices against the protocol. Counterfactual restrictions in real data still require substantive justification. A reproduced pretrend diagnostic supplies evidence without revealing untreated posttreatment outcomes.

The long-term interface is a research conversation: provide a paper, protocol, or code; review the agent’s interpretation; explore candidate designs; and receive checkable results with the remaining research decisions explained. Natural-language interpretation remains reviewable work. R and Python would connect supported designs to statistical execution.

This builds on a substantial methods literature. [Callaway and Sant’Anna](https://doi.org/10.1016/j.jeconom.2020.12.001) separate group-time effects from aggregation, while [Sun and Abraham](https://arxiv.org/abs/1804.05785) clarify contamination in conventional event-study coefficients. [Credible Answers](https://credible-answers.github.io/Which-Difference-in-Differences-estimator-should-I-use/) already provides valuable design-to-estimator guidance. Lean-DiD explores adding formal contracts and a verification loop to this ecosystem.

The current core covers a specific binary, absorbing-treatment contract. Broader identification, aggregation, inference, and package-conformance results need further modules. Each extension needs explicit definitions and results before its obligations can enter the verifier's acceptance rule.

The [repository](https://github.com/vaguiarl/lean-did), [design documentation](https://github.com/vaguiarl/lean-did/blob/main/docs/design.md), and [project philosophy](https://github.com/vaguiarl/lean-did/blob/main/docs/philosophy.md) explain what is implemented and what remains to be built.

I would welcome researchers contributing their complicated DiD protocols. The ambition is to give agents room to construct sophisticated designs while making their mathematical justification checkable and their scientific assumptions visible. Lean is the engine that can make this approach to research automation scale.
