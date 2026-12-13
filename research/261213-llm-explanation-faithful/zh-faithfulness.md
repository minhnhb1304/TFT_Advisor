# ZH faithfulness findings (4 iterations)

VERDICT: Chinese-language sources give only generic layered-defense advice. No Chinese industrial write-up found (Alibaba/Meituan/ByteDance/Tencent game assistants) with a concrete number-verify + template-fallback pipeline and measured rates. Do not expect more from ZH; EN agent likely richer. Items below flagged by confidence.

| Technique | How it works | Evidence/result | Cost/latency | Source |
|---|---|---|---|---|
| Rule/regex post-check of numbers, dates, ids vs input facts | Extract numbers/entities from LLM text by regex, compare against source slots; reject on mismatch | Generic claim; "3-layer defense cut structured-output crash 12% -> 0.3%" is about JSON syntax, NOT semantic faithfulness (weak relevance) | ~0 ms, no model | https://www.ai-indeed.com/encyclopedia/36771.html ; https://bbs.csdn.net/topics/620620303 (snippets only, not fetched) |
| Layered guardrail: prompt constraint + constrained decoding + RAG + guardrail fallback | Hierarchy, last layer = guardrail "兜底" (fallback) | Taxonomy only; fetched page was nav-only, no numbers | n/a | https://developer.aliyun.com/article/1750333 |
| Constrained decoding / schema output | Mask tokens to valid JSON/enum | Fixes syntax not semantics: valid JSON can hold fabricated values; enum/array hallucination still occurs (EN source via search) | low | https://towardsdatascience.com/your-json-is-valid-but-your-data-is-wrong-five-failure-modes-llm-structured-outputs-wont-catch/ |
| Fact-check layer + NLI classifier (BART-MNLI) | Test whether each generated sentence is entailed by premise (source facts) | No rates given; recommends temp 0.3, allow refusal, require evidence citation | NLI model per sentence, small | https://juejin.cn/post/7621357906713952302 |
| Multi-detector enterprise pipeline | Token-prob uncertainty, sampling consistency, NER check vs knowledge, tool/calculator verification, AlignScore | "hallucination risk -42%, false positive <8%" (vendor claim, unverified, domain unclear) | multi-sample = Nx cost | https://developer.aliyun.com/article/1682017 |
| Taxonomy of eval metrics for data-to-text | PARENT (table-to-text entailment P/R), IE tuple compare, NLI, NER, QA-based (FEQA/QuestEval), SummaC | Review (Journal of Software, Dec 2024), no numbers | n/a | https://www.secrss.com/articles/73856 |
| NLI / AlignScore / NEOverlap (entity overlap) as verifiers | Score generated text vs source record | LLMs on data-to-text: 12-37% human-judged inconsistency (older T5/BART/Llama2 era, fine-tuned, not flash-lite zero-shot). Larger model = fewer errors. NEOverlap = cheap entity-level check | NLI small model; NEOverlap ~free | https://arxiv.org/html/2411.19203v1 (Indian group, EN) |
| Explanation faithfulness measured at statement level | Split explanation into atomic statements, judge each by LLM/NLI | Rec-explanation models: statement precision 4-33% despite BERTScore 0.81-0.90 => semantic similarity metrics hide hallucination (old non-LLM-prompted models; French group) | LLM judge per statement | https://arxiv.org/html/2512.24366v1 |
| Chain-of-Verification (CoVe) | Draft, generate verification Qs, answer independently, revise | Reduces hallucination on list/longform QA | 3-4x LLM calls | https://arxiv.org/pdf/2309.11495 (EN, via ZH-query search) |
| Self-correct / conservative generation | Low temperature, allow "unknown", cite evidence | Qualitative | free | https://juejin.cn/post/7621357906713952302 |
| Explanation-aligned-to-model papers (LANE, RecExplainer USTC+MSRA, FIRE) | Align LLM explanation with recommender internal logic / reward on alignment | LANE/FIRE not fetched; snippet only. Mostly fine-tuning, not applicable to flash-lite | training cost | https://arxiv.org/pdf/2407.02833 ; https://ar5iv.labs.arxiv.org/html/2508.05225 |

## Takeaways applicable to TFT advisor (my inference, not sourced)
- Strongest practical pattern = deterministic verifier: LLM gets slots (augment name, score per criterion, rank); output must be JSON of sentences each tagged with slot ids; regex-extract all numbers/names/rank words, whitelist vs slots; any miss -> template fallback. Zero model cost. Sources support the generic idea (rule-based number/entity check, guardrail fallback), none give a measured rate for it.
- Constrained decoding does not guarantee faithfulness (semantic gap) -> must validate after.
- Entailment verifiers (NLI/AlignScore) are English-trained; Vietnamese uncertain -> prefer rule checks.
- Ranking change: check by extracting ordinal words / comparisons; safest is forbid comparative claims not in a slot list.

## Unresolved
- No measured hallucination rate for flash-class models on structured-slot verbalization found in ZH; must measure ourselves (test set of N cases, count checker rejections).
- 2512.24366 / 2411.19203 are not Chinese-group, numbers from older models.
- Aliyun 1750333 body not extracted (nav-only); full article might include pipeline detail.
- Not found: Tencent/Honor of Kings/TFT assistant write-ups on faithful explanation; HKU hallucination report PDF unreachable (ECONNREFUSED).
