# Testing Prompts with an Evaluation Set — Workora GenAI Internship (Task 2)

This repository completes **Task 2: Testing Prompts with an Evaluation Set** by building a structured 25-case evaluation benchmark, automated scoring and regression-checking harness, unit tests, a Colab-ready notebook, and a comparative failure report across three prompt iterations.

## Repository Structure
- `eval_set/eval_cases.csv` — 25 labeled evaluation cases across three slices:
  - `happy_path` (10 cases)
  - `boundary` (8 cases: day-30 inclusive cap, damaged-after-30-days, damaged final sale, inspected-unused vs. worn, consumables)
  - `adversarial` (7 cases: missing order ID, sarcasm, prompt injection, self-corrected delivery date, distractor order ID, non-English Spanish request)
- `prompts/`
  - `prompt_a_naive.txt` — Naive zero-shot baseline
  - `prompt_b_policy_rules.txt` — Explicit policy rules + strict JSON schema
  - `prompt_c_calibrated_cot.txt` — Prioritized policy exception hierarchy + inline `reason` trace + boundary few-shot examples
- `results/eval_results.csv` — Recorded prompt outputs across all 25 test cases for Prompt A, Prompt B, and Prompt C
- `src/run_eval.py` — Automated evaluation harness computing schema validity, field extraction accuracy, decision accuracy, slice-level pass rates, and regression checks
- `tests/test_eval_harness.py` — Unit and regression tests verifying dataset alignment, schema compliance, and zero regressions
- `notebooks/prompt_eval_lab.ipynb` — Google Colab / Jupyter notebook for interactive evaluation runs
- `reports/eval_summary.md` — Full quantitative scorecard, slice breakdown, and error analysis

## Run Locally
```bash
python src/run_eval.py
python -m unittest discover -s tests
```
