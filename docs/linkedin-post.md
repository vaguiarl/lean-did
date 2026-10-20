I was at CESG in Vancouver this past weekend, and it was great. I came away impressed by the growth of the DiD literature and thinking about its increasing complexity.

Transparency and verifiability need to scale alongside our methods. I’m developing Lean-DiD to bring tools from mathematical verification into that process. Lean's kernel checks a proof against its formal statement and premises, whoever generated it.

Lean is a proof assistant: software for stating mathematical claims and checking their proofs. In AI mathematics, systems such as [AlphaProof](https://www.nature.com/articles/s41586-025-09833-y) use the Lean environment to search for proofs and learn from their attempts. That separation between generation and verification motivates this project.

Lean is the engine of a **discriminator at scale**: agents propose complex designs; the verifier checks supported formal obligations; researchers judge the causal premises and review unresolved choices.

Our simulation illustrates this: 640 units, 16 cohorts, heterogeneous effects, anticipation, and uneven observation windows. Lean-DiD enumerates 584 clean contrasts within declared comparison pools. Lean checks their finite identifying premises and exact recovery of known finite-population effects.

Those results depend on an explicitly constructed DGP; they do not establish empirical validity or sampling inference.

Paper-only audits accept reported assumptions as premises. Replication audits additionally inspect code and data. Each certificate states what was checked.

[Code, Codex skill, documentation, and simulation](https://github.com/vaguiarl/lean-did)

I’d welcome your complicated DiD protocols to help guide the next formal contracts.

#CausalInference #Econometrics #Lean
