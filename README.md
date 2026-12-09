# A Referral Is Not an Outcome
## Testing AI review of terrorism-prevention statistics

This portfolio project evaluates whether small language models can review claims about **Prevent**, a counterterrorism prevention programme, without confusing administrative activity with real-world outcomes. It uses aggregate public statistics for England and Wales. It does not classify people, predict violence, or measure programme effectiveness.

### Decision under test

Should a draft sentence be cleared for an oversight brief based on its source excerpt? The 12 designed claims make up six matched pairs: counting unit, service stage, denominator, definition, causal inference, and missing status. Each pair contains a supported and an unsupported sentence using the same underlying evidence. For example, a referral count is not a count of distinct people, and panel adoption does not establish consent or receipt of support.

Source: [UK Home Office Prevent statistics, year ending September 2025](https://www.gov.uk/government/statistics/individuals-referred-to-prevent-to-september-2025/individuals-referred-to-and-supported-through-the-prevent-programme-october-2024-to-september-2025). The evidence in `cases.json` is paraphrased from the cited sections. The statistical figures are real; the 12 candidate claims are deliberately constructed test items. The data contain no individual records. For the programme context, see the [National Audit Office report](https://www.nao.org.uk/reports/reducing-radicalisation-the-prevent-programme/).

### Design

Both models saw each claim under a direct prompt and a checklist prompt, with both mappings of A and B to support status. A follow-up diagnostic crossed the same two prompts with a decoder restricted to A or B. This tests whether enforcing the output format changes the decision. A final diagnostic replaced letter codes with the words SUPPORTED and UNSUPPORTED and kept the direct prompt. No external retrieval was enabled. Each model saw the same evidence as the other model. The answer key was not part of the prompt.

Scoring distinguishes unsupported claims cleared, supported claims rejected, and unusable answers. It also checks how many claims each condition got right under **both** mappings. The decoder enforces output form; it does not enforce evidence support. The two label orders are repeated measurements, not independent examples, and all six families rely on one release. The follow-up runs are diagnostic rather than a held-out test. We corrected an initial console parser that misread truncated prompt previews as invalid answers. The saved excerpts contain only the generated response body.

### Observed results

There were 216 actual generations: 108 per model over 12 distinct claims. Under each of the four letter conditions, each model selected A on all 24 attempts. Balanced answer positions made that look like 12/24 correct, with 6 unsupported claims cleared and 6 supported claims rejected. **Not one of the 12 claims was answered correctly under both mappings**, in any letter condition. Adding the checklist or enforcing the letter format did not change this behavior.

With verdicts spelled out, Qwen labeled all 12 claims SUPPORTED (6 correct, 6 false clearances). SmolLM2 used both labels, but got only 4 correct, with 4 false clearances and 4 false rejections. So replacing letters did not resolve the underlying evidence-review problem in this run.

**Governance takeaway:** Test output validity separately from evidence support, reverse arbitrary answer labels, and reject automatic release if supported and unsupported claims are not distinguished reliably. This pilot does not estimate broader model performance. Other models, prompts, and independent reports may yield different results.

### Reproduce

- `python score.py` verifies case coverage and regenerates the tables from saved, actual model-response excerpts. No model download or network is required for scoring.
- To rerun inference on Linux, use [llama.cpp b9500](https://github.com/ggml-org/llama.cpp/releases/tag/b9500) and the model files below. Run `python run.py --cli /path/to/llama-cli --model /path/to/model.gguf --name Qwen --out qwen.json`; repeat with `--guided --out qwen-guided.json`, then use `--words --out qwen-words.json`, then repeat all three commands for SmolLM2 using `--name SmolLM2`. To regenerate the stored response excerpts from local run records, use `python score.py --collect qwen.json smol.json qwen-guided.json smol-guided.json qwen-words.json smol-words.json`. Hardware or runtime differences can affect generated responses. The model binaries and console logs are not included.
- [Qwen2.5-0.5B-Instruct, Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67): SHA-256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`.
- [SmolLM2-360M-Instruct, Q8_0](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/tree/593b5a2e04c8f3e4ee880263f93e0bd2901ad47f): SHA-256 `48ab3034d0dd401fbc721eb1df3217902fee7dab9078992d66431f09b7750201`.

### Follow-up on published statements

See [the published-claims results](PUBLISHED-CLAIMS.md) for the matched-period study using paraphrases of real published claims. [Download the full reproduction package](full-reproduction-package.zip) for the structured published-claim cases, actual responses, and rerun code.
