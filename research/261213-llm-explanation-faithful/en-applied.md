# EN — applied systems & user studies (researcher agent, 2026-12-13; fetch summaries, re-check numbers before citing)

| System | Architecture | Safeguard | Result | URL |
|---|---|---|---|---|
| LoL Itemization Assistant (Utrecht MSc 2026) | DQN picks item, LLM explains real time | recommender fixed | N=54: frustration ↓, experience ↑ (GEQ), players valued explanations more than recs; learning gain for beginners/intermediate | https://ics-gmt.science.uu.nl/node/52 |
| TactiNavi (LLM game coach, production) | offline-compiled strategy packages with explicit conditions; serving checks conditions vs player state | machine-checked conditions; verification precision 86.4% @ 2.07 s median | correctness 57.9% → 82.0%; rerun recovers 38.4% of failures (generation variance) | https://deeplearn.org/arxiv/862999/tactinavi:-serving-and-revising-an-llm-game-coach-with-explicit-strategy-conditions |
| CueTip (pool, ACM 2025) | sim trace + 29 expert rules; explainer grounded in rules | LLM never reasons physics | win rate kept | https://arxiv.org/abs/2501.18291 |
| Concept-guided chess commentary | engine eval + concept deltas + enumerated attacks in prompt | facts fixed | hallucinated pieces 46% → 20%; correctness 0.60 vs fluency 0.91 | https://arxiv.org/html/2410.20811v2 |
| ToolPoker (ICLR 2026) | LLM calls CFR solver/equity tools | solver gives action | without solver: factual errors, knowing-doing gap | https://arxiv.org/html/2602.00528v1 |
| LLMXRec | recommender picks, tuned LLM explains | | fluent, no bias study | https://arxiv.org/abs/2312.15661 |
| Silva 2025 (UFCG) | GPT-3.5 rec explanations | faithfulness checks | personalised not perceived more persuasive; often unfaithful | https://bdtd.ufcg.edu.br/ (dissertation) |

Trust / over-reliance:
| Study | Result | URL |
|---|---|---|
| Bansal CHI'21 | explanations raise acceptance right or wrong | https://arxiv.org/abs/2006.14779 |
| Kim FAccT'24 (N=404) | first-person uncertainty lowers over-reliance, raises accuracy | https://www.arxiv.org/abs/2405.00623 |
| Princeton reliance (N=308) | explanations raise reliance both ways; inconsistency/sources cut it; 25–28% click sources | https://arxiv.org/html/2502.08554v1 |
| Contrastive (N=628) | contrastive improves user skill (d=0.35), not error catching | https://arxiv.org/html/2410.04253v2 |
| Vasconcelos | explanations help only if cheap to verify | https://arxiv.org/pdf/2212.06823 |
