#!/usr/bin/env python3
"""First-Win Picker.

Standard library only (Python 3.11+). Deterministic and offline.

Scores candidate January tasks on five 1-5 dimensions:
weekly volume, reversibility, live-data readiness, handoff clarity and check cost.
Verdicts: Ship in Jan / Pilot next / Skip for now. Every verdict lists its reasons.

Input is either a candidates CSV or a starter profile JSON (--profile), which
carries its own candidate rows.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

KIT_DIR = Path(__file__).resolve().parent

DIMENSIONS = [
    "weekly_volume",
    "reversibility",
    "live_data_readiness",
    "handoff_clarity",
    "check_cost",
]

# Configurable starting defaults, not a published benchmark.
DEFAULTS: dict[str, Any] = {
    "ship_min_total": 20,
    "ship_min_reversibility": 4,
    "ship_min_handoff_clarity": 4,
    "skip_max_total": 12,
    "skip_max_reversibility": 2,
    "note": "Configurable starting defaults, not a published benchmark.",
}

SHIP = "Ship in Jan"
PILOT = "Pilot next"
SKIP = "Skip for now"

REQUIRED_COLUMNS = ["candidate_id", "industry", "task", *DIMENSIONS, "data_label"]


class InputError(ValueError):
    """Raised when an input row is missing or out of range."""


def _score(raw: Any, where: str, col: str) -> int:
    text = "" if raw is None else str(raw).strip()
    if text == "":
        raise InputError(f"{where}, column '{col}': required score is blank")
    try:
        val = int(text)
    except ValueError as exc:
        raise InputError(f"{where}, column '{col}': expected integer 1-5, got {raw!r}") from exc
    if not 1 <= val <= 5:
        raise InputError(f"{where}, column '{col}': score {val} is outside 1-5")
    return val


def normalise_row(row: dict[str, Any], where: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for col in ("candidate_id", "industry", "task"):
        text = str(row.get(col) or "").strip()
        if not text:
            raise InputError(f"{where}, column '{col}': required text is blank")
        out[col] = text
    for col in DIMENSIONS:
        if col not in row:
            raise InputError(f"{where}, column '{col}': missing")
        out[col] = _score(row[col], where, col)
    out["data_label"] = str(row.get("data_label") or "").strip() or "unlabelled"
    out["notes"] = str(row.get("notes") or "").strip()
    return out


def load_candidates_csv(path: Path | str) -> list[dict[str, Any]]:
    with Path(path).open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise InputError(f"{path}: missing columns {missing}")
        return [normalise_row(r, f"Row {i}") for i, r in enumerate(reader, start=2)]


def load_profile(path: Path | str) -> dict[str, Any]:
    with Path(path).open(encoding="utf-8") as fh:
        profile = json.load(fh)
    for key in ("profile_id", "industry", "workflow", "data_label", "candidates", "week_log"):
        if key not in profile:
            raise InputError(f"{path}: profile is missing '{key}'")
    return profile


def candidates_from_profile(profile: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for i, c in enumerate(profile["candidates"], start=1):
        c = dict(c)
        c.setdefault("industry", profile["industry"])
        c.setdefault("data_label", profile["data_label"])
        rows.append(normalise_row(c, f"Profile {profile['profile_id']} candidate {i}"))
    if not rows:
        raise InputError(f"Profile {profile['profile_id']}: no candidates")
    return rows


def score_candidate(row: dict[str, Any], cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = cfg or DEFAULTS
    total = sum(row[d] for d in DIMENSIONS)
    reasons: list[str] = []
    if row["reversibility"] <= cfg["skip_max_reversibility"]:
        verdict = SKIP
        reasons.append(
            f"reversibility={row['reversibility']} <= {cfg['skip_max_reversibility']}: a wrong output is hard to undo"
        )
    elif total <= cfg["skip_max_total"]:
        verdict = SKIP
        reasons.append(f"total={total} <= {cfg['skip_max_total']}")
    else:
        blockers = []
        if total < cfg["ship_min_total"]:
            blockers.append(f"total={total} < {cfg['ship_min_total']}")
        if row["reversibility"] < cfg["ship_min_reversibility"]:
            blockers.append(f"reversibility={row['reversibility']} < {cfg['ship_min_reversibility']}")
        if row["handoff_clarity"] < cfg["ship_min_handoff_clarity"]:
            blockers.append(f"handoff_clarity={row['handoff_clarity']} < {cfg['ship_min_handoff_clarity']}")
        if blockers:
            verdict = PILOT
            reasons.extend(blockers)
        else:
            verdict = SHIP
            reasons.append(
                f"total={total} >= {cfg['ship_min_total']}, reversibility={row['reversibility']}, "
                f"handoff_clarity={row['handoff_clarity']}"
            )
    return {**row, "total": total, "verdict": verdict, "reasons": reasons}


def rank(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    order = {SHIP: 0, PILOT: 1, SKIP: 2}
    return sorted(results, key=lambda r: (order[r["verdict"]], -r["total"], r["candidate_id"]))


def pick(results: list[dict[str, Any]]) -> dict[str, Any] | None:
    ships = [r for r in rank(results) if r["verdict"] == SHIP]
    return ships[0] if ships else None


def format_table(results: list[dict[str, Any]], title: str = "") -> str:
    lines = []
    if title:
        lines.append(title)
    header = f"{'candidate_id':<27} {'industry':<26} {'vol':>3} {'rev':>3} {'data':>4} {'hand':>4} {'chk':>3} {'total':>5}  verdict"
    lines.append(header)
    lines.append("-" * len(header))
    for r in rank(results):
        lines.append(
            f"{r['candidate_id']:<27} {r['industry']:<26} {r['weekly_volume']:>3} {r['reversibility']:>3} "
            f"{r['live_data_readiness']:>4} {r['handoff_clarity']:>4} {r['check_cost']:>3} {r['total']:>5}  {r['verdict']}"
        )
        lines.append(f"{'':<27} reasons: {'; '.join(r['reasons'])}")
    lines.append("")
    lines.append("Scores are 1-5, higher is better for a January start (check_cost 5 = cheap to check).")
    best = pick(results)
    if best:
        lines.append(f"Recommended January starter: {best['candidate_id']} ({best['task']}) - {best['verdict']}")
    else:
        lines.append("Recommended January starter: none. No candidate reached Ship in Jan.")
    labels = sorted({r["data_label"] for r in results})
    lines.append(f"Data label: {', '.join(labels)}. Example rows are illustrative, not measured results.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Score candidate January AI tasks.")
    p.add_argument("candidates", nargs="?", default=None, help="candidates CSV (default: candidates.csv)")
    p.add_argument("--profile", help="starter profile JSON; scores the profile's candidate rows")
    p.add_argument("--format", choices=["table", "json"], default="table")
    p.add_argument("--out", help="write output to this file instead of stdout")
    return p


def run(args: argparse.Namespace) -> tuple[list[dict[str, Any]], str]:
    if args.profile:
        profile = load_profile(args.profile)
        rows = candidates_from_profile(profile)
        title = f"Profile {profile['profile_id']}: {profile['industry']} - {profile['workflow']} [{profile['data_label']}]"
    else:
        path = args.candidates or (KIT_DIR / "candidates.csv")
        rows = load_candidates_csv(path)
        title = f"Candidates: {Path(path).name}"
    results = [score_candidate(r) for r in rows]
    return results, title


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        results, title = run(args)
    except (InputError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        best = pick(results)
        text = json.dumps(
            {"results": rank(results), "recommended": best["candidate_id"] if best else None},
            indent=2,
        )
    else:
        text = format_table(results, title)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
