#!/usr/bin/env python3
"""Unit tests for receipts_scorer.py (stdlib unittest only)."""

from __future__ import annotations

import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import receipts_scorer as rs

KIT_DIR = Path(__file__).resolve().parent
SCHEMA = rs.load_schema(KIT_DIR / "receipts_schema.json")


def _base_row(**overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "workflow_id": "wf-test-1",
        "industry": "professional services",
        "workflow_name": "Citation check",
        "period": "2026-Q4",
        "outputs_total": 100,
        "outputs_checked": 80,
        "outputs_wrong_or_reworked": 1,
        "verification_required": "yes",
        "verification_confirmed": "yes",
        "rollback_or_stop": "tested",
        "audit_trail": "yes",
        "hours_saved_claimed": 50.0,
        "hours_saved_verified": 20.0,
        "cost_delta_verified": -5000.0,
        "roi_tracked": "yes",
        "data_label": "synthetic",
        "source_note": "unit test",
    }
    row.update(overrides)
    return row


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fieldnames})


class TestTierBoundaries(unittest.TestCase):
    def test_exact_now_boundaries(self) -> None:
        # coverage == 0.80, error_rate == 0.02 -> Now
        row = _base_row(outputs_total=100, outputs_checked=80, outputs_wrong_or_reworked=0)
        res = rs.score_row(row, SCHEMA["thresholds"])
        self.assertEqual(res["tier"], "Now")
        self.assertEqual(res["reasons"], ["all_now_gates_passed"])

        row_exact_err = _base_row(
            outputs_total=100, outputs_checked=100, outputs_wrong_or_reworked=2
        )
        res2 = rs.score_row(row_exact_err, SCHEMA["thresholds"])
        self.assertEqual(res2["error_rate"], 0.02)
        self.assertEqual(res2["tier"], "Now")

    def test_just_outside_now_goes_to_next(self) -> None:
        # coverage 0.79 < 0.80 -> Next
        r_cov = rs.score_row(
            _base_row(outputs_total=100, outputs_checked=79, outputs_wrong_or_reworked=1),
            SCHEMA["thresholds"],
        )
        self.assertEqual(r_cov["tier"], "Next")
        self.assertTrue(any("check_coverage" in x for x in r_cov["reasons"]))

        # error_rate 3/100 = 0.03 > 0.02 -> Next
        r_err = rs.score_row(
            _base_row(outputs_total=100, outputs_checked=100, outputs_wrong_or_reworked=3),
            SCHEMA["thresholds"],
        )
        self.assertEqual(r_err["tier"], "Next")
        self.assertTrue(any("error_rate" in x for x in r_err["reasons"]))

    def test_exact_not_yet_boundaries(self) -> None:
        # coverage == 0.20, error_rate == 0.10 -> Next (NOT Not yet)
        row = _base_row(outputs_total=100, outputs_checked=20, outputs_wrong_or_reworked=2)
        res = rs.score_row(row, SCHEMA["thresholds"])
        self.assertEqual(res["check_coverage"], 0.20)
        self.assertEqual(res["error_rate"], 0.10)
        self.assertEqual(res["tier"], "Next")

        # coverage 0.19 < 0.20 -> Not yet
        r_low_cov = rs.score_row(
            _base_row(outputs_total=100, outputs_checked=19, outputs_wrong_or_reworked=0),
            SCHEMA["thresholds"],
        )
        self.assertEqual(r_low_cov["tier"], "Not yet")

        # error_rate 11/100 = 0.11 > 0.10 -> Not yet
        r_high_err = rs.score_row(
            _base_row(outputs_total=100, outputs_checked=100, outputs_wrong_or_reworked=11),
            SCHEMA["thresholds"],
        )
        self.assertEqual(r_high_err["tier"], "Not yet")

    def test_zero_checked_and_zero_total(self) -> None:
        r0 = rs.score_row(
            _base_row(outputs_total=100, outputs_checked=0, outputs_wrong_or_reworked=0),
            SCHEMA["thresholds"],
        )
        self.assertEqual(r0["tier"], "Not yet")
        self.assertIsNone(r0["error_rate"])
        self.assertIn("outputs_checked=0", r0["reasons"])

        r00 = rs.score_row(
            _base_row(outputs_total=0, outputs_checked=0, outputs_wrong_or_reworked=0),
            SCHEMA["thresholds"],
        )
        self.assertEqual(r00["tier"], "Not yet")
        self.assertIsNone(r00["check_coverage"])
        self.assertIsNone(r00["error_rate"])


