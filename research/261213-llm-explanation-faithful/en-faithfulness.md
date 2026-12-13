# EN — faithfulness techniques (researcher agent, 2026-12-13; abstracts only)

| # | Technique | Result | Cost | Source |
|---|---|---|---|---|
| 1 | Engine selects content, LLM only phrases (oracle content determination) | end-to-end: ~half cited content irrelevant at all scales; oracle content: near-perfect precision/recall, same fluency, holds across registers | 1 call | https://aclanthology.org/2026.inlg-long.45/ |
| 2 | Causal precision/recall vs decision function | reference-free automatic test | cheap | same |
| 3 | Give all applicable criteria; judge by "would acting on it work" | single reason rarely gives recourse; plain LLM correctness checks ~chance | +1 judge call (test only) | https://arxiv.org/abs/2611.21545 |
| 4 | Schema-level claim gates (VerityGate): declare evidence IDs/entities/numbers, gate, ≤1 repair | pre-repair rejection 80.3% (4o-mini) / 47.9% (Sonnet 4.6); repair gains small; 2nd pass no gain | n/a | https://arxiv.org/abs/2610.00833 |
| 5 | Numeric/entity binding check | every number/name must exist in input | ~0 ms | same |
| 6 | Bidirectional NLI (hallucination + omission) | high accuracy (no numbers in abstract) | local encoder; English | https://arxiv.org/abs/2011.10819 |
| 7 | TWEAK: sample N, rerank by verifier | FactKB +2.24 / +7.17 | N samples | https://arxiv.org/abs/2311.09467 |
| 8 | MiniCheck (770M) | GPT-4-level on LLM-AggreFact, ~400x cheaper; English | local | https://arxiv.org/abs/2404.10774 |
| 9 | LLM judge | open 7B data-to-text: 80–91% outputs have semantic errors | 1 call | https://arxiv.org/abs/2401.10186 |
| 10 | FIRE: SHAP top features → structured prompt | better alignment | 1 call | https://arxiv.org/abs/2508.05225 |
| 11 | Sukkerd template trade-off verbalization | faithful by construction | 0 | https://arxiv.org/abs/2004.12960 |
| 12 | TalkToModel | 73% clinicians prefer | parse call | https://arxiv.org/abs/2207.04154 |

Agent's fit: engine fixes content (all applicable criteria) → flash-lite rephrases → deterministic checks (numbers ∈ allowed set, names ∈ allowed list, rank words consistent) → fail = template; retry ≤1. Skip NLI/MiniCheck (English). Offline: causal P/R + score-perturbation test.
Caveat: one fetch summary of VerityGate was fabricated and discarded; per-gate rates unverified. Agarwal 2024 = position paper.
