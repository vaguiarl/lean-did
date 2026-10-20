# A verifier as an interface between researchers and agents

The purpose of Lean-DiD is to help humans and agents reason together about research design. The researcher supplies the scientific question, intended effect and substantive causal argument. The agent explores possible designs, makes their premises explicit and performs the implementation work. A verifier supplies precise feedback about the formal claim being proposed.

## Mathematics supplies the acceptance rule

Lean separates proof construction from proof checking. A human, tactic or agent can propose a proof object; the kernel checks whether it establishes the formal statement under its definitions, premises and axioms. Trust in that checked derivation can therefore be assessed separately from confidence in the process that generated it. The researcher must still review the statement and its correspondence to the intended study. [Lean's proof-validation documentation](https://lean-lang.org/doc/reference/latest/ValidatingProofs/) explains these guarantees and boundaries.

This makes Lean the engine of a **discriminator at scale**: an explicit formal rule for accepting candidate claims within supported contracts. The term describes verification against a proposition, rather than a learned score for scientific credibility. A demonstrated finite violation supports rejection. An unproved obligation, unsupported design family or compiler failure remains unresolved; failure to find a proof is not generally a proof of falsity.

For the current finite contract, checked soundness and completeness results connect comparison enumeration to its eligibility predicate within the supplied pool. An agent can explore larger combinations of cohorts, dates and controls while reusing this acceptance rule. The simulation adds finite checks of identifying premises and exact effect recovery. General empirical identification, statistical-code conformance and inference require further contracts.

This is a route from mathematical proof checking to research automation: let agents generate possibilities, require checkable justification for supported claims, and return the remaining scientific choices to the human. Increasing the number of candidates does not expand the scope of the certificate or establish that an accepted design is optimal.

## The human–agent feedback loop

This creates a practical feedback loop:

```mermaid
flowchart LR
    H[Researcher: question and causal reasoning] --> A[Agent: explicit design and candidate comparisons]
    A --> V[Verifier: supported formal obligations]
    V --> R[Structured results: proof, counterexample, missing support]
    R --> A
    A --> D[Researcher-facing explanation and choices]
    D --> H
```

## Turn formal feedback into research decisions

An agent can enumerate hundreds of comparisons. To make that useful, it must be able to explain why a comparison is admissible, what additional premise it requires and which scientific target it supports. Lean-DiD's structured results give the agent concrete material for this conversation.

For example, a proposed control may already be inside its declared anticipation window. The checker can identify that calendar conflict. The agent should explain the available choices: supply another control, change the target horizon, or justify a different anticipation declaration. Each choice has a different substantive meaning; it should remain visible to the researcher.

Likewise, an unsupported late horizon is a question about the effect that can be estimated. A comparison across different trend strata is a question about the parallel-trends premise. A change in aggregation weights is a question about the target population. As the theorem library grows, more of these issues can become explicit machine-checkable obligations.

The current prototype proves calendar eligibility and finite-pool enumeration. Its simulation adds checked outcome decomposition, finite untreated parallel changes, zero effects at required baseline/control dates and exact effect recovery. Further identification, aggregation, estimator and inference contracts remain development work.

## Two levels of paper audit

In a **paper-only audit**, accept the authors' clearly stated assumptions and reported checks as conditional premises. Read the protocol and examine whether its design and conclusions follow from those premises within the available formal coverage. Label them `author_reported`; the absence of a replication package is not itself a logical failure.

In a **replication or local-workflow audit**, inspect the data and code and reproduce observable checks. This can reveal differences between the intended and implemented samples, treatment clocks, comparisons or weights. Label reproduced evidence `replicated`. Real counterfactual restrictions still require a causal argument.

A simulation supplies a controlled setting for this interface. Potential outcomes are available, and the chosen design's premises can be checked directly against them. Those claims are `constructed_in_simulation` and apply to that constructed population. A separate proof status records exactly which statement Lean checked.

## Help design automation scale

The ambition is a reusable reasoning infrastructure. An agent proposes a complex staggered design, translates it into explicit objects, checks supported obligations, and uses the feedback to revise the plan or ask the researcher a precise question. Reusable theorems can support many instances of the same comparison logic.

Design search should preserve a stated estimand and compare plans using explicit criteria such as support, assumption burden or justified precision. A search for statistical significance would change the purpose of the workflow. More comparisons alone do not establish greater credibility or efficiency.

The natural-language layer also needs review: Lean checks the formal statement it receives. Source-linked design cards let the researcher assess whether that statement captures the paper, code or intended study. An interpretable verification record is therefore part of the human–agent interface, alongside the proof object.

The [complex simulation](simulation.md) demonstrates this philosophy with a reproducible finite design. The [roadmap](roadmap.md) describes how to extend its formal coverage.