class TestGateRules(unittest.TestCase):
    def test_verification_unknown_when_required_is_not_yet(self) -> None:
        res = rs.score_row(
            _base_row(verification_required="yes", verification_confirmed="unknown"),
            SCHEMA["thresholds"],
        )
        self.assertEqual(res["tier"], "Not yet")
        self.assertTrue(any("verification_confirmed=unknown" in x for x in res["reasons"]))

    def test_verification_not_required_can_reach_now(self) -> None:
        res = rs.score_row(
            _base_row(verification_required="no", verification_confirmed="unknown"),
            SCHEMA["thresholds"],
        )
        self.assertEqual(res["tier"], "Now")

    def test_audit_trail_no_is_not_yet_partial_is_next(self) -> None:
        r_no = rs.score_row(_base_row(audit_trail="no"), SCHEMA["thresholds"])
        self.assertEqual(r_no["tier"], "Not yet")
        self.assertIn("audit_trail=no", r_no["reasons"])

        r_partial = rs.score_row(_base_row(audit_trail="partial"), SCHEMA["thresholds"])
        self.assertEqual(r_partial["tier"], "Next")

    def test_rollback_untested_is_next(self) -> None:
        res = rs.score_row(_base_row(rollback_or_stop="untested"), SCHEMA["thresholds"])
        self.assertEqual(res["tier"], "Next")
        self.assertTrue(any("rollback_or_stop=untested" in x for x in res["reasons"]))

    def test_claimed_only_savings_cannot_reach_now(self) -> None:
        res = rs.score_row(
            _base_row(hours_saved_claimed=200.0, hours_saved_verified=None, cost_delta_verified=None),
            SCHEMA["thresholds"],
        )
        self.assertEqual(res["verified_saving"], "no")
        self.assertEqual(res["tier"], "Next")

    def test_cost_delta_negative_alone_qualifies_as_verified_saving(self) -> None:
        res = rs.score_row(
            _base_row(hours_saved_verified=None, cost_delta_verified=-1500.0),
            SCHEMA["thresholds"],
        )
        self.assertEqual(res["verified_saving"], "yes")
        self.assertEqual(res["tier"], "Now")


class TestSchemaValidation(unittest.TestCase):
    def _run_cli_on_rows(
        self, rows: list[dict[str, object]], budget_rows: list[dict[str, object]] | None = None
    ) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            rec_path = p / "rec.csv"
            _write_csv(rec_path, list(SCHEMA["receipts_columns"].keys()), rows)
            argv = [str(rec_path)]
            if budget_rows is not None:
                bud_path = p / "bud.csv"
                _write_csv(bud_path, list(SCHEMA["budget_columns"].keys()), budget_rows)
                argv += ["--budget", str(bud_path)]
            out_buf, err_buf = io.StringIO(), io.StringIO()
            with redirect_stdout(out_buf), redirect_stderr(err_buf):
                code = rs.main(argv)
            return code, out_buf.getvalue(), err_buf.getvalue()

    def test_bad_enum_exits_2_with_row_and_column(self) -> None:
        code, _, err = self._run_cli_on_rows([_base_row(audit_trail="complete")])
        self.assertEqual(code, 2)
        self.assertIn("Row 2", err)
        self.assertIn("audit_trail", err)

    def test_negative_count_exits_2(self) -> None:
        code, _, err = self._run_cli_on_rows([_base_row(outputs_checked=-1)])
        self.assertEqual(code, 2)
        self.assertIn("outputs_checked", err)

    def test_checked_exceeds_total_exits_2(self) -> None:
        code, _, err = self._run_cli_on_rows(
            [_base_row(outputs_total=50, outputs_checked=60, outputs_wrong_or_reworked=0)]
        )
        self.assertEqual(code, 2)
        self.assertIn("outputs_checked", err)

    def test_reworked_exceeds_checked_exits_2(self) -> None:
        code, _, err = self._run_cli_on_rows(
            [_base_row(outputs_total=50, outputs_checked=20, outputs_wrong_or_reworked=25)]
        )
        self.assertEqual(code, 2)
        self.assertIn("outputs_wrong_or_reworked", err)

    def test_baseline_months_zero_rejected_with_exit_2(self) -> None:
        bad_budget = {
            "workflow_id": "wf-test-1",
            "industry": "professional services",
            "baseline_ai_spend_2026": 10000,
            "baseline_period": "2026-FY",
            "baseline_months": 0,
            "rework_cost_2026": 1000,
            "verified_savings_2026": 20000,
            "proposed_2027_ai_spend": 12000,
        }
        code, _, err = self._run_cli_on_rows([_base_row()], [bad_budget])
        self.assertEqual(code, 2)
        self.assertIn("baseline_months", err)


