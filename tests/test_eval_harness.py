"""Unit and regression tests for the prompt evaluation harness."""

import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from run_eval import (
    REQUIRED_KEYS_B,
    REQUIRED_KEYS_C,
    evaluate_column,
    find_regressions,
    load_eval_cases,
    load_eval_results,
    summarize,
)


class TestPromptEvalHarness(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = load_eval_cases(ROOT / "eval_set" / "eval_cases.csv")
        cls.rows = load_eval_results(ROOT / "results" / "eval_results.csv")

    def test_dataset_and_results_aligned(self) -> None:
        self.assertEqual(len(self.cases), 25)
        self.assertEqual(len(self.rows), 25)
        self.assertEqual(set(self.cases.keys()), {r["eval_id"] for r in self.rows})

    def test_prompt_c_beats_prompt_b_without_regressions(self) -> None:
        scores_b = evaluate_column(self.cases, self.rows, "prompt_b_output", REQUIRED_KEYS_B)
        scores_c = evaluate_column(self.cases, self.rows, "prompt_c_output", REQUIRED_KEYS_C)
        summary_b = summarize(scores_b)
        summary_c = summarize(scores_c)

        self.assertGreater(summary_c["passed"], summary_b["passed"])
        self.assertEqual(summary_c["schema"], 25)
        self.assertEqual(find_regressions(scores_b, scores_c), [])


if __name__ == "__main__":
    unittest.main()
