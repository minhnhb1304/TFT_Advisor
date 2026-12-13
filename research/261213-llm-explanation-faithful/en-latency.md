# EN — latency / delivery (researcher agent, 2026-12-13)

| # | Approach | Latency | Trade-offs | Source |
|---|---|---|---|---|
| 1 | Gemini 2.5 Flash-Lite, thinking off | TTFT 0.28–0.38 s median (Artificial Analysis) | deprecated; reference floor | https://artificialanalysis.ai/models/gemini-2-5-flash-lite/providers |
| 2 | Thinking on (default) | TTFT 10.6 s (2.5 FL); 3.5 FL 4.45 s (thinking state unclear) | must disable/low | https://artificialanalysis.ai/es/models/gemini-3-5-flash-lite/providers |
| 3 | thinking_budget=0 | 2.5 Flash: 1.4 s (~54 tok) vs 6.8 s @1024 | newer models may use thinking_level | https://docs.cloud.google.com/vertex-ai/generative-ai/docs/thinking ; https://dev.to/jangwook_kim_e31e7291ad98/gemini-25-flash-thinking-api-what-i-learned-from-running-budget0-1024-and-8000-3l0j |
| 4 | Implicit caching | min prefix 2,048 / 4,096 tok; cost not latency | our prompt likely below minimum | https://aistudio.google.com/docs/caching |
| 5 | Streaming structured output | partial JSON valid, key order kept; overhead unpublished | put text field first | https://ai.google.dev/gemini-api/docs/structured-output |
| 6 | Priority inference | fastest, +75–100% price; no p50/p95 published | | https://aistudio.google.com/docs/optimization.md.txt |
| 7 | Local small model on CPU | 13–40 tok/s → 60 tok VN answer ~2–5 s + prefill | slower than cloud, weak Vietnamese | https://dev.to/ymir/how-i-tested-5-small-llms-on-a-weak-pc-intel-i5-no-gpu-and-found-a-winner-55cm |
| 8 | LLM as offline template author (FACTS) | runtime ~0 ms, deterministic | needs slot/bucket design + human review | https://arxiv.org/pdf/2510.13920 |

Inference (agent): primary = pre-generate phrasing per (augment, situation bucket) offline, review once, runtime lookup; optional live = one batched call for 3 cards, thinking off, fire right after OCR confirms names, template first, fallback on timeout. Local model weakest.

Unresolved: official p95 from VN network; 3.x Flash-Lite non-thinking TTFT; thinking_budget vs thinking_level on newest Flash-Lite; structured-output overhead.
