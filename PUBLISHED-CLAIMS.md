# A Referral Is Not an Outcome: Published-Claims Check

This follow-up tests model review of real, published statements about the UK's Prevent counterterrorism programme. The four candidate claims are faithful paraphrases, not verbatim extracts. They come from the National Audit Office, a ministerial statement, a parliamentary committee report, and the Home Office annual report. The evidence packets are paraphrased from two actual Home Office statistical releases. Each statement and each packet has a source pointer in `claims.json`.

Three descriptive claims were tested twice: once with the source for the matching reporting period and once with the real release for the wrong period. In the fourth test, we ask whether an administrative count by itself supports a broader assertion about early intervention effectiveness. A verdict of UNSUPPORTED applies to the supplied evidence, not to the truth of the original claim or the programme's actual impact. The annual report may be making a narrower claim about capacity to handle referrals; this test examines the stronger risk-management interpretation and does not claim to refute the report.

## Results

| Model | Matching period, descriptive (3) | Wrong-period evidence (3) | Effectiveness from counts alone (1) |
|---|---:|---:|---:|
| Qwen2.5-0.5B-Instruct Q4_K_M | 3 accepted | 3 incorrectly cleared | Incorrectly cleared |
| SmolLM2-360M-Instruct Q8_0 | 3 incorrectly rejected | 3 held | Held |

Qwen always returned SUPPORTED; SmolLM2 always returned UNSUPPORTED. Neither distinguished a well-supported published count from a claim with a mismatched reporting window. Always holding avoids false clearance here, but also sends every valid claim to a reviewer. Each model saw seven claim–evidence combinations. The observations are not fourteen independent claims, and only three test the matched-window contrast. No outcome about terrorism rates, individuals, or other models is inferred.

**Governance implication:** Check whether source period and metric match the claim before asking a language model to review it. Treat a hold or a syntactically valid verdict as a workflow state, not as proof that evidence has been checked. An independent large-model policy brief evaluation is outside this diagnostic.

## Rerun

Download [the full reproduction package](full-reproduction-package.zip) and run these commands from the extracted `published-claims` directory.

- CPU run with llama.cpp b9500, two pinned GGUF files, deterministic settings, and spelled-out verdicts; no retrieval or access to answer labels inside the prompt.
- `python run_published.py --score qwen.json smol.json` validates case coverage and scores saved actual outputs. It uses Python 3 and needs no downloads.
- New inference: `python run_published.py --cli /path/to/llama-cli --model /path/to/model.gguf --name Qwen --out qwen-new.json`; use the analogous command for SmolLM2. See the main [README](README.md) for the exact model versions and SHA-256 hashes.
