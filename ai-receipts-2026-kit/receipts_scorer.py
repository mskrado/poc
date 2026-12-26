#!/usr/bin/env python3
"""AI Receipts 2026-to-2027 Readiness & Budget-Reset Scorer.

Standard library only (Python 3.11+). Deterministic: same input gives same output.
Validates receipts.csv (and optional budget_reset_worksheet.csv) against
receipts_schema.json, assigns Now / Next / Not yet tiers with exact reasons,
and computes 2026 net value, modelled 2027 payback, and budget flags.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from typing import Any


class SchemaError(ValueError):
    """Raised when an input CSV violates receipts_schema.json."""


DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parent / "receipts_schema.json"


def load_schema(schema_path: Path | str | None = None) -> dict[str, Any]:
    path = Path(schema_path) if schema_path is not None else DEFAULT_SCHEMA_PATH
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _parse_int(raw: str, row_num: int, col: str, min_val: int | None = None) -> int:
    text = raw.strip()
    if text == "":
        raise SchemaError(f"Row {row_num}, column '{col}': required integer is blank")
    try:
        val = int(text)
    except ValueError as exc:
        raise SchemaError(f"Row {row_num}, column '{col}': expected integer, got {raw!r}") from exc
    if min_val is not None and val < min_val:
        raise SchemaError(
            f"Row {row_num}, column '{col}': value {val} is below minimum {min_val}"
        )
    return val


def _parse_float(
    raw: str, row_num: int, col: str, required: bool = False, min_val: float | None = None
) -> float | None:
    text = raw.strip()
    if text == "":
        if required:
            raise SchemaError(f"Row {row_num}, column '{col}': required number is blank")
        return None
    try:
        val = float(text)
    except ValueError as exc:
        raise SchemaError(f"Row {row_num}, column '{col}': expected number, got {raw!r}") from exc
    if min_val is not None and val < min_val:
        raise SchemaError(
            f"Row {row_num}, column '{col}': value {val} is below minimum {min_val}"
        )
    return val


def _parse_enum(raw: str, row_num: int, col: str, allowed: list[str]) -> str:
    text = raw.strip()
    if text not in allowed:
        raise SchemaError(
            f"Row {row_num}, column '{col}': invalid value {raw!r}; allowed: {allowed}"
        )
    return text


def _parse_string(raw: str, row_num: int, col: str, required: bool = False) -> str:
    text = raw.strip()
    if required and text == "":
        raise SchemaError(f"Row {row_num}, column '{col}': required text is blank")
    return text


def load_and_validate_receipts(csv_path: Path | str, schema: dict[str, Any]) -> list[dict[str, Any]]:
    path = Path(csv_path)
    col_defs = schema["receipts_columns"]
    industries = schema["industries"]
    rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise SchemaError(f"{path}: CSV file is empty or missing a header row")
        required_cols = [name for name, spec in col_defs.items() if spec.get("required")]
        missing_cols = [c for c in required_cols if c not in reader.fieldnames]
        if missing_cols:
            raise SchemaError(f"{path}: missing required column(s): {', '.join(missing_cols)}")

        for row_num, raw_row in enumerate(reader, start=2):
            parsed: dict[str, Any] = {}
            for col, spec in col_defs.items():
                raw_val = raw_row.get(col, "")
                if raw_val is None:
                    raw_val = ""
                ctype = spec["type"]
                if ctype == "string":
                    parsed[col] = _parse_string(raw_val, row_num, col, spec.get("required", False))
                elif ctype == "industry_enum":
                    parsed[col] = _parse_enum(raw_val, row_num, col, industries)
                elif ctype == "enum":
                    parsed[col] = _parse_enum(raw_val, row_num, col, spec["values"])
                elif ctype == "int":
                    parsed[col] = _parse_int(raw_val, row_num, col, spec.get("min"))
                elif ctype == "float":
                    parsed[col] = _parse_float(
                        raw_val, row_num, col, spec.get("required", False), spec.get("min")
                    )
                else:
                    raise SchemaError(f"Unknown schema type {ctype!r} for column '{col}'")

            wf_id = parsed["workflow_id"]
            if wf_id in seen_ids:
                raise SchemaError(
                    f"Row {row_num}, column 'workflow_id': duplicate workflow_id {wf_id!r}"
                )
            seen_ids.add(wf_id)

            if parsed["outputs_checked"] > parsed["outputs_total"]:
                raise SchemaError(
                    f"Row {row_num}, column 'outputs_checked': "
                    f"{parsed['outputs_checked']} exceeds outputs_total ({parsed['outputs_total']})"
                )
            if parsed["outputs_wrong_or_reworked"] > parsed["outputs_checked"]:
                raise SchemaError(
                    f"Row {row_num}, column 'outputs_wrong_or_reworked': "
                    f"{parsed['outputs_wrong_or_reworked']} exceeds outputs_checked "
                    f"({parsed['outputs_checked']})"
                )
            rows.append(parsed)

    return rows


def load_and_validate_budget(
    csv_path: Path | str, schema: dict[str, Any]
) -> dict[str, dict[str, Any]]:
    path = Path(csv_path)
    col_defs = schema["budget_columns"]
    industries = schema["industries"]
    budget_map: dict[str, dict[str, Any]] = {}

    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise SchemaError(f"{path}: budget CSV is empty or missing a header row")
        required_cols = [name for name, spec in col_defs.items() if spec.get("required")]
        missing_cols = [c for c in required_cols if c not in reader.fieldnames]
        if missing_cols:
            raise SchemaError(
                f"{path}: budget CSV missing required column(s): {', '.join(missing_cols)}"
            )

        for row_num, raw_row in enumerate(reader, start=2):
            parsed: dict[str, Any] = {}
            for col, spec in col_defs.items():
                raw_val = raw_row.get(col, "")
                if raw_val is None:
                    raw_val = ""
                ctype = spec["type"]
                if ctype == "string":
                    parsed[col] = _parse_string(raw_val, row_num, col, spec.get("required", False))
                elif ctype == "industry_enum":
                    parsed[col] = _parse_enum(raw_val, row_num, col, industries)
                elif ctype == "int":
                    parsed[col] = _parse_int(raw_val, row_num, col, spec.get("min"))
                elif ctype == "float":
                    parsed[col] = _parse_float(
                        raw_val, row_num, col, spec.get("required", False), spec.get("min")
                    )
                else:
                    raise SchemaError(f"Unknown budget schema type {ctype!r} for column '{col}'")

            wf_id = parsed["workflow_id"]
            if wf_id in budget_map:
                raise SchemaError(
                    f"Row {row_num}, column 'workflow_id': duplicate budget workflow_id {wf_id!r}"
                )
            budget_map[wf_id] = parsed

    return budget_map


def score_row(row: dict[str, Any], thresholds: dict[str, float]) -> dict[str, Any]:
    cov_now = float(thresholds["coverage_now"])
    cov_min = float(thresholds["coverage_min"])
    err_now = float(thresholds["error_rate_now"])
    err_max = float(thresholds["error_rate_max"])

    total = row["outputs_total"]
    checked = row["outputs_checked"]
    wrong = row["outputs_wrong_or_reworked"]

    check_coverage: float | None = round(checked / total, 6) if total > 0 else None
    error_rate: float | None = round(wrong / checked, 6) if checked > 0 else None

    hrs_v = row["hours_saved_verified"]
    cost_v = row["cost_delta_verified"]
    verified_saving = (
        "yes"
        if (hrs_v is not None and hrs_v > 0) or (cost_v is not None and cost_v < 0)
        else "no"
    )

    missing_fields: list[str] = []
    if row["verification_confirmed"] == "unknown":
        missing_fields.append("verification_confirmed=unknown")
    if row["hours_saved_verified"] is None:
        missing_fields.append("hours_saved_verified")
    if row["cost_delta_verified"] is None:
        missing_fields.append("cost_delta_verified")
    if row["roi_tracked"] == "unknown":
        missing_fields.append("roi_tracked=unknown")

    not_yet_reasons: list[str] = []
    if checked == 0:
        not_yet_reasons.append("outputs_checked=0")
    elif check_coverage is not None and check_coverage < cov_min:
        not_yet_reasons.append(f"check_coverage={check_coverage:.4f} < {cov_min:.2f}")

    if error_rate is not None and error_rate > err_max:
        not_yet_reasons.append(f"error_rate={error_rate:.4f} > {err_max:.2f}")

    if row["verification_required"] == "yes" and row["verification_confirmed"] != "yes":
        not_yet_reasons.append(
            f"verification_required=yes and verification_confirmed={row['verification_confirmed']}"
        )

    if row["audit_trail"] == "no":
        not_yet_reasons.append("audit_trail=no")

    if not_yet_reasons:
        tier = "Not yet"
        reasons = not_yet_reasons
    else:
        next_reasons: list[str] = []
        if check_coverage is None or check_coverage < cov_now:
            cov_str = "undefined" if check_coverage is None else f"{check_coverage:.4f}"
            next_reasons.append(f"check_coverage={cov_str} < {cov_now:.2f}")
        if error_rate is None or error_rate > err_now:
            err_str = "undefined" if error_rate is None else f"{error_rate:.4f}"
            next_reasons.append(f"error_rate={err_str} > {err_now:.2f}")
        if row["rollback_or_stop"] != "tested":
            next_reasons.append(f"rollback_or_stop={row['rollback_or_stop']} (need tested)")
        if row["audit_trail"] != "yes":
            next_reasons.append(f"audit_trail={row['audit_trail']} (need yes)")
        if verified_saving != "yes":
            next_reasons.append("verified_saving=no (claimed savings alone do not qualify)")

        if not next_reasons:
            tier = "Now"
            reasons = ["all_now_gates_passed"]
        else:
            tier = "Next"
            reasons = next_reasons

    return {
        "workflow_id": row["workflow_id"],
        "industry": row["industry"],
        "workflow_name": row["workflow_name"],
        "period": row["period"],
        "outputs_total": total,
        "outputs_checked": checked,
        "outputs_wrong_or_reworked": wrong,
        "check_coverage": check_coverage,
        "error_rate": error_rate,
        "verified_saving": verified_saving,
        "tier": tier,
        "reasons": reasons,
        "missing_fields": missing_fields,
        "data_label": row["data_label"],
    }


def attach_budget(scored: dict[str, Any], budget_row: dict[str, Any] | None) -> dict[str, Any]:
    out = dict(scored)
    if budget_row is None:
        out["baseline_ai_spend_2026"] = None
        out["baseline_months"] = None
        out["rework_cost_2026"] = None
        out["verified_savings_2026"] = None
        out["proposed_2027_ai_spend"] = None
        out["net_2026_value"] = None
        out["spend_change_2027_pct"] = None
        out["payback_months_modelled"] = None
        out["budget_flag"] = "no_budget_data"
        return out

    s26 = budget_row["baseline_ai_spend_2026"]
    months = budget_row["baseline_months"]
    r26 = budget_row["rework_cost_2026"]
    v26 = budget_row["verified_savings_2026"]
    p27 = budget_row["proposed_2027_ai_spend"]

    net_2026: float | None = (
        round(v26 - s26 - r26, 2)
        if (v26 is not None and s26 is not None and r26 is not None)
        else None
    )

    spend_change_pct: float | None = (
        round((p27 - s26) / s26, 4)
        if (p27 is not None and s26 is not None and s26 > 0)
        else None
    )

    payback_modelled: float | str | None
    if p27 is not None and v26 is not None and r26 is not None:
        monthly_net_run_rate = (v26 - r26) / months
        if monthly_net_run_rate > 0:
            payback_modelled = round(p27 / monthly_net_run_rate, 2)
        else:
            payback_modelled = "no_payback"
    else:
        payback_modelled = None

    tier = out["tier"]
    if tier == "Not yet":
        budget_flag = "hold_or_cut"
    elif tier == "Now":
        if net_2026 is None:
            budget_flag = "review_economics"
            out["reasons"] = list(out["reasons"]) + ["budget:net_2026_value_missing"]
        elif net_2026 <= 0:
            budget_flag = "review_economics"
        else:
            budget_flag = "fund_with_receipt"
    else:
        budget_flag = "pilot_budget_only"

    out["baseline_ai_spend_2026"] = s26
    out["baseline_months"] = months
    out["rework_cost_2026"] = r26
    out["verified_savings_2026"] = v26
    out["proposed_2027_ai_spend"] = p27
    out["net_2026_value"] = net_2026
    out["spend_change_2027_pct"] = spend_change_pct
    out["payback_months_modelled"] = payback_modelled
    out["budget_flag"] = budget_flag
    return out


def score_receipts(
    receipts_path: Path | str,
    schema_path: Path | str | None = None,
    budget_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    schema = load_schema(schema_path)
    receipt_rows = load_and_validate_receipts(receipts_path, schema)
    budget_map = (
        load_and_validate_budget(budget_path, schema) if budget_path is not None else None
    )

    results: list[dict[str, Any]] = []
    for row in receipt_rows:
        scored = score_row(row, schema["thresholds"])
        if budget_map is not None:
            scored = attach_budget(scored, budget_map.get(row["workflow_id"]))
        results.append(scored)
    return results


def _fmt_pct(val: float | None) -> str:
    return "n/a" if val is None else f"{val * 100:.1f}%"


def _fmt_usd(val: float | None) -> str:
    if val is None:
        return "n/a"
    sign = "-" if val < 0 else ""
    return f"{sign}${abs(val):,.0f}"


def _fmt_payback(val: float | str | None) -> str:
    if val is None:
        return "n/a"
    if isinstance(val, str):
        return f"{val} (modelled)"
    return f"{val:.2f} mo (modelled)"


def _table_rows(rows: list[dict[str, Any]], has_budget: bool) -> tuple[list[str], list[list[str]]]:
    headers = ["workflow_id", "industry", "coverage", "error_rate", "tier"]
    if has_budget:
        headers += ["net_2026_usd", "payback_modelled", "budget_flag"]
    headers += ["reasons"]

    data: list[list[str]] = []
    for r in rows:
        line = [
            r["workflow_id"],
            r["industry"],
            _fmt_pct(r["check_coverage"]),
            _fmt_pct(r["error_rate"]),
            r["tier"],
        ]
        if has_budget:
            line += [
                _fmt_usd(r.get("net_2026_value")),
                _fmt_payback(r.get("payback_months_modelled")),
                str(r.get("budget_flag", "")),
            ]
        line.append("; ".join(r["reasons"]))
        data.append(line)
    return headers, data


def format_table(rows: list[dict[str, Any]], has_budget: bool) -> str:
    headers, data = _table_rows(rows, has_budget)
    widths = [len(h) for h in headers]
    for row in data:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(cell))
    sep = "  "
    lines = [
        sep.join(h.ljust(widths[i]) for i, h in enumerate(headers)),
        sep.join("-" * widths[i] for i in range(len(headers))),
    ]
    for row in data:
        lines.append(sep.join(row[i].ljust(widths[i]) for i in range(len(headers))))
    return "\n".join(lines) + "\n"


def format_markdown(rows: list[dict[str, Any]], has_budget: bool) -> str:
    headers, data = _table_rows(rows, has_budget)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in data:
        escaped = [cell.replace("|", "\\|") for cell in row]
        lines.append("| " + " | ".join(escaped) + " |")
    return "\n".join(lines) + "\n"


def format_json(rows: list[dict[str, Any]], schema: dict[str, Any], has_budget: bool) -> str:
    payload = {
        "schema_version": schema.get("schema_version", "1.0"),
        "threshold_disclaimer": schema.get("threshold_disclaimer", ""),
        "thresholds": schema["thresholds"],
        "budget_joined": has_budget,
        "currency": "USD" if has_budget else None,
        "results": rows,
    }
    return json.dumps(payload, indent=2) + "\n"


def format_csv(rows: list[dict[str, Any]], has_budget: bool) -> str:
    fieldnames = [
        "workflow_id",
        "industry",
        "workflow_name",
        "period",
        "outputs_total",
        "outputs_checked",
        "outputs_wrong_or_reworked",
        "check_coverage",
        "error_rate",
        "verified_saving",
        "tier",
        "reasons",
        "missing_fields",
        "data_label",
    ]
    if has_budget:
        fieldnames += [
            "baseline_ai_spend_2026",
            "baseline_months",
            "rework_cost_2026",
            "verified_savings_2026",
            "proposed_2027_ai_spend",
            "net_2026_value",
            "spend_change_2027_pct",
            "payback_months_modelled",
            "budget_flag",
        ]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for r in rows:
        flat = dict(r)
        flat["reasons"] = "; ".join(r["reasons"])
        flat["missing_fields"] = "; ".join(r["missing_fields"])
        writer.writerow({k: ("" if flat.get(k) is None else flat.get(k)) for k in fieldnames})
    return buf.getvalue()


def _infer_format(explicit_fmt: str | None, out_path: str | None) -> str:
    if explicit_fmt is not None:
        return explicit_fmt
    if out_path is not None:
        suffix = Path(out_path).suffix.lower()
        if suffix == ".json":
            return "json"
        if suffix == ".md":
            return "markdown"
        if suffix == ".csv":
            return "csv"
    return "table"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Score 2026 AI workflow receipts into Now / Next / Not yet tiers and 2027 budget flags."
    )
    parser.add_argument("receipts_csv", help="Path to receipts.csv")
    parser.add_argument(
        "--schema",
        default=str(DEFAULT_SCHEMA_PATH),
        help="Path to receipts_schema.json (default: bundled schema)",
    )
    parser.add_argument(
        "--budget",
        default=None,
        help="Optional path to budget_reset_worksheet.csv (USD)",
    )
    parser.add_argument(
        "--format",
        choices=["table", "markdown", "json", "csv"],
        default=None,
        help="Output format (default: inferred from --out extension, or 'table')",
    )
    parser.add_argument("--out", default=None, help="Optional output file path")
    args = parser.parse_args(argv)

    try:
        schema = load_schema(args.schema)
        rows = score_receipts(args.receipts_csv, args.schema, args.budget)
    except SchemaError as exc:
        print(f"Schema error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"File error: {exc}", file=sys.stderr)
        return 2

    has_budget = args.budget is not None
    fmt = _infer_format(args.format, args.out)
    if fmt == "table":
        rendered = format_table(rows, has_budget)
    elif fmt == "markdown":
        rendered = format_markdown(rows, has_budget)
    elif fmt == "json":
        rendered = format_json(rows, schema, has_budget)
    else:
        rendered = format_csv(rows, has_budget)

    if args.out:
        Path(args.out).write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