class TestBudgetRules(unittest.TestCase):
    def _budget(self, **overrides: object) -> dict[str, object]:
        row: dict[str, object] = {
            "workflow_id": "wf-test-1",
            "industry": "manufacturing",
            "baseline_ai_spend_2026": 60000.0,
            "baseline_period": "2026-FY",
            "baseline_months": 12,
            "rework_cost_2026": 0.0,
            "verified_savings_2026": 50000.0,
            "proposed_2027_ai_spend": 60000.0,
        }
        row.update(overrides)
        return row

    def test_net_2026_value_subtracts_baseline_spend_and_rework(self) -> None:
        # Av's exact example: $60k deployment that saved $50k is -$10k net -> review_economics
        scored = rs.score_row(_base_row(), SCHEMA["thresholds"])
        self.assertEqual(scored["tier"], "Now")
        joined = rs.attach_budget(scored, self._budget())
        self.assertEqual(joined["net_2026_value"], -10000.0)
        self.assertEqual(joined["budget_flag"], "review_economics")

    def test_now_with_positive_net_value_is_fund_with_receipt(self) -> None:
        scored = rs.score_row(_base_row(), SCHEMA["thresholds"])
        joined = rs.attach_budget(
            scored,
            self._budget(
                baseline_ai_spend_2026=40000.0,
                rework_cost_2026=5000.0,
                verified_savings_2026=90000.0,
                proposed_2027_ai_spend=42500.0,
                baseline_months=12,
            ),
        )
        self.assertEqual(joined["net_2026_value"], 45000.0)
        self.assertEqual(joined["budget_flag"], "fund_with_receipt")
        # monthly_net = (90000 - 5000) / 12 = 7083.3333; payback = 42500 / 7083.3333 = 6.0
        self.assertEqual(joined["payback_months_modelled"], 6.0)

    def test_now_with_missing_net_value_is_review_economics(self) -> None:
        scored = rs.score_row(_base_row(), SCHEMA["thresholds"])
        joined = rs.attach_budget(scored, self._budget(verified_savings_2026=None))
        self.assertIsNone(joined["net_2026_value"])
        self.assertEqual(joined["budget_flag"], "review_economics")

    def test_payback_no_payback_when_monthly_net_nonpositive(self) -> None:
        scored = rs.score_row(_base_row(), SCHEMA["thresholds"])
        joined = rs.attach_budget(
            scored,
            self._budget(rework_cost_2026=50000.0, verified_savings_2026=50000.0),
        )
        self.assertEqual(joined["payback_months_modelled"], "no_payback")

        joined_neg = rs.attach_budget(
            scored,
            self._budget(rework_cost_2026=60000.0, verified_savings_2026=40000.0),
        )
        self.assertEqual(joined_neg["payback_months_modelled"], "no_payback")

    def test_not_yet_always_hold_or_cut_regardless_of_2027_spend(self) -> None:
        not_yet = rs.score_row(_base_row(audit_trail="no"), SCHEMA["thresholds"])
        self.assertEqual(not_yet["tier"], "Not yet")
        for spend_2027 in (80000.0, 60000.0, 30000.0):
            joined = rs.attach_budget(
                not_yet,
                self._budget(
                    baseline_ai_spend_2026=60000.0,
                    verified_savings_2026=200000.0,
                    proposed_2027_ai_spend=spend_2027,
                ),
            )
            self.assertEqual(joined["budget_flag"], "hold_or_cut")

    def test_next_is_pilot_budget_only(self) -> None:
        nxt = rs.score_row(_base_row(rollback_or_stop="untested"), SCHEMA["thresholds"])
        self.assertEqual(nxt["tier"], "Next")
        joined = rs.attach_budget(nxt, self._budget())
        self.assertEqual(joined["budget_flag"], "pilot_budget_only")

    def test_missing_budget_row_is_no_budget_data(self) -> None:
        scored = rs.score_row(_base_row(), SCHEMA["thresholds"])
        joined = rs.attach_budget(scored, None)
        self.assertEqual(joined["budget_flag"], "no_budget_data")

    def test_zero_baseline_spend_handles_division_cleanly(self) -> None:
        scored = rs.score_row(_base_row(), SCHEMA["thresholds"])
        joined = rs.attach_budget(
            scored,
            self._budget(
                baseline_ai_spend_2026=0.0,
                rework_cost_2026=0.0,
                verified_savings_2026=12000.0,
                proposed_2027_ai_spend=6000.0,
            ),
        )
        self.assertIsNone(joined["spend_change_2027_pct"])
        self.assertEqual(joined["net_2026_value"], 12000.0)
        self.assertEqual(joined["payback_months_modelled"], 6.0)
        self.assertEqual(joined["budget_flag"], "fund_with_receipt")


