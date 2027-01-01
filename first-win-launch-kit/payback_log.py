#!/usr/bin/env python3
"""One-Week Time and Payback Log.

Standard library only (Python 3.11+). Deterministic and offline.

Compares a 5-day baseline with a 5-day AI-assisted run and reports, separately:
  * hours saved (and their labour value at the loaded hourly rate)
  * net_contribution = gross incremental revenue - variable cost
                      - channel/royalty fee - tool spend (cash only)
A third, separate line reports net_value over the measured 5-day window:
  net_value = net_contribution + (hours saved x loaded hourly rate)
Use --final, or set the optional february_final column, at the end of the
February check.

Projects hours saved and net_contribution to 30 days and gives a Keep / Tune / Stop verdict.

Input is a week-log CSV (long format, one row per day and phase) or a starter
profile JSON (--profile) whose week_log holds the same rows.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

KIT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT_DIR))

PHASES = ("baseline", "ai_assisted")
DAYS_PER_PHASE = 5
PROJECTION_DAYS = 30
SCALE = PROJECTION_DAYS / DAYS_PER_PHASE

# Configurable starting defaults, not a published benchmark.
DEFAULTS: dict[str, Any] = {
    "keep_max_override_rate": 0.10,
    "stop_min_override_rate": 0.25,
    "note": "Configurable starting defaults, not a published benchmark.",
}

REQUIRED_COLUMNS = [
    "workflow_id",
    "industry",
    "phase",
    "day",
    "active_minutes",
    "rework_minutes",
    "autonomous_count",
    "escalated_count",
    "overridden_count",
    "loaded_hourly_rate",
    "gross_incremental_revenue",
    "variable_cost",
    "channel_royalty_fee",
    "tool_spend",
    "data_label",
]

MONEY_COLUMNS = [
    "gross_incremental_revenue",
    "variable_cost",
    "channel_royalty_fee",
    "tool_spend",
]


class InputError(ValueError):
    """Raised when a week log is malformed."""


def _num(raw: Any, where: str, col: str, integer: bool = False) -> float:
    text = "" if raw is None else str(raw).strip()
    if text == "":
        raise InputError(f"{where}, column '{col}': required number is blank")
    try:
        val = float(text)
    except ValueError as exc:
        raise InputError(f"{where}, column '{col}': expected number, got {raw!r}") from exc
    if val < 0:
        raise InputError(f"{where}, column '{col}': negative value {val}")
    if integer and val != int(val):
        raise InputError(f"{where}, column '{col}': expected whole number, got {raw!r}")
    return val


def normalise_rows(rows: list[dict[str, Any]], source: str) -> list[dict[str, Any]]:
    out = []
    for i, r in enumerate(rows, start=1):
        where = f"{source} row {i}"
        phase = str(r.get("phase") or "").strip()
        if phase not in PHASES:
            raise InputError(f"{where}, column 'phase': expected one of {list(PHASES)}, got {phase!r}")
        row: dict[str, Any] = {
            "workflow_id": str(r.get("workflow_id") or "").strip(),
            "industry": str(r.get("industry") or "").strip(),
            "phase": phase,
            "day": int(_num(r.get("day"), where, "day", integer=True)),
            "data_label": str(r.get("data_label") or "").strip() or "unlabelled",
        }
        if not row["workflow_id"]:
            raise InputError(f"{where}, column 'workflow_id': required text is blank")
        for col in ("active_minutes", "rework_minutes", "loaded_hourly_rate", *MONEY_COLUMNS):
            row[col] = _num(r.get(col), where, col)
        for col in ("autonomous_count", "escalated_count", "overridden_count"):
            row[col] = int(_num(r.get(col), where, col, integer=True))
        row["february_final"] = parse_final(r.get("february_final"), where)
        handled = row["autonomous_count"] + row["escalated_count"]
        if row["overridden_count"] > handled:
            raise InputError(f"{where}: overridden_count exceeds autonomous + escalated")
        out.append(row)
    return out


def parse_final(raw: Any, where: str) -> bool:
    if raw is None:
        return False
    if isinstance(raw, bool):
        return raw
    text = str(raw).strip().lower()
    if text in ("", "no", "false", "0"):
        return False
    if text in ("yes", "true", "1"):
        return True
    raise InputError(f"{where}, column 'february_final': expected yes or no, got {raw!r}")


def load_week_csv(path: Path | str) -> list[dict[str, Any]]:
    with Path(path).open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise InputError(f"{path}: missing columns {missing}")
        return normalise_rows(list(reader), Path(path).name)


def rows_from_profile(profile: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for r in profile["week_log"]:
        r = dict(r)
        r.setdefault("workflow_id", profile["profile_id"])
        r.setdefault("industry", profile["industry"])
        r.setdefault("data_label", profile["data_label"])
        r.setdefault("february_final", profile.get("february_final", False))
        rows.append(r)
    return normalise_rows(rows, f"profile {profile['profile_id']}")


def _phase_totals(rows: list[dict[str, Any]]) -> dict[str, float]:
    t: dict[str, float] = {
        "days": len(rows),
        "active_minutes": sum(r["active_minutes"] for r in rows),
        "rework_minutes": sum(r["rework_minutes"] for r in rows),
        "autonomous_count": sum(r["autonomous_count"] for r in rows),
        "escalated_count": sum(r["escalated_count"] for r in rows),
        "overridden_count": sum(r["overridden_count"] for r in rows),
    }
    t["total_minutes"] = t["active_minutes"] + t["rework_minutes"]
    for col in MONEY_COLUMNS:
        t[col] = sum(r[col] for r in rows)
    return t


def analyse(rows: list[dict[str, Any]], cfg: dict[str, Any] | None = None, final: bool = False) -> dict[str, Any]:
    cfg = cfg or DEFAULTS
    ids = sorted({r["workflow_id"] for r in rows})
    if len(ids) != 1:
        raise InputError(f"expected one workflow_id per log, got {ids}")
    rates = sorted({r["loaded_hourly_rate"] for r in rows})
    if len(rates) != 1:
        raise InputError(f"loaded_hourly_rate must be the same on every row, got {rates}")
    by_phase = {}
    for phase in PHASES:
        pr = [r for r in rows if r["phase"] == phase]
        days = sorted(r["day"] for r in pr)
        if len(pr) != DAYS_PER_PHASE or len(set(days)) != DAYS_PER_PHASE:
            raise InputError(
                f"{ids[0]}: phase '{phase}' needs exactly {DAYS_PER_PHASE} distinct days, got {days}"
            )
        by_phase[phase] = _phase_totals(pr)
    base, ai = by_phase["baseline"], by_phase["ai_assisted"]
    rate = rates[0]

    minutes_saved = base["total_minutes"] - ai["total_minutes"]
    hours_saved_week = minutes_saved / 60.0
    hours_saved_30d = hours_saved_week * SCALE
    labour_value_30d = hours_saved_30d * rate

    handled = ai["autonomous_count"] + ai["escalated_count"]
    override_rate = ai["overridden_count"] / handled if handled else None
    escalation_rate = ai["escalated_count"] / handled if handled else None

    nc_week = (
        ai["gross_incremental_revenue"]
        - ai["variable_cost"]
        - ai["channel_royalty_fee"]
        - ai["tool_spend"]
    )
    nc_30d = nc_week * SCALE
    labour_value_week = hours_saved_week * rate
    net_value = nc_week + labour_value_week
    february_final = bool(final or any(r.get("february_final", False) for r in rows))

    reasons: list[str] = []
    rework_up = ai["rework_minutes"] > base["rework_minutes"]
    tune: list[str] = []
    if net_value < 0:
        tune.append(f"net_value={net_value:.2f} < 0 over the measured window")
    # Only workflows with no incremental revenue must save hours to get Keep.
    if hours_saved_week <= 0 and ai["gross_incremental_revenue"] <= 0:
        tune.append("hours saved <= 0 and no incremental revenue recorded")
    if nc_week < 0 and ai["gross_incremental_revenue"] > 0:
        tune.append(f"net_contribution={nc_week:.2f} < 0 on incremental revenue")
    if override_rate is None:
        tune.append("no AI-assisted items counted, override rate unknown")
    elif override_rate > cfg["keep_max_override_rate"]:
        tune.append(f"override_rate={override_rate:.2f} > {cfg['keep_max_override_rate']}")
    if rework_up:
        tune.append(
            f"rework minutes rose from {base['rework_minutes']:.0f} to {ai['rework_minutes']:.0f}"
        )

    if override_rate is not None and override_rate >= cfg["stop_min_override_rate"]:
        verdict = "Stop"
        reasons.append(f"override_rate={override_rate:.2f} >= {cfg['stop_min_override_rate']}")
    elif net_value < 0 and february_final:
        verdict = "Stop"
        reasons.append("final February check")
        reasons.extend(tune)
    elif tune:
        verdict = "Tune"
        reasons.extend(tune)
    else:
        verdict = "Keep"
        hours_reason = "hours saved > 0"
        if hours_saved_week <= 0:
            hours_reason = "incremental revenue with net_contribution >= 0, so hours saved > 0 is not required"
        elif ai["gross_incremental_revenue"] > 0:
            hours_reason = "incremental revenue with net_contribution >= 0"
        reasons.append(
            f"net_value={net_value:.2f} >= 0, {hours_reason}, override_rate={override_rate:.2f} "
            f"<= {cfg['keep_max_override_rate']}, rework did not rise"
        )

    suggestions: list[str] = []
    if net_value < 0 and verdict == "Tune":
        suggestions.append("Cut the tool fee or raise workflow volume, then log another week.")

    return {
        "workflow_id": ids[0],
        "industry": rows[0]["industry"],
        "data_label": ", ".join(sorted({r["data_label"] for r in rows})),
        "loaded_hourly_rate": rate,
        "baseline": base,
        "ai_assisted": ai,
        "minutes_saved_week": minutes_saved,
        "hours_saved_week": hours_saved_week,
        "hours_saved_30d_projected": hours_saved_30d,
        "labour_value_of_hours_saved_30d": labour_value_30d,
        "override_rate": override_rate,
        "escalation_rate": escalation_rate,
        "net_contribution_components_week": {c: ai[c] for c in MONEY_COLUMNS},
        "net_contribution_week": nc_week,
        "net_contribution_30d_projected": nc_30d,
        "labour_value_of_hours_saved_week": labour_value_week,
        "net_value": net_value,
        "net_value_note": "Hours are valued at the loaded rate for comparison; they are not cash saved.",
        "february_final": february_final,
        "verdict": verdict,
        "reasons": reasons,
        "suggestions": suggestions,
    }


def analyse_all(rows: list[dict[str, Any]], final: bool = False) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        groups.setdefault(r["workflow_id"], []).append(r)
    return [analyse(groups[k], final=final) for k in sorted(groups)]


def _money(v: float) -> str:
    return f"-{chr(36)}{abs(v):,.2f}" if v < 0 else f"{chr(36)}{v:,.2f}"


def _pct(v: float | None) -> str:
    return "n/a" if v is None else f"{v * 100:.1f}%"


def format_report(results: list[dict[str, Any]], title: str = "") -> str:
    lines = []
    if title:
        lines.append(title)
    for r in results:
        b, a = r["baseline"], r["ai_assisted"]
        c = r["net_contribution_components_week"]
        lines.append("")
        lines.append(f"== {r['workflow_id']} ({r['industry']}) [{r['data_label']}] ==")
        lines.append("Time log, 5-day baseline vs 5-day AI-assisted run")
        lines.append(f"  {'':<22}{'baseline':>12}{'AI-assisted':>14}")
        lines.append(f"  {'active minutes':<22}{b['active_minutes']:>12.0f}{a['active_minutes']:>14.0f}")
        lines.append(f"  {'rework minutes':<22}{b['rework_minutes']:>12.0f}{a['rework_minutes']:>14.0f}")
        lines.append(f"  {'total minutes':<22}{b['total_minutes']:>12.0f}{a['total_minutes']:>14.0f}")
        lines.append(
            f"  AI-assisted items: autonomous {a['autonomous_count']}, escalated {a['escalated_count']}, "
            f"overridden {a['overridden_count']}"
        )
        lines.append(f"  override rate {_pct(r['override_rate'])}, escalation rate {_pct(r['escalation_rate'])}")
        lines.append("")
        lines.append("Hours saved (reported on its own)")
        lines.append(
            f"  week: {r['minutes_saved_week']:.0f} min = {r['hours_saved_week']:.2f} h; "
            f"30-day projection (x{SCALE:g}): {r['hours_saved_30d_projected']:.2f} h"
        )
        lines.append(
            f"  labour value of 30-day hours saved at {_money(r['loaded_hourly_rate'])}/h: "
            f"{_money(r['labour_value_of_hours_saved_30d'])}"
        )
        lines.append("")
        lines.append("net_contribution (cash only, reported on its own)")
        lines.append(
            f"  gross incremental revenue {_money(c['gross_incremental_revenue'])}"
            f" - variable cost {_money(c['variable_cost'])}"
            f" - channel/royalty fee {_money(c['channel_royalty_fee'])}"
            f" - tool spend {_money(c['tool_spend'])}"
        )
        lines.append(
            f"  week: {_money(r['net_contribution_week'])}; "
            f"30-day projection (x{SCALE:g}): {_money(r['net_contribution_30d_projected'])}"
        )
        lines.append("")
        lines.append(
            f"net_value (measured window; hours valued at loaded rate, not cash saved): {_money(r['net_value'])} = net_contribution "
            f"{_money(r['net_contribution_week'])} + {r['hours_saved_week']:.2f} h x "
            f"{_money(r['loaded_hourly_rate'])}/h ({_money(r['labour_value_of_hours_saved_week'])})"
        )
        if r.get("hours_valuation_note"):
            lines.append(f"  {r['hours_valuation_note']}")
        lines.append("")
        stage = "Final February verdict" if r["february_final"] else "Verdict (interim check)"
        lines.append(f"{stage}: {r['verdict']}  ({'; '.join(r['reasons'])})")
        for suggestion in r["suggestions"]:
            lines.append(f"  Suggestion: {suggestion}")
    lines.append("")
    lines.append("Example data is illustrative, not a measured result. Projections scale a 5-day log by 6.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Compare a 5-day baseline with a 5-day AI-assisted run.")
    p.add_argument("week_log", nargs="?", default=None, help="week log CSV (default: sample_week.csv)")
    p.add_argument("--profile", help="starter profile JSON; uses the profile's week_log")
    p.add_argument("--final", action="store_true",
                   help="mark this run as the end of the February check (negative net_value then gives Stop)")
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.add_argument("--out", help="write output to this file instead of stdout")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.profile:
            from picker import InputError as ProfileError
            from picker import load_profile

            try:
                profile = load_profile(args.profile)
            except ProfileError as exc:
                raise InputError(str(exc)) from exc
            rows = rows_from_profile(profile)
            title = f"Profile {profile['profile_id']}: {profile['workflow']} [{profile['data_label']}]"
        else:
            path = Path(args.week_log) if args.week_log else KIT_DIR / "sample_week.csv"
            rows = load_week_csv(path)
            title = f"Week log: {path.name}"
        results = analyse_all(rows, final=args.final)
        if args.profile and profile.get("hours_valuation_note"):
            for result in results:
                result["hours_valuation_note"] = str(profile["hours_valuation_note"])
    except (InputError, OSError, json.JSONDecodeError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(results, indent=2) if args.format == "json" else format_report(results, title)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
