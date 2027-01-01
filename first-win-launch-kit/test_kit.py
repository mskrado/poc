"""Offline unittest suite for the First-Win Launch Kit. Standard library only."""

from __future__ import annotations

import copy
import csv
import io
import itertools
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT_DIR))

import check_handoff as ch  # noqa: E402
import payback_log as pl  # noqa: E402
import picker  # noqa: E402

PROFILES = sorted((KIT_DIR / "profiles").glob("*.json"))
EXPECTED_INDUSTRIES = {
    "retail & e-commerce",
    "real estate & construction",
    "energy & utilities",
    "education",
    "hospitality & travel",
}


def run_cli(module, argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = module.main(argv)
    return code, out.getvalue(), err.getvalue()


class PickerTests(unittest.TestCase):
    def base(self, **kw):
        row = dict(candidate_id="c", industry="education", task="t", weekly_volume=4,
                   reversibility=4, live_data_readiness=4, handoff_clarity=4, check_cost=4,
                   data_label="example")
        row.update(kw)
        return picker.normalise_row(row, "test")

    def test_seed_has_one_row_per_industry(self):
        rows = picker.load_candidates_csv(KIT_DIR / "candidates.csv")
        self.assertGreaterEqual(len(rows), 5)
        self.assertTrue(EXPECTED_INDUSTRIES <= {r["industry"] for r in rows})
        self.assertTrue(all(r["data_label"] == "example" for r in rows))

    def test_seed_shows_all_three_verdicts(self):
        rows = picker.load_candidates_csv(KIT_DIR / "candidates.csv")
        verdicts = {picker.score_candidate(r)["verdict"] for r in rows}
        self.assertEqual(verdicts, {picker.SHIP, picker.PILOT, picker.SKIP})

    def test_education_row_is_lesson_prep(self):
        rows = picker.load_candidates_csv(KIT_DIR / "candidates.csv")
        edu = [r for r in rows if r["industry"] == "education"]
        self.assertTrue(edu)
        for r in edu:
            self.assertIn("lesson", r["task"].lower())
            self.assertNotIn("iep", r["task"].lower())

    def test_ship_boundary_total_20(self):
        self.assertEqual(picker.score_candidate(self.base(weekly_volume=4))["verdict"], picker.SHIP)
        self.assertEqual(picker.score_candidate(self.base(weekly_volume=3))["verdict"], picker.PILOT)

    def test_low_reversibility_skips_even_with_high_total(self):
        r = picker.score_candidate(self.base(reversibility=2, weekly_volume=5, live_data_readiness=5,
                                             handoff_clarity=5, check_cost=5))
        self.assertEqual(r["verdict"], picker.SKIP)

    def test_unclear_handoff_blocks_ship(self):
        r = picker.score_candidate(self.base(handoff_clarity=3, weekly_volume=5))
        self.assertEqual(r["verdict"], picker.PILOT)

    def test_low_total_skips(self):
        r = picker.score_candidate(self.base(weekly_volume=1, reversibility=3, live_data_readiness=1,
                                             handoff_clarity=3, check_cost=1))
        self.assertEqual(r["verdict"], picker.SKIP)

    def test_every_verdict_has_reasons(self):
        for r in picker.load_candidates_csv(KIT_DIR / "candidates.csv"):
            self.assertTrue(picker.score_candidate(r)["reasons"])

    def test_out_of_range_score_exits_2(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.csv"
            p.write_text("candidate_id,industry,task,weekly_volume,reversibility,live_data_readiness,"
                         "handoff_clarity,check_cost,data_label\nx,education,t,6,4,4,4,4,example\n")
            code, _, err = run_cli(picker, [str(p)])
        self.assertEqual(code, 2)
        self.assertIn("weekly_volume", err)

    def test_deterministic(self):
        a = run_cli(picker, [])[1]
        b = run_cli(picker, [])[1]
        self.assertEqual(a, b)


def make_week(base_min=60, ai_min=40, base_rework=10, ai_rework=5, handled=(20, 5), overridden=1,
              revenue=0.0, variable=0.0, fee=0.0, tool=5.0, rate=30.0):
    rows = []
    for day in range(1, 6):
        rows.append(dict(workflow_id="w", industry="education", phase="baseline", day=day,
                         active_minutes=base_min, rework_minutes=base_rework, autonomous_count=0,
                         escalated_count=0, overridden_count=0, loaded_hourly_rate=rate,
                         gross_incremental_revenue=0, variable_cost=0, channel_royalty_fee=0,
                         tool_spend=0, data_label="example"))
        rows.append(dict(workflow_id="w", industry="education", phase="ai_assisted", day=day,
                         active_minutes=ai_min, rework_minutes=ai_rework, autonomous_count=handled[0],
                         escalated_count=handled[1], overridden_count=overridden, loaded_hourly_rate=rate,
                         gross_incremental_revenue=revenue, variable_cost=variable,
                         channel_royalty_fee=fee, tool_spend=tool, data_label="example"))
    return pl.normalise_rows(rows, "test")


class PaybackTests(unittest.TestCase):
    def test_hours_saved_and_projection(self):
        r = pl.analyse(make_week())
        # per day saved: (70 - 45) = 25 min, x5 days = 125 min = 2.0833 h; x6 = 12.5 h
        self.assertAlmostEqual(r["hours_saved_week"], 125 / 60)
        self.assertAlmostEqual(r["hours_saved_30d_projected"], 12.5)

    def test_net_contribution_formula(self):
        r = pl.analyse(make_week(revenue=100, variable=30, fee=10, tool=5))
        self.assertAlmostEqual(r["net_contribution_week"], 5 * (100 - 30 - 10 - 5))
        self.assertAlmostEqual(r["net_contribution_30d_projected"], 6 * 5 * 55)

    def test_net_contribution_reported_separately(self):
        r = pl.analyse(make_week(revenue=100, variable=30, fee=10, tool=5))
        text = pl.format_report([r])
        self.assertIn("Hours saved (reported on its own)", text)
        self.assertIn("net_contribution (cash only, reported on its own)", text)
        self.assertNotIn("total payback", text.lower())
        combined = r["labour_value_of_hours_saved_30d"] + r["net_contribution_30d_projected"]
        self.assertNotIn(f"{combined:,.2f}", text)

    def test_keep(self):
        self.assertEqual(pl.analyse(make_week())["verdict"], "Keep")

    def test_tune_when_rework_rises(self):
        self.assertEqual(pl.analyse(make_week(ai_rework=20))["verdict"], "Tune")

    def test_tune_when_override_between_thresholds(self):
        self.assertEqual(pl.analyse(make_week(overridden=4))["verdict"], "Tune")  # 4/25 = 0.16

    def test_tune_when_revenue_workflow_has_negative_net_contribution(self):
        r = pl.analyse(make_week(revenue=10, variable=30, fee=5, tool=5))
        self.assertEqual(r["verdict"], "Tune")

    def test_stop_on_high_override(self):
        self.assertEqual(pl.analyse(make_week(overridden=7))["verdict"], "Stop")  # 7/25 = 0.28

    @staticmethod
    def one_hour_week(**kw):
        # Saves 12 minutes a day x 5 days = 1 hour over the measured window; at $30/h = $30.
        args = dict(base_min=60, ai_min=48, base_rework=0, ai_rework=0, tool=0.0, rate=30.0)
        args.update(kw)
        return make_week(**args)

    def test_net_value_formula(self):
        r = pl.analyse(self.one_hour_week(revenue=20, variable=5, fee=3, tool=2))
        self.assertAlmostEqual(r["net_contribution_week"], 50.0)
        self.assertAlmostEqual(r["hours_saved_week"], 1.0)
        self.assertAlmostEqual(r["net_value"], 50.0 + 1.0 * 30.0)

    def test_net_value_is_its_own_line(self):
        r = pl.analyse(self.one_hour_week(tool=2))
        text = pl.format_report([r])
        lines = [line for line in text.splitlines() if line.startswith("net_value")]
        self.assertEqual(len(lines), 1)
        self.assertIn("$20.00", lines[0])
        self.assertIn("net_contribution (cash only, reported on its own)", text)
        self.assertIn("week: -$10.00", text)
        self.assertEqual(r["net_contribution_week"], -10.0)

    def test_keep_when_net_value_positive_without_revenue(self):
        r = pl.analyse(self.one_hour_week(tool=5))  # net_value = -25 + 30 = 5
        self.assertLess(r["net_contribution_week"], 0)
        self.assertAlmostEqual(r["net_value"], 5.0)
        self.assertEqual(r["verdict"], "Keep")

    def test_keep_when_net_value_exactly_zero(self):
        for final in (False, True):
            with self.subTest(final=final):
                r = pl.analyse(self.one_hour_week(tool=6), final=final)
                self.assertEqual(r["net_value"], 0.0)
                self.assertEqual(r["verdict"], "Keep")

    def test_tune_when_tool_spend_makes_net_value_negative(self):
        r = pl.analyse(self.one_hour_week(tool=7))  # net_value = -35 + 30 = -5
        self.assertAlmostEqual(r["net_value"], -5.0)
        self.assertEqual(r["verdict"], "Tune")
        self.assertEqual(r["suggestions"], ["Cut the tool fee or raise workflow volume, then log another week."])
        self.assertIn("Cut the tool fee or raise workflow volume", pl.format_report([r]))

    def test_tune_when_revenue_workflow_has_negative_net_value(self):
        r = pl.analyse(self.one_hour_week(revenue=10, variable=20, fee=5, tool=2))
        self.assertLess(r["net_value"], 0)
        self.assertEqual(r["verdict"], "Tune")
        self.assertTrue(r["suggestions"])

    def test_stop_when_final_and_net_value_negative(self):
        for kw in (dict(tool=7), dict(revenue=10, variable=20, fee=5, tool=2)):
            with self.subTest(kw=kw):
                r = pl.analyse(self.one_hour_week(**kw), final=True)
                self.assertLess(r["net_value"], 0)
                self.assertEqual(r["verdict"], "Stop")
                self.assertTrue(r["february_final"])

    def test_final_does_not_stop_positive_net_value(self):
        r = pl.analyse(self.one_hour_week(tool=1), final=True)
        self.assertEqual(r["verdict"], "Keep")

    def test_revenue_workflow_negative_contribution_tunes_despite_positive_net_value(self):
        rows = self.one_hour_week(revenue=10, variable=5, fee=2, tool=5)  # nc = -10, net_value = 20
        for final in (False, True):
            with self.subTest(final=final):
                r = pl.analyse(rows, final=final)
                self.assertLess(r["net_contribution_week"], 0)
                self.assertGreater(r["net_value"], 0)
                self.assertEqual(r["verdict"], "Tune")

    def test_positive_net_value_still_needs_quality_conditions(self):
        for kw in (dict(overridden=4), dict(ai_rework=2)):
            with self.subTest(kw=kw):
                r = pl.analyse(self.one_hour_week(**kw))
                self.assertGreater(r["net_value"], 0)
                self.assertEqual(r["verdict"], "Tune")

    def test_no_revenue_workflow_requires_hours_saved_for_keep(self):
        for ai_min in (60, 72):  # zero hours saved, and hours lost
            with self.subTest(ai_min=ai_min):
                r = pl.analyse(self.one_hour_week(ai_min=ai_min, tool=0, rate=30 if ai_min == 60 else 0))
                self.assertLessEqual(r["hours_saved_week"], 0)
                self.assertEqual(r["net_value"], 0)
                self.assertEqual(r["verdict"], "Tune")
                self.assertIn("hours saved <= 0 and no incremental revenue recorded", r["reasons"])

    def test_no_revenue_workflow_with_hours_saved_keeps(self):
        r = pl.analyse(self.one_hour_week(tool=0))
        self.assertGreater(r["hours_saved_week"], 0)
        self.assertEqual(r["verdict"], "Keep")

    def test_revenue_workflow_keeps_without_hours_saved(self):
        for ai_min in (60, 72):  # zero hours saved, and one hour lost
            for final in (False, True):
                with self.subTest(ai_min=ai_min, final=final):
                    r = pl.analyse(self.one_hour_week(ai_min=ai_min, revenue=20, tool=2), final=final)
                    self.assertLessEqual(r["hours_saved_week"], 0)
                    self.assertGreaterEqual(r["net_contribution_week"], 0)
                    self.assertGreaterEqual(r["net_value"], 0)
                    self.assertEqual(r["verdict"], "Keep")

    def test_revenue_workflow_without_hours_saved_still_needs_other_conditions(self):
        cases = {
            "negative contribution": dict(revenue=2, tool=5),
            "negative net value": dict(revenue=4, tool=2),
            "override": dict(revenue=20, tool=2, overridden=4),
            "rework": dict(revenue=20, tool=2, ai_rework=3),
        }
        for name, kw in cases.items():
            with self.subTest(case=name):
                r = pl.analyse(self.one_hour_week(ai_min=72, **kw))
                self.assertLess(r["hours_saved_week"], 0)
                self.assertEqual(r["verdict"], "Tune")
        r = pl.analyse(self.one_hour_week(ai_min=72, revenue=20, tool=2, overridden=7))
        self.assertEqual(r["verdict"], "Stop")
        r = pl.analyse(self.one_hour_week(ai_min=72, revenue=4, tool=2), final=True)
        self.assertEqual(r["verdict"], "Stop")

    def test_output_labels_hours_as_not_cash(self):
        r = pl.analyse(self.one_hour_week())
        text = pl.format_report([r])
        line = [x for x in text.splitlines() if x.startswith("net_value")][0]
        self.assertIn("hours valued at loaded rate, not cash saved", line)
        self.assertIn("not cash saved", r["net_value_note"])

    def test_education_profile_surfaces_hours_valuation_note(self):
        path = KIT_DIR / "profiles" / "education.json"
        note = json.loads(path.read_text())["hours_valuation_note"]
        for phrase in ("unpaid time", "loaded rate", "not banked cash", "time returned to teachers"):
            self.assertIn(phrase, note)
        for fmt in ("text", "json"):
            with self.subTest(fmt=fmt):
                code, out, err = run_cli(pl, ["--profile", str(path), "--format", fmt])
                self.assertEqual(code, 0, err)
                if fmt == "json":
                    self.assertEqual(json.loads(out)[0]["hours_valuation_note"], note)
                else:
                    lines = out.splitlines()
                    i = next(i for i, x in enumerate(lines) if x.startswith("net_value"))
                    self.assertEqual(lines[i + 1].strip(), note)

    def test_no_hours_saved_and_no_contribution(self):
        rows = make_week(ai_min=70)
        self.assertEqual(pl.analyse(rows)["verdict"], "Tune")
        self.assertEqual(pl.analyse(rows, final=True)["verdict"], "Stop")

    def write_log(self, td, rows, final_value=None):
        path = Path(td) / "week.csv"
        cols = list(pl.REQUIRED_COLUMNS)
        if final_value is not None:
            cols.append("february_final")
        with path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for row in rows:
                row = dict(row)
                if final_value is not None:
                    row["february_final"] = final_value
                w.writerow(row)
        return path

    def test_cli_final_flag(self):
        with tempfile.TemporaryDirectory() as td:
            path = self.write_log(td, self.one_hour_week(tool=7))
            code, out, err = run_cli(pl, [str(path), "--format", "json"])
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)[0]["verdict"], "Tune")
            code, out, err = run_cli(pl, [str(path), "--format", "json", "--final"])
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)[0]["verdict"], "Stop")

    def test_february_final_column(self):
        with tempfile.TemporaryDirectory() as td:
            for value, expected in (("yes", "Stop"), ("no", "Tune"), ("", "Tune")):
                with self.subTest(value=value):
                    path = self.write_log(td, self.one_hour_week(tool=7), final_value=value)
                    code, out, err = run_cli(pl, [str(path), "--format", "json"])
                    self.assertEqual(code, 0, err)
                    self.assertEqual(json.loads(out)[0]["verdict"], expected)
            path = self.write_log(td, self.one_hour_week(tool=7), final_value="maybe")
            code, _, err = run_cli(pl, [str(path)])
            self.assertEqual(code, 2)
            self.assertIn("february_final", err)

    def test_profile_final_flag(self):
        source = json.loads((KIT_DIR / "profiles" / "education.json").read_text())
        rows = self.one_hour_week(tool=7)
        source["week_log"] = [{c: r[c] for c in pl.REQUIRED_COLUMNS} for r in rows]
        for row in source["week_log"]:
            for c in ("workflow_id", "industry"):
                row.pop(c)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            path.write_text(json.dumps(source))
            code, out, _ = run_cli(pl, ["--profile", str(path), "--format", "json"])
            self.assertEqual(json.loads(out)[0]["verdict"], "Tune")
            code, out, _ = run_cli(pl, ["--profile", str(path), "--format", "json", "--final"])
            self.assertEqual(json.loads(out)[0]["verdict"], "Stop")
            source["february_final"] = True
            path.write_text(json.dumps(source))
            code, out, _ = run_cli(pl, ["--profile", str(path), "--format", "json"])
            self.assertEqual(json.loads(out)[0]["verdict"], "Stop")

    def test_override_rate(self):
        r = pl.analyse(make_week(handled=(20, 5), overridden=1))
        self.assertAlmostEqual(r["override_rate"], 0.04)

    def test_requires_five_days_per_phase(self):
        rows = make_week()[:-1]
        with self.assertRaises(pl.InputError):
            pl.analyse(rows)

    def test_sample_week_runs_and_has_all_verdicts(self):
        results = pl.analyse_all(pl.load_week_csv(KIT_DIR / "sample_week.csv"))
        self.assertEqual({r["verdict"] for r in results}, {"Keep", "Tune", "Stop"})

    def test_bad_phase_exits_2(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.csv"
            src = (KIT_DIR / "sample_week.csv").read_text().replace("baseline", "before", 1)
            p.write_text(src)
            code, _, err = run_cli(pl, [str(p)])
        self.assertEqual(code, 2)
        self.assertIn("phase", err)


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.rules = ch.load_rules()
        self.cases = {c["case_id"]: c for c in self.rules["seeded_cases"]}

    def test_gate_config_never_auto_approves(self):
        self.assertIs(self.rules["human_signoff"]["required"], True)
        self.assertIs(self.rules["human_signoff"]["auto_approve"], False)

    def test_rules_reject_auto_approve_true(self):
        bad = copy.deepcopy(self.rules)
        bad["human_signoff"]["auto_approve"] = True
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "rules.json"
            p.write_text(json.dumps(bad))
            with self.assertRaises(ch.InputError):
                ch.load_rules(p)

    def test_four_seeded_escalations_route_to_person_with_context(self):
        expected = {
            "esc-missing-record": "missing_live_record",
            "esc-policy-exception": "policy_exception",
            "esc-low-confidence": "low_confidence",
            "esc-human-request": "human_request",
        }
        for cid, trig in expected.items():
            with self.subTest(case=cid):
                r = ch.check_case(self.cases[cid], self.rules)
                self.assertEqual(r["status"], ch.ESCALATED)
                self.assertIn(trig, r["triggers"])
                self.assertTrue(r["routed_to"])
                for field in ("case_id", "industry", "summary", "record_ref", "confidence"):
                    self.assertIsNotNone(r["context"][field])
                self.assertTrue(r["context"]["details"])

    def test_clean_case_waits_for_signoff(self):
        r = ch.check_case(self.cases["clean-awaiting-signoff"], self.rules)
        self.assertEqual(r["status"], ch.AWAITING)

    def test_named_person_signoff_is_recorded(self):
        r = ch.check_case(self.cases["clean-signed-by-teacher"], self.rules)
        self.assertEqual(r["status"], ch.SIGNED)
        self.assertEqual(r["signed_by"], "example teacher")
        self.assertFalse(r["approved_by_checker"])

    def test_system_signoff_is_rejected(self):
        r = ch.check_case(self.cases["forged-auto-approval"], self.rules)
        self.assertEqual(r["status"], ch.REJECTED)

    def test_signoff_does_not_clear_escalation(self):
        case = dict(self.cases["esc-policy-exception"])
        case["human_signoff"] = {"signed_by": "example manager", "decision": "approved"}
        self.assertEqual(ch.check_case(case, self.rules)["status"], ch.ESCALATED)

    def test_missing_confidence_counts_as_low(self):
        case = dict(self.cases["clean-awaiting-signoff"])
        case["confidence"] = None
        self.assertIn("low_confidence", ch.check_case(case, self.rules)["triggers"])

    def test_no_case_can_auto_approve(self):
        """Exhaustive over trigger combinations and sign-off shapes."""
        signoffs = [None, {"signed_by": "system", "decision": "approved"},
                    {"signed_by": "", "decision": "approved"},
                    {"signed_by": "auto", "decision": "approved"},
                    {"signed_by": "example person", "decision": "approved"},
                    "approved", True]
        checked = 0
        for live, policy, conf, human, signoff in itertools.product(
                [True, False, None], [True, False], [0.1, 0.8, 0.99, None], [True, False], signoffs):
            case = {"case_id": "x", "industry": "education", "summary": "s", "record_ref": "r",
                    "live_record_found": live, "policy_exception": policy, "confidence": conf,
                    "human_requested": human}
            if signoff is not None:
                case["human_signoff"] = signoff
            r = ch.check_case(case, self.rules)
            checked += 1
            self.assertIs(r["approved_by_checker"], False)
            self.assertIs(r["human_signoff_required"], True)
            self.assertIn(r["status"], {ch.ESCALATED, ch.AWAITING, ch.SIGNED, ch.REJECTED})
            self.assertNotIn("auto", r["status"])
            if r["status"] == ch.SIGNED:
                self.assertEqual(r["signed_by"], "example person")
                self.assertFalse(r["escalated"])
            if live is not True or policy or human or conf is None or conf < 0.8:
                self.assertEqual(r["status"], ch.ESCALATED)
        self.assertEqual(checked, 3 * 2 * 4 * 2 * 7)

    def test_cli_reports_zero_checker_approvals(self):
        code, out, _ = run_cli(ch, [])
        self.assertEqual(code, 0)
        self.assertIn("Approved by the checker: 0", out)


class ProfileTests(unittest.TestCase):
    def test_five_profiles_one_per_industry(self):
        self.assertEqual(len(PROFILES), 5)
        inds = {json.loads(p.read_text())["industry"] for p in PROFILES}
        self.assertEqual(inds, EXPECTED_INDUSTRIES)

    def test_profiles_labelled_example(self):
        for p in PROFILES:
            d = json.loads(p.read_text())
            self.assertEqual(d["data_label"], "example", p.name)
            self.assertIn("EXAMPLE DATA", d["example_data_notice"], p.name)
            self.assertTrue(all(r["data_label"] == "example" for r in d["week_log"]), p.name)

    def test_each_profile_runs_through_picker_and_payback(self):
        for p in PROFILES:
            with self.subTest(profile=p.name):
                code, out, err = run_cli(picker, ["--profile", str(p)])
                self.assertEqual(code, 0, err)
                self.assertIn("Ship in Jan", out)
                code, out, err = run_cli(pl, ["--profile", str(p)])
                self.assertEqual(code, 0, err)
                self.assertIn("Verdict (interim check):", out)
                self.assertIn("net_contribution", out)

    def test_education_profile_is_lesson_prep(self):
        d = json.loads((KIT_DIR / "profiles" / "education.json").read_text())
        text = json.dumps(d).lower()
        self.assertIn("lesson", d["workflow"].lower())
        self.assertIn("teacher reviews every output", text)
        self.assertNotIn("iep", text)

    def test_hospitality_profile_has_net_contribution_fields(self):
        d = json.loads((KIT_DIR / "profiles" / "hospitality-travel.json").read_text())
        for f in ("gross_incremental_revenue", "variable_cost", "channel_royalty_fee", "tool_spend"):
            self.assertIn(f, d["net_contribution_fields"])
        rows = pl.rows_from_profile(d)
        r = pl.analyse(rows)
        self.assertGreater(r["net_contribution_components_week"]["channel_royalty_fee"], 0)
        self.assertGreater(r["net_contribution_components_week"]["variable_cost"], 0)


class ContentRuleTests(unittest.TestCase):
    def test_no_platform_host_links(self):
        for p in KIT_DIR.rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts:
                self.assertNotIn("publishi" + ".ai", p.read_text(encoding="utf-8"), str(p))


if __name__ == "__main__":
    unittest.main()