class TestStarterDataAndFixtures(unittest.TestCase):
    def test_starter_receipts_with_budget_cover_all_flags(self) -> None:
        results = rs.score_receipts(
            KIT_DIR / "receipts.csv",
            KIT_DIR / "receipts_schema.json",
            KIT_DIR / "budget_reset_worksheet.csv",
        )
        by_id = {r["workflow_id"]: r for r in results}
        self.assertEqual(by_id["mfg-visual-qc-01"]["tier"], "Now")
        self.assertEqual(by_id["mfg-visual-qc-01"]["budget_flag"], "fund_with_receipt")
        self.assertEqual(by_id["hc-ambient-note-01"]["tier"], "Now")
        self.assertEqual(by_id["hc-ambient-note-01"]["budget_flag"], "review_economics")
        self.assertEqual(by_id["me-adops-pacing-01"]["tier"], "Next")
        self.assertEqual(by_id["me-adops-pacing-01"]["budget_flag"], "pilot_budget_only")
        self.assertEqual(by_id["ps-citation-check-01"]["tier"], "Not yet")
        self.assertEqual(by_id["ps-citation-check-01"]["budget_flag"], "hold_or_cut")
        self.assertEqual(by_id["gov-resident-reply-01"]["tier"], "Not yet")
        self.assertEqual(by_id["gov-resident-reply-01"]["budget_flag"], "hold_or_cut")

    def test_ps_failure_paths_fixtures(self) -> None:
        results = rs.score_receipts(
            KIT_DIR / "ps_failure_paths.csv", KIT_DIR / "receipts_schema.json"
        )
        by_id = {r["workflow_id"]: r for r in results}
        self.assertEqual(len(results), 4)
        self.assertEqual(by_id["ps-fail-01-unconfirmed-check"]["tier"], "Not yet")
        self.assertEqual(by_id["ps-fail-02-reverification-contradicted"]["tier"], "Not yet")
        self.assertEqual(by_id["ps-fail-03-real-source-wrong-point"]["tier"], "Next")
        self.assertEqual(by_id["ps-fail-04-untracked-saving"]["tier"], "Next")

    def test_determinism_and_cli_formats(self) -> None:
        for fmt in ("table", "markdown", "json", "csv"):
            out1, out2 = io.StringIO(), io.StringIO()
            argv = [
                str(KIT_DIR / "receipts.csv"),
                "--budget",
                str(KIT_DIR / "budget_reset_worksheet.csv"),
                "--format",
                fmt,
            ]
            with redirect_stdout(out1):
                c1 = rs.main(argv)
            with redirect_stdout(out2):
                c2 = rs.main(argv)
            self.assertEqual(c1, 0)
            self.assertEqual(c2, 0)
            self.assertEqual(out1.getvalue(), out2.getvalue())
            if fmt == "json":
                parsed = json.loads(out1.getvalue())
                self.assertIn("configurable starting defaults", parsed["threshold_disclaimer"].lower())
                self.assertEqual(len(parsed["results"]), 5)

    def test_cli_out_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "out.json"
            code = rs.main(
                [
                    str(KIT_DIR / "receipts.csv"),
                    "--budget",
                    str(KIT_DIR / "budget_reset_worksheet.csv"),
                    "--out",
                    str(out_path),
                ]
            )
            self.assertEqual(code, 0)
            data = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(len(data["results"]), 5)


if __name__ == "__main__":
    unittest.main()
