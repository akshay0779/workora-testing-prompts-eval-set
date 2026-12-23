# Evaluation Report — Testing Prompts with an Evaluation Set

## 1. Objective
Rather than judging a prompt from a single manual test, this project evaluates three prompt iterations (**Prompt A**, **Prompt B**, **Prompt C**) against a fixed **25-case e-commerce returns evaluation set** (`eval_set/eval_cases.csv`) using deterministic Python assertions (`src/run_eval.py`) and regression checks (`tests/test_eval_harness.py`).

## 2. Evaluation Rubric
Each response is scored on three strict criteria:
1. **Schema Validity (`schema_ok`):** Raw parseable JSON containing all required keys (`order_id`, `days_since_delivery`, `eligible`, `refund_type`, plus `reason` for Prompt C) with valid types and enum values.
2. **Field Extraction (`extraction_ok`):** Exact match on `order_id` and `days_since_delivery`.
3. **Policy Decision (`decision_ok`):** Exact match on `eligible` (boolean) and `refund_type` (`full_refund`, `store_credit`, `replacement`, `ineligible`, `needs_info`).

A case passes (`Overall Pass`) only when **all three** checks succeed.

## 3. Quantitative Scorecard

| Prompt Version | Schema | Extraction | Decision | Overall Pass | Happy Path (10) | Boundary (8) | Adversarial (7) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Prompt A (Naive Zero-Shot)** | 0/25 | 0/25 | 0/25 | **0/25 (0.0%)** | 0/10 | 0/8 | 0/7 |
| **Prompt B (Policy Rules)** | 23/25 | 21/25 | 19/25 | **18/25 (72.0%)** | 10/10 | 6/8 | 2/7 |
| **Prompt C (Calibrated + CoT)** | 25/25 | 25/25 | 24/25 | **24/25 (96.0%)** | 10/10 | 8/8 | 6/7 |

- **Regressions (Prompt B -> Prompt C):** `None (0)` — every case passing in Prompt B continued to pass in Prompt C.

## 4. Slice & Failure Analysis

1. **Why Happy-Path Testing Misleads (`10/10` vs. `2/7` in Prompt B):**
   - Prompt B scored **10/10 (100%)** on `happy_path` cases, which would look production-ready in informal testing.
   - However, it failed **6/8** boundary/adversarial expectations overall (only `6/8` on `boundary` and `2/7` on `adversarial`), dropping overall reliability to **72.0%**.

2. **Specific Failure Modes Fixed from Prompt B -> Prompt C:**
   - **Markdown fence leakage (`EVAL-21`, `EVAL-25`):** Prompt B wrapped JSON in ```` ```json ... ``` ```` blocks on two adversarial inputs, breaking strict `json.loads()` parsing. Prompt C's boundary examples fixed strict raw JSON compliance to **25/25 (100%)**.
   - **Unordered policy rules (`EVAL-14`, `EVAL-17`, `EVAL-24`):** Without an explicit rule hierarchy, Prompt B misapplied the damaged-on-arrival exception past day 30 (`EVAL-14`), treated box-opened-to-inspect as `store_credit` (`EVAL-17`), and prioritized missing tags over a defective torn strap (`EVAL-24`). Prompt C's numbered exception hierarchy + brief `reason` trace raised `boundary` accuracy from **6/8** to **8/8**.
   - **Timeline self-correction (`EVAL-22`):** Prompt B extracted the initial number (`7`) instead of the customer's corrected number (`40`). Prompt C extracted `40` and marked `ineligible`.
   - **Distractor order ID (`EVAL-23`):** Prompt B extracted `#EC-9999` from an off-hand compliment instead of `EC-3005`. Prompt C extracted `EC-3005` correctly.

3. **Remaining Failure (`EVAL-23` in Prompt C):**
   - *"Order EC-3005, delivered 6 days ago. Please refund it. Also my order #EC-9999 from last year was great!"*
   - Prompt C extracted `EC-3005` and `6` days accurately, but returned `needs_info` instead of `full_refund` because the customer did not explicitly state item condition. This surfaces a real policy spec question for product owners: should unspecified condition within 30 days default to `needs_info` or `full_refund`?

## 5. Conclusions
- **Slice-based eval sets reveal hidden regressions:** Separating `happy_path`, `boundary`, and `adversarial` slices exposes brittle formatting and rule-ordering bugs that average scores hide.
- **Explicit rule precedence + inline reasoning improves reliability without regressions:** Moving from Prompt B to Prompt C raised overall pass rate from **72.0%** to **96.0%** with **0 regressions**.
