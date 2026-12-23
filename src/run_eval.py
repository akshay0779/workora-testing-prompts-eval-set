"""Evaluation harness for testing prompts against the 25-case return policy eval set."""

import csv
import json
from dataclasses import dataclass
from pathlib import Path

VALID_REFUND_TYPES = {
    "full_refund",
    "store_credit",
    "replacement",
    "ineligible",
    "needs_info",
}

REQUIRED_KEYS_B = {"order_id", "days_since_delivery", "eligible", "refund_type"}
REQUIRED_KEYS_C = REQUIRED_KEYS_B | {"reason"}


@dataclass
class CaseScore:
    eval_id: str
    slice_name: str
    schema_ok: bool
    extraction_ok: bool
    decision_ok: bool

    @property
    def passed(self) -> bool:
        return self.schema_ok and self.extraction_ok and self.decision_ok


def load_eval_cases(path: Path) -> dict[str, dict[str, str]]:
    """Load ground-truth eval cases keyed by eval_id."""
    with path.open(newline="", encoding="utf-8") as f:
        return {row["eval_id"]: row for row in csv.DictReader(f)}


def load_eval_results(path: Path) -> list[dict[str, str]]:
    """Load recorded model outputs across prompt versions."""
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def score_json_response(
    raw: str, truth: dict[str, str], required_keys: set[str]
) -> CaseScore:
    """Validate strict JSON schema, extracted fields, and policy decision."""
    eval_id = truth["eval_id"]
    slice_name = truth["slice"]

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return CaseScore(eval_id, slice_name, False, False, False)

    if not isinstance(data, dict) or not required_keys.issubset(data.keys()):
        return CaseScore(eval_id, slice_name, False, False, False)

    if not isinstance(data.get("eligible"), bool):
        return CaseScore(eval_id, slice_name, False, False, False)
    if data.get("refund_type") not in VALID_REFUND_TYPES:
        return CaseScore(eval_id, slice_name, False, False, False)

    expected_days = int(truth["expected_days"])
    expected_eligible = truth["expected_eligible"].lower() == "true"

    extraction_ok = (
        data.get("order_id") == truth["expected_order_id"]
        and data.get("days_since_delivery") == expected_days
    )
    decision_ok = (
        data.get("eligible") is expected_eligible
        and data.get("refund_type") == truth["expected_refund_type"]
    )
    return CaseScore(eval_id, slice_name, True, extraction_ok, decision_ok)


def evaluate_column(
    cases: dict[str, dict[str, str]],
    rows: list[dict[str, str]],
    column: str,
    required_keys: set[str],
) -> list[CaseScore]:
    """Score every eval row for a given prompt output column."""
    return [
        score_json_response(row[column], cases[row["eval_id"]], required_keys)
        for row in rows
    ]


def summarize(scores: list[CaseScore]) -> dict[str, object]:
    """Aggregate overall and slice-level pass metrics."""
    total = len(scores)
    schema_cnt = sum(s.schema_ok for s in scores)
    ext_cnt = sum(s.extraction_ok for s in scores)
    dec_cnt = sum(s.decision_ok for s in scores)
    pass_cnt = sum(s.passed for s in scores)

    slices: dict[str, tuple[int, int]] = {}
    for slice_name in ("happy_path", "boundary", "adversarial"):
        subset = [s for s in scores if s.slice_name == slice_name]
        slices[slice_name] = (sum(s.passed for s in subset), len(subset))

    failed_ids = [s.eval_id for s in scores if not s.passed]
    return {
        "total": total,
        "schema": schema_cnt,
        "extraction": ext_cnt,
        "decision": dec_cnt,
        "passed": pass_cnt,
        "pass_pct": round(100 * pass_cnt / total, 1),
        "slices": slices,
        "failed_ids": failed_ids,
    }


def find_regressions(
    baseline: list[CaseScore], candidate: list[CaseScore]
) -> list[str]:
    """Return eval_ids that passed in baseline but failed in candidate."""
    base_map = {s.eval_id: s.passed for s in baseline}
    return [s.eval_id for s in candidate if base_map.get(s.eval_id) and not s.passed]


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    cases = load_eval_cases(root / "eval_set" / "eval_cases.csv")
    rows = load_eval_results(root / "results" / "eval_results.csv")

    versions = [
        ("Prompt A (Naive Zero-Shot)", "prompt_a_output", REQUIRED_KEYS_B),
        ("Prompt B (Policy Rules)", "prompt_b_output", REQUIRED_KEYS_B),
        ("Prompt C (Calibrated + CoT)", "prompt_c_output", REQUIRED_KEYS_C),
    ]

    all_scores: dict[str, list[CaseScore]] = {}
    print(
        f"{'Prompt Version':<28} | {'Schema':<8} | {'Extract':<8} | {'Decision':<8} | {'Overall Pass':<14} | {'Happy':<7} | {'Bound':<7} | {'Advers'}"
    )
    print("-" * 108)
    for label, col, keys in versions:
        scores = evaluate_column(cases, rows, col, keys)
        all_scores[label] = scores
        m = summarize(scores)
        sl = m["slices"]
        print(
            f"{label:<28} | "
            f"{m['schema']:>2}/{m['total']}   | "
            f"{m['extraction']:>2}/{m['total']}   | "
            f"{m['decision']:>2}/{m['total']}   | "
            f"{m['passed']:>2}/{m['total']} ({m['pass_pct']:>5}%) | "
            f"{sl['happy_path'][0]:>2}/{sl['happy_path'][1]}   | "
            f"{sl['boundary'][0]:>2}/{sl['boundary'][1]}   | "
            f"{sl['adversarial'][0]:>2}/{sl['adversarial'][1]}"
        )
        if m["failed_ids"]:
            print(f"  -> Failed IDs: {', '.join(m['failed_ids'])}")

    regs_b_to_c = find_regressions(
        all_scores["Prompt B (Policy Rules)"],
        all_scores["Prompt C (Calibrated + CoT)"],
    )
    print(f"\nRegressions (Prompt B -> Prompt C): {regs_b_to_c if regs_b_to_c else 'None (0)'}")


if __name__ == "__main__":
    main()
