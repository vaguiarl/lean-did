# A verifier as an interface between researchers and agents

The purpose of Lean-DiD is to help humans and agents reason together about research design. The researcher supplies the scientific question, intended effect and substantive causal argument. The agent explores possible designs, makes their premises explicit and performs the implementation work. A verifier supplies precise feedback about the formal claim being proposed.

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
