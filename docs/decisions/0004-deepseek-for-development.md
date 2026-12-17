# 0004: DeepSeek as the language model, for development only

Date: 2026-12-16 | Status: Accepted for development only | Phase: 1 | Task: T1.1

Evidence of approval: agreement with the senior, recorded in
[web-change-plan.md](../reference/web-change-plan.md) on 2026-12-16.

## Context
XHR needs a language model (LLM) from Phase 1. Plan.pdf asks for a company-approved provider
behind one `LLMClient` wrapper. Every message we send leaves our network and reaches the
provider, so privacy matters as much as price. During development all data is synthetic.

## Options considered
| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| A. DeepSeek for development, behind `LLMClient` | OpenAI-compatible API, so no new SDK is needed; can be replaced through settings | Outside company; not reviewed for personal data | Published peak price for `deepseek-flash`, read on 2026-12-16: USD 0.30 (input) and 1.20 (output) per million tokens. Answer quality not measured yet; P1-V1 will measure it |
| B. Local model through Ollama (Plan.pdf's alternative) | Data stays on our machines | Needs a strong machine; slower setup in a 3-week plan | Not tried |
| C. Choose the pilot provider now | No change later | Needs a privacy and contract review first, which would delay Phase 1 | Not tried |

## Decision
Option A: use DeepSeek for development with synthetic data only, always through `LLMClient`.

## Consequences
- Easier: work can start now. Another OpenAI-compatible provider needs only new settings
  (`LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` and the prices).
- Harder: prompts and evals must be checked again if the model changes.
- `LLMClient` refuses to use DeepSeek unless `APP_ENV` is `local` or `test`.
- **Cost in LKR:** the logs use a fixed planning rate of 335 LKR for one USD (`LLM_USD_TO_LKR`).
  Source: Central Bank of Sri Lanka, USD/LKR spot indicative rate, 17 Dec 2026, rounded. Decided
  by Kaumini (developer), 17 Dec 2026, to be reviewed by the senior at the gate. The rate does not
  follow the market, so the costs are estimates and not exact bills.
- Watch: no code can tell whether typed text is real. Nobody may type real employee data
  into a development system.

## Revisit when
Before any pilot with real data. The review must cover where data is stored, how long it is
kept, whether it is used for training, the contract, and the cost.
