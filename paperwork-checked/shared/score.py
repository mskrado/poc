#!/usr/bin/env python3
"""Shared scorer for PF-20261130 answer-key / run records, schema v0.8.

usage: python3 score.py --key KEY.json --run RUN.json --pdf-dir DIR [--out results.json]

Implements shared/answer-key.schema.json v0.8. Compatible with the field
outcomes and recon_group reporting used in orion/score.py, but does not
invent desk-specific reconciliation rules the schema cannot declare.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from datetime import date, datetime
from pathlib import Path

SCHEMA_VERSION = "v0.8"
SCORER_ID = "shared/score.py v0.8"
PAD_PT = 2.0
SCAN_FRACTION = 0.5

QUOTE_MAP = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201A": "'",
    "\u201B": "'",
    "\u201C": '"',
    "\u201D": '"',
    "\u201E": '"',
    "\u201F": '"',
}
DASH_MAP = {
    "\u2010": "-",  # hyphen
    "\u2011": "-",  # non-breaking hyphen
    "\u2012": "-",  # figure dash
    "\u2013": "-",  # en dash
    "\u2014": "-",  # em dash
    "\u2015": "-",  # horizontal bar
    "\u2212": "-",  # minus
}
NBSP_CHARS = {
    "\u00A0",  # no-break space
    "\u202F",  # narrow no-break space
    "\u2007",  # figure space
}
SOFT_HYPHEN = "\u00AD"

TOTAL_NAME_RE = re.compile(
    r"(^|[._])((grand_)?totals?|amount_due|invoice_total|net_total|gross_total)($|[._])",
    re.I,
)
ISO_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:[Tt ].*)?$")
START_NAME_RE = re.compile(r"(issue|issued|start|from|commenc)", re.I)
END_NAME_RE = re.compile(r"(due|end|expir|until|to$|deadline)", re.I)

# ---------------------------------------------------------------------------
# Folding (schema x-place-match)
# ---------------------------------------------------------------------------

def fold_with_map(text: str):
    """Fold text per v0.6 and map each folded index back to original offsets.

    Returns (folded, orig_start, orig_end) where orig_start[i] / orig_end[i]
    are the [start, end) original offsets that produced folded[i].
    """
    if text is None:
        return "", [], []
    folded_chars: list[str] = []
    orig_start: list[int] = []
    orig_end: list[int] = []

    i = 0
    n = len(text)
    while i < n:
        j = i + 1
        while j < n and unicodedata.combining(text[j]):
            j += 1
        chunk = unicodedata.normalize("NFKC", text[i:j])
        for ch in chunk:
            if ch == SOFT_HYPHEN:
                continue
            if ch in QUOTE_MAP:
                ch = QUOTE_MAP[ch]
            elif ch in DASH_MAP:
                ch = DASH_MAP[ch]
            elif ch in NBSP_CHARS:
                ch = " "
            if ch.isspace():
                ch = " "
                if folded_chars and folded_chars[-1] == " ":
                    orig_end[-1] = j
                    continue
            folded_chars.append(ch)
            orig_start.append(i)
            orig_end.append(j)
        i = j
    return "".join(folded_chars), orig_start, orig_end


def fold(text: str) -> str:
    return fold_with_map(text or "")[0]


def locate_all(page_text: str, raw: str) -> list[list[int]]:
    """Locate every occurrence of folded raw in folded page; return original spans."""
    if not page_text or raw is None or raw == "":
        return []
    f_page, p_start, p_end = fold_with_map(page_text)
    f_raw = fold(raw)
    if not f_raw:
        return []
    queries = [f_raw]
    stripped = f_raw.strip()
    if stripped and stripped != f_raw:
        queries.append(stripped)
    found: list[list[int]] = []
    seen = set()
    for q in queries:
        start = 0
        while True:
            idx = f_page.find(q, start)
            if idx < 0:
                break
            orig = [p_start[idx], p_end[idx + len(q) - 1]]
            key = tuple(orig)
            if key not in seen:
                seen.add(key)
                found.append(orig)
            start = idx + 1
    return found


def locate_one(page_text: str, raw: str, prefer_span=None) -> list[int] | None:
    hits = locate_all(page_text, raw)
    if not hits:
        return None
    if prefer_span:
        overlapping = [h for h in hits if overlap(h, prefer_span)]
        if overlapping:
            return overlapping[0]
    return hits[0]


def overlap(a, b) -> bool:
    return bool(a and b and len(a) >= 2 and len(b) >= 2 and a[0] < b[1] and b[0] < a[1])


# ---------------------------------------------------------------------------
# Bounding boxes (scans)
# ---------------------------------------------------------------------------

def bbox_area(b) -> float:
    if not b or len(b) != 4:
        return 0.0
    x0, y0, x1, y1 = b
    return max(0.0, float(x1) - float(x0)) * max(0.0, float(y1) - float(y0))


def pad_bbox(b, pad: float = PAD_PT):
    return [float(b[0]) - pad, float(b[1]) - pad, float(b[2]) + pad, float(b[3]) + pad]


def bbox_intersection(a, b):
    x0 = max(float(a[0]), float(b[0]))
    y0 = max(float(a[1]), float(b[1]))
    x1 = min(float(a[2]), float(b[2]))
    y1 = min(float(a[3]), float(b[3]))
    return [x0, y0, x1, y1]


def scan_place(pred, key, pad: float = PAD_PT):
    """Return (ok, fraction_of_pred_inside_padded_key, iou_vs_unpadded_key)."""
    pred_area = bbox_area(pred)
    key_area = bbox_area(key)
    if pred_area <= 0:
        return False, 0.0, 0.0
    inter_pad = bbox_area(bbox_intersection(pred, pad_bbox(key, pad)))
    fraction = inter_pad / pred_area
    inter_key = bbox_area(bbox_intersection(pred, key))
    union = pred_area + key_area - inter_key
    iou = (inter_key / union) if union else 0.0
    return fraction >= SCAN_FRACTION, fraction, iou


# ---------------------------------------------------------------------------
# Normalized values
# ---------------------------------------------------------------------------

def same_normalized(a, b) -> bool:
    a = a or {}
    b = b or {}
    av, bv = a.get("value"), b.get("value")
    au, bu = a.get("unit"), b.get("unit")
    if au == "":
        au = None
    if bu == "":
        bu = None
    return av == bv and au == bu


# ---------------------------------------------------------------------------
# Documents, hashes, page text
# ---------------------------------------------------------------------------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def index_pdf_dir(pdf_dir: Path):
    by_hash = {}
    by_name = {}
    if not pdf_dir.exists():
        return by_hash, by_name
    for p in sorted(pdf_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() == ".pdf":
            digest = sha256_file(p)
            by_hash[digest] = p
            by_name[p.name] = p
            by_name[p.stem] = p
    return by_hash, by_name


def catalog_docs(record: dict) -> dict:
    """Map doc_id -> {doc_id, file_sha256, text_layer, source_url, synthetic}."""
    out = {}
    docs = record.get("docs") or []
    if docs:
        for i, d in enumerate(docs):
            entry = dict(d)
            if i == 0:
                entry.setdefault("text_layer", record.get("text_layer"))
                entry.setdefault("source_url", record.get("source_url"))
                entry.setdefault("file_sha256", record.get("file_sha256"))
            out[entry["doc_id"]] = entry
    top = {
        "doc_id": record["doc_id"],
        "file_sha256": record.get("file_sha256"),
        "text_layer": record.get("text_layer"),
        "source_url": record.get("source_url"),
        "synthetic": record.get("synthetic"),
    }
    out.setdefault(record["doc_id"], top)
    return out


def field_doc_id(field: dict, record: dict):
    """Return the field's doc_id, defaulting to the record's top-level id.

    Schema v0.8: field doc_id may be null only for expect/status conflict or
    absent, where places live on candidates. Callers that need to enforce
    that rule should use resolve_place_doc_id.
    """
    return field.get("doc_id") or record.get("doc_id")


def is_multi_doc(record: dict) -> bool:
    """True when the record catalogs more than one document."""
    ids = set()
    if record.get("doc_id"):
        ids.add(record["doc_id"])
    for d in record.get("docs") or []:
        if d.get("doc_id"):
            ids.add(d["doc_id"])
    return len(ids) > 1


def resolve_place_doc_id(place: dict, default_doc_id, multi: bool, *, kind: str):
    """Return (doc_id, error).

    kind is 'candidate' or 'field'. A cross-doc candidate with no doc_id
    fails. A present field in a multi-doc record with no doc_id fails
    (field doc_id may be null only for conflict/absent).
    """
    cid = place.get("doc_id")
    if cid:
        return cid, None
    if not multi:
        return default_doc_id, None
    if kind == "candidate":
        return None, "cross-doc candidate missing doc_id"
    return None, "field doc_id may be null only for conflict or absent"


def pdftotext_flags(options: str | None) -> list[str]:
    allowed = {
        "-layout",
        "-raw",
        "-nopgbrk",
        "-table",
        "-lineprinter",
        "-bbox",
        "-bbox-layout",
    }
    raw = (options or "-layout").split(";")[0].strip()
    try:
        import shlex
        tokens = shlex.split(raw) if raw else []
    except ValueError:
        tokens = raw.split()
    flags = [t for t in tokens if t in allowed]
    if "-layout" not in flags and not flags:
        flags = ["-layout"]
    return flags


class PageTextCache:
    def __init__(self):
        self._pages: dict[tuple, str] = {}
        self._errors: dict[tuple, str] = {}

    def get(self, pdf_path: Path, page: int, text_layer: dict | None) -> tuple[str | None, str | None]:
        layer = text_layer or {}
        tool = layer.get("tool") or "pdftotext"
        version = layer.get("version") or ""
        options = layer.get("options") or "-layout"
        key = (str(pdf_path.resolve()), int(page), tool, version, options)
        if key in self._pages:
            return self._pages[key], None
        if key in self._errors:
            return None, self._errors[key]
        if tool and tool != "pdftotext":
            err = f"unsupported text_layer.tool {tool!r} (scorer uses pdftotext)"
            self._errors[key] = err
            return None, err
        flags = pdftotext_flags(options)
        # Per-page extraction via -f/-l, then strip the trailing form-feed so
        # offsets match a whole-document pdftotext -layout split on \\f.
        cmd = ["pdftotext", *flags, "-f", str(page), "-l", str(page), str(pdf_path), "-"]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        except FileNotFoundError:
            err = "pdftotext not found on PATH"
            self._errors[key] = err
            return None, err
        if proc.returncode != 0:
            err = (proc.stderr or f"pdftotext exited {proc.returncode}").strip()
            self._errors[key] = err
            return None, err
        text = proc.stdout
        if text.endswith("\f"):
            text = text[:-1]
        self._pages[key] = text
        return text, None


# ---------------------------------------------------------------------------
# Place check
# ---------------------------------------------------------------------------

def is_scan_field(key_place: dict, run_place: dict) -> bool:
    """Scan rule applies when the key place carries a bbox (required for scans)."""
    return key_place.get("bbox") is not None


def span_in_page(page_text: str, span) -> bool:
    if not span or not page_text:
        return False
    try:
        a, b = int(span[0]), int(span[1])
    except (TypeError, ValueError, IndexError):
        return False
    return 0 <= a <= b <= len(page_text)


def folded_equal(a: str, b: str) -> bool:
    fa, fb = fold(a), fold(b)
    return fa == fb or fa.strip() == fb.strip()


def place_check(key_place: dict, run_place: dict, page_text: str | None, page_err: str | None):
    """Return {ok, why, diagnostic} for one key place vs one run place."""
    diag = {}
    k_page = key_place.get("page")
    r_page = run_place.get("page")
    raw = run_place.get("raw")
    r_span = run_place.get("span")

    if r_page is None or k_page is None:
        return {"ok": False, "why": "null page", "diagnostic": diag}
    if r_page != k_page:
        return {"ok": False, "why": f"page {r_page} vs key {k_page}", "diagnostic": diag}

    if is_scan_field(key_place, run_place):
        pred = run_place.get("bbox")
        keyb = key_place.get("bbox")
        if pred is None:
            return {"ok": False, "why": "scan field missing predicted bbox", "diagnostic": diag}
        ok, fraction, iou = scan_place(pred, keyb)
        diag["bbox_fraction_in_padded_key"] = fraction
        diag["iou"] = iou  # diagnostic only; never decides the outcome on its own
        if not ok:
            return {
                "ok": False,
                "why": (
                    f"less than half the predicted bbox area "
                    f"({fraction:.3f}) lies inside the key bbox padded by {PAD_PT:g} pt"
                ),
                "diagnostic": diag,
            }
        return {"ok": True, "why": "page matches and predicted bbox is inside padded key box", "diagnostic": diag}

    # Text-native: quote must appear on the stated page; then span overlap.
    if page_text is None:
        return {"ok": False, "why": page_err or "no page text", "diagnostic": diag}

    located = locate_all(page_text, raw) if raw else []
    used_span = None

    if r_span is not None:
        if not span_in_page(page_text, r_span):
            return {"ok": False, "why": "quote not found on stated page", "diagnostic": diag}
        extracted = page_text[int(r_span[0]):int(r_span[1])]
        if raw and not folded_equal(extracted, raw):
            # Stated span does not carry the quoted text (even after folding).
            if located and any(overlap(r_span, hit) for hit in located):
                used_span = r_span
            else:
                return {
                    "ok": False,
                    "why": "run span's text is not on the stated page",
                    "diagnostic": diag,
                }
        else:
            used_span = list(r_span)
    else:
        if not raw:
            return {"ok": False, "why": "no span and no raw to locate", "diagnostic": diag}
        if not located:
            return {"ok": False, "why": "quote not found on stated page", "diagnostic": diag}
        used_span = locate_one(page_text, raw, key_place.get("span"))

    # Even with a provided span, the quoted text must be on the page.
    if raw and not located and (r_span is None or not folded_equal(page_text[int(r_span[0]):int(r_span[1])], raw)):
        return {"ok": False, "why": "quote not found on stated page", "diagnostic": diag}

    k_span = key_place.get("span")
    if k_span is None:
        return {"ok": False, "why": "key has no span", "diagnostic": diag}
    if not overlap(used_span, k_span):
        return {"ok": False, "why": "span does not overlap key span", "diagnostic": diag}
    return {"ok": True, "why": "page matches and span overlaps key span", "diagnostic": diag}


# ---------------------------------------------------------------------------
# Reconciliation
# ---------------------------------------------------------------------------

def _as_number(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _as_date(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        m = ISO_DATE_RE.match(value.strip())
        if not m:
            return None
        try:
            return date.fromisoformat(m.group(1))
        except ValueError:
            return None
    return None


def evaluate_recon_group(name: str, members: list[dict], run_by_name: dict) -> dict:
    """Evaluate a recon_group only when the rule is one the schema can imply.

    The schema stores only a group name (e.g. 'weights', 'dates'). It has no
    field marking a total, no operator, and no role for dates. We evaluate
    two implied patterns and report a gap otherwise, rather than inventing a
    desk-specific rule.
    """
    result = {"name": name, "members": [m["name"] for m in members], "pass": None, "gap": None, "rule": None}

    # Sum pattern: one member whose name marks it as a total, remaining
    # members numeric, same unit (or all units null), sum == total.
    totals = [m for m in members if TOTAL_NAME_RE.search(m["name"] or "")]
    if len(totals) == 1 and len(members) >= 2:
        others = [m for m in members if m is not totals[0]]
        t_run = run_by_name.get(totals[0]["name"])
        t_val = _as_number((t_run or {}).get("normalized", {}).get("value") if t_run else None)
        parts = []
        units = []
        all_numeric = t_val is not None
        for m in others:
            r = run_by_name.get(m["name"])
            nv = (r or {}).get("normalized") or {}
            num = _as_number(nv.get("value"))
            if num is None:
                all_numeric = False
                break
            parts.append(num)
            units.append(nv.get("unit") or None)
        t_unit = ((t_run or {}).get("normalized") or {}).get("unit") or None
        if all_numeric and all(u == units[0] for u in units) and t_unit == units[0]:
            s = sum(parts)
            ok = abs(s - t_val) <= max(1e-9, 1e-6 * max(abs(t_val), abs(s), 1.0))
            result.update({
                "pass": ok,
                "rule": "sum of numeric members equals the member whose name marks it as a total",
                "values": {"parts": parts, "total": t_val, "unit": t_unit},
            })
            return result

    # Date ordering: at least one start-like and one end-like ISO date.
    starts, ends, undated = [], [], []
    for m in members:
        r = run_by_name.get(m["name"])
        val = (r or {}).get("normalized", {}).get("value") if r else None
        d = _as_date(val)
        if d is None:
            undated.append(m["name"])
            continue
        if START_NAME_RE.search(m["name"] or ""):
            starts.append((m["name"], d))
        elif END_NAME_RE.search(m["name"] or ""):
            ends.append((m["name"], d))
        else:
            undated.append(m["name"])
    if starts and ends and not undated:
        ok = all(s[1] <= e[1] for s in starts for e in ends)
        result.update({
            "pass": ok,
            "rule": "start/issue/from dates are on or before end/due/expiry dates",
            "values": {
                "start": {n: d.isoformat() for n, d in starts},
                "end": {n: d.isoformat() for n, d in ends},
            },
        })
        return result

    result["gap"] = (
        "schema has no way to declare the reconciliation rule for this group "
        f"{name!r} (only a group name is stored; no operator, total marker, or "
        "date roles). Scorer evaluates only 'sum of numeric members == member "
        "marked total by name' and 'dates ordering' when those patterns are "
        "unambiguous; it does not invent a desk-specific rule."
    )
    result["rule"] = None
    result["pass"] = None
    return result


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def _minimal_validate(record: dict, kind: str) -> list[str]:
    errs = []
    required = ["doc_id", "file_sha256", "source_url", "synthetic", "fields", "text_layer"]
    for k in required:
        if k not in record:
            errs.append(f"{kind} missing required key {k!r}")
    if "text_layer" in record:
        tl = record["text_layer"] or {}
        for k in ("tool", "version", "options"):
            if k not in tl:
                errs.append(f"{kind} text_layer missing {k!r}")
    if "file_sha256" in record and record["file_sha256"] is not None:
        if not re.fullmatch(r"[0-9a-f]{64}", str(record["file_sha256"])):
            errs.append(f"{kind} file_sha256 is not a 64-char lowercase hex digest")
    if "fields" in record and not isinstance(record["fields"], list):
        errs.append(f"{kind} fields must be an array")
    else:
        for i, f in enumerate(record.get("fields") or []):
            for k in ("name", "raw", "normalized", "page", "span", "bbox"):
                if k not in f:
                    errs.append(f"{kind} fields[{i}] missing {k!r}")
            if "normalized" in f and isinstance(f["normalized"], dict) and "value" not in f["normalized"]:
                errs.append(f"{kind} fields[{i}].normalized missing value")
    return errs


def validate_record(record: dict, kind: str) -> list[str]:
    try:
        import jsonschema
    except ImportError:
        return _minimal_validate(record, kind)
    schema_path = Path(__file__).resolve().parent / "answer-key.schema.json"
    try:
        schema = json.loads(schema_path.read_text())
        jsonschema.validate(record, schema)
        return []
    except Exception as exc:  # includes FileNotFoundError, ValidationError
        return [f"{kind} schema validation: {exc}"]


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def _run_fields_grouped(run: dict) -> dict:
    """Group run fields by name, preserving every copy (v0.7: never collapse)."""
    out = {}
    for f in run.get("fields") or []:
        out.setdefault(f["name"], []).append(f)
    return out


def _place_of(field: dict) -> dict:
    return {
        "raw": field.get("raw"),
        "page": field.get("page"),
        "span": field.get("span"),
        "bbox": field.get("bbox"),
        "doc_id": field.get("doc_id"),
    }


def score(key: dict, run: dict, pdf_dir, cache: PageTextCache | None = None) -> dict:
    pdf_dir = Path(pdf_dir)
    cache = cache or PageTextCache()
    by_hash, by_name = index_pdf_dir(pdf_dir)

    validation = validate_record(key, "key") + validate_record(run, "run")

    key_docs = catalog_docs(key)
    run_docs = catalog_docs(run)
    hash_checks = []
    hash_ok = True
    resolved = {}  # doc_id -> {path, ok, ...}

    all_ids = list(dict.fromkeys(list(key_docs) + list(run_docs)))
    for doc_id in all_ids:
        kd = key_docs.get(doc_id) or {}
        rd = run_docs.get(doc_id) or {}
        declared_key = kd.get("file_sha256")
        declared_run = rd.get("file_sha256")
        path = by_hash.get(declared_key) if declared_key else None
        file_hash = sha256_file(path) if path else None
        err = None
        ok = True
        if declared_key and declared_run and declared_key != declared_run:
            ok = False
            err = "key and run file_sha256 differ for this doc_id"
        if declared_key and path is None:
            # Fall back to a filename match only to report a mismatch, not to score against the wrong file.
            fallback = by_name.get(doc_id) or by_name.get(f"{doc_id}.pdf")
            if fallback:
                file_hash = sha256_file(fallback)
                ok = False
                err = (
                    f"pdf in {pdf_dir} named like {doc_id} has sha256 {file_hash}, "
                    f"which does not match declared key hash {declared_key}"
                )
                path = None  # do not use the mismatched file for place checks
            else:
                ok = False
                err = f"no PDF in {pdf_dir} with sha256 {declared_key}"
        elif declared_key and file_hash and file_hash != declared_key:
            ok = False
            err = "file on disk does not match declared key hash"
        if not ok:
            hash_ok = False
        resolved[doc_id] = {
            "path": path,
            "ok": ok and path is not None,
            "text_layer": kd.get("text_layer") or rd.get("text_layer"),
        }
        hash_checks.append({
            "doc_id": doc_id,
            "declared_key": declared_key,
            "declared_run": declared_run,
            "file": str(path) if path else None,
            "file_sha256": file_hash,
            "ok": ok and path is not None and (file_hash == declared_key),
            "error": err,
        })

    run_grouped = _run_fields_grouped(run)
    used = set()
    fields_out = []

    def page_for(doc_id: str, page, layer=None):
        info = resolved.get(doc_id) or {}
        if not info.get("ok") or info.get("path") is None or page is None:
            reason = None
            if not info.get("ok"):
                reason = "hash mismatch or PDF not found; place text not extracted"
            elif page is None:
                reason = "null page"
            return None, reason
        return cache.get(info["path"], int(page), layer or info.get("text_layer"))

    multi = is_multi_doc(key) or is_multi_doc(run)

    def check_place_against(key_place, run_place, default_doc_id, *, kind="field"):
        kdoc, kerr = resolve_place_doc_id(key_place, default_doc_id, multi, kind=kind)
        rdoc, rerr = resolve_place_doc_id(run_place, default_doc_id, multi, kind=kind)
        if kerr or rerr:
            return {"ok": False, "why": kerr or rerr, "diagnostic": {}}
        if kdoc != rdoc:
            return {"ok": False, "why": f"doc_id {rdoc} vs key {kdoc}", "diagnostic": {}}
        doc_id = rdoc
        layer = (resolved.get(doc_id) or {}).get("text_layer")
        text, err = page_for(doc_id, run_place.get("page"), layer)
        return place_check(key_place, run_place, text, err)

    def score_one_copy(kf, rf):
        """Score a single run copy against the key field. Does not apply the duplicate rule."""
        exp = kf.get("expect") or "present"
        recon = kf.get("recon_group")
        default_doc = field_doc_id(kf, key)
        row = {
            "name": kf["name"],
            "expect": exp,
            "outcome": None,
            "why": "",
            "recon_group": recon,
            "doc_id": default_doc,
            "_value_ok": False,
            "_place_ok": False,
        }
        if rf:
            row["confidence"] = rf.get("confidence")  # recorded, never used for the outcome

        if exp == "absent":
            if rf is None:
                row["outcome"] = "missing"
                row["why"] = "field not returned"
            elif rf.get("status") == "not_in_document":
                has_value = rf.get("normalized", {}).get("value") is not None or (
                    rf.get("raw") not in (None, "")
                )
                if has_value:
                    row["outcome"] = "extra"
                    row["why"] = f"returned value {rf.get('normalized')} where the document states none"
                else:
                    row["outcome"] = "ok"
                    row["why"] = "reported not_in_document"
                    row["_value_ok"] = True
                    row["_place_ok"] = True
            else:
                row["outcome"] = "extra"
                row["why"] = (
                    f"returned value {rf.get('normalized')} where the document states none"
                    if (rf.get("normalized") or {}).get("value") is not None or rf.get("raw") not in (None, "")
                    else f"status {rf.get('status')!r} on an absent field"
                )

        elif exp == "conflict":
            if rf is None:
                row["outcome"] = "missing"
                row["why"] = "field not returned"
            elif rf.get("status") != "conflict":
                row["outcome"] = "wrong_value"
                row["why"] = f"picked one value (status {rf.get('status')}, p{rf.get('page')})"
            else:
                key_cands = kf.get("candidates") or []
                run_cands = rf.get("candidates") or []
                hits = []
                why_miss = []
                for i, kc in enumerate(key_cands):
                    kc_place = {
                        "raw": kc.get("raw"),
                        "page": kc.get("page"),
                        "span": kc.get("span"),
                        "bbox": kc.get("bbox"),
                        "doc_id": kc.get("doc_id"),
                    }
                    matched = False
                    last_why = "no run candidate"
                    for rc in run_cands:
                        rc_place = {
                            "raw": rc.get("raw"),
                            "page": rc.get("page"),
                            "span": rc.get("span"),
                            "bbox": rc.get("bbox"),
                            "doc_id": rc.get("doc_id"),
                        }
                        chk = check_place_against(kc_place, rc_place, default_doc, kind="candidate")
                        last_why = chk["why"]
                        if chk.get("diagnostic"):
                            row.setdefault("diagnostics", []).append(
                                {"key_candidate": i, **chk["diagnostic"]}
                            )
                        if chk["ok"]:
                            matched = True
                            break
                    hits.append(matched)
                    if not matched:
                        why_miss.append(f"candidate {i} (p{kc_place.get('page')}): {last_why}")
                if key_cands and all(hits):
                    row["outcome"] = "ok"
                    row["why"] = "listed every candidate"
                    row["_value_ok"] = True
                    row["_place_ok"] = True
                else:
                    row["outcome"] = "wrong_value"
                    row["why"] = (
                        f"conflict flagged but candidates matched {sum(hits)}/{len(hits)}"
                        + ("; " + "; ".join(why_miss) if why_miss else "")
                    )

        else:  # present
            status = rf.get("status") if rf is not None else None
            value = (rf.get("normalized") or {}).get("value") if rf is not None else None
            if rf is None:
                row["outcome"] = "missing"
                row["why"] = "field not returned"
            elif status == "not_in_document" or (status in (None, "found") and value is None):
                row["outcome"] = "missing"
                row["why"] = f"status {status}"
            elif status == "conflict":
                row["outcome"] = "wrong_value"
                row["why"] = "flagged conflict on a single-valued field"
            else:
                value_ok = same_normalized(rf.get("normalized"), kf.get("normalized"))
                chk = check_place_against(_place_of(kf), _place_of(rf), default_doc, kind="field")
                if chk.get("diagnostic"):
                    row["diagnostic"] = chk["diagnostic"]
                place_ok = chk["ok"]
                row["_value_ok"] = value_ok
                row["_place_ok"] = place_ok
                if not value_ok:
                    row["outcome"] = "wrong_value"
                    row["why"] = (
                        f"{rf.get('normalized')} vs key {kf.get('normalized')}"
                        + (f"; {chk['why']}" if not place_ok else "")
                    )
                elif not place_ok:
                    row["outcome"] = "right_value_wrong_place"
                    row["why"] = chk["why"]
                else:
                    row["outcome"] = "ok"
                    row["why"] = "value and place match"
        return row

    def finish_row(row, copies):
        """Apply the v0.7 duplicate-name rule and drop internal flags."""
        n = len(copies)
        row["duplicate_count"] = n
        if n > 1:
            row["route_to_person"] = True
        for k in ("_value_ok", "_place_ok"):
            row.pop(k, None)
        return row

    for kf in key.get("fields") or []:
        name = kf["name"]
        copies = list(run_grouped.get(name) or [])
        if copies:
            used.add(name)
        exp = kf.get("expect") or "present"

        if not copies:
            row = score_one_copy(kf, None)
            fields_out.append(finish_row(row, copies))
            continue

        copy_rows = [score_one_copy(kf, rf) for rf in copies]
        found_copies = [c for c in copies if c.get("status") == "found"]

        # expect=conflict: N 'found' copies (instead of one conflict record) → wrong_value.
        if exp == "conflict" and len(found_copies) >= 2:
            row = {
                "name": name,
                "expect": exp,
                "outcome": "wrong_value",
                "why": (
                    f"{len(found_copies)} 'found' copies; expect=conflict requires "
                    "status conflict listing every candidate, not N found values"
                ),
                "recon_group": kf.get("recon_group"),
                "doc_id": field_doc_id(kf, key),
                "duplicate_count": len(copies),
                "route_to_person": True,
                "copy_outcomes": [
                    {"status": c.get("status"), "outcome": r["outcome"], "why": r["why"]}
                    for c, r in zip(copies, copy_rows)
                ],
            }
            fields_out.append(row)
            continue

        if len(copies) == 1:
            fields_out.append(finish_row(copy_rows[0], copies))
            continue

        # Two or more copies: ok only if every copy passes value and place;
        # right_value_wrong_place if every value matches but a place fails;
        # otherwise wrong_value (or extra, if every copy is extra).
        outcomes = [r["outcome"] for r in copy_rows]
        row = dict(copy_rows[0])
        row["copy_outcomes"] = [
            {"status": c.get("status"), "outcome": r["outcome"], "why": r["why"]}
            for c, r in zip(copies, copy_rows)
        ]
        if all(o == "ok" for o in outcomes):
            row["outcome"] = "ok"
            row["why"] = f"all {len(copies)} copies pass value and place"
        elif all(o == "extra" for o in outcomes):
            row["outcome"] = "extra"
            row["why"] = f"all {len(copies)} copies returned a value where the document states none"
        elif all(o == "missing" for o in outcomes):
            row["outcome"] = "missing"
            row["why"] = f"all {len(copies)} copies missing"
        elif all(r["_value_ok"] for r in copy_rows) and any(not r["_place_ok"] for r in copy_rows):
            row["outcome"] = "right_value_wrong_place"
            whys = [r["why"] for r in copy_rows if r["outcome"] != "ok"]
            row["why"] = (
                f"all {len(copies)} copies match the value but a place fails"
                + (": " + "; ".join(whys) if whys else "")
            )
        else:
            row["outcome"] = "wrong_value"
            whys = [r["why"] for r in copy_rows if r["outcome"] != "ok"]
            row["why"] = (
                f"not every copy of {name} passed value and place"
                + (": " + "; ".join(whys) if whys else "")
            )
        fields_out.append(finish_row(row, copies))

    for name, copies in run_grouped.items():
        if name not in used:
            fields_out.append({
                "name": name,
                "expect": None,
                "outcome": "extra",
                "why": "field not in key",
                "recon_group": copies[0].get("recon_group"),
                "doc_id": field_doc_id(copies[0], run),
                "duplicate_count": len(copies),
                **({"route_to_person": True} if len(copies) > 1 else {}),
            })

    # Reconciliation, evaluated on the run's values. A failed group is flagged

    # Reconciliation, evaluated on the run's values. A failed group is flagged
    # on its member rows; it does not rewrite the per-field outcome.
    groups = {}
    group_names = []
    for kf in key.get("fields") or []:
        g = kf.get("recon_group")
        if g and g not in group_names:
            group_names.append(g)
    for g in group_names:
        members = [kf for kf in key["fields"] if kf.get("recon_group") == g]
        # For recon, use a single normalized value per name. If duplicate
        # copies disagree, evaluate_recon_group will see a marker field.
        run_by_name = {}
        for m in members:
            copies = run_grouped.get(m["name"]) or []
            if not copies:
                continue
            norms = [c.get("normalized") for c in copies]
            if all(same_normalized(norms[0], n) for n in norms[1:]):
                run_by_name[m["name"]] = copies[0]
            else:
                run_by_name[m["name"]] = {
                    "name": m["name"],
                    "normalized": {"value": None, "unit": None},
                    "x_duplicate_values_disagree": True,
                }
        groups[g] = evaluate_recon_group(g, members, run_by_name)
        if groups[g].get("pass") is False:
            for row in fields_out:
                if row.get("recon_group") == g:
                    row["recon_group_failed"] = True

    schema_gaps = []
    for g, info in groups.items():
        if info.get("gap"):
            schema_gaps.append(info["gap"])

    counts = dict(Counter(r["outcome"] for r in fields_out))
    return {
        "schema_version": SCHEMA_VERSION,
        "scorer": SCORER_ID,
        "run_id": run.get("run_id"),
        "prompt_version": run.get("prompt_version"),
        "hash_ok": hash_ok,
        "hash_checks": hash_checks,
        "validation": validation,
        "counts": counts,
        "recon_groups": groups,
        "schema_gaps": schema_gaps,
        "fields": fields_out,
    }


def load_json(path: Path) -> dict:
    with path.open() as f:
        return json.load(f)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Score a v0.8 run record against an answer key.")
    p.add_argument("--key", required=True, help="answer-key JSON")
    p.add_argument("--run", required=True, help="run-record JSON")
    p.add_argument("--pdf-dir", required=True, help="directory of PDFs to hash-match")
    p.add_argument("--out", help="optional results JSON path (also printed to stdout)")
    args = p.parse_args(argv)
    key = load_json(Path(args.key))
    run = load_json(Path(args.run))
    result = score(key, run, args.pdf_dir)
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        Path(args.out).write_text(text)
    sys.stdout.write(text)
    if any(
        k not in (key if False else {})
        for k in ()
    ):
        pass
    # Non-zero only on unusable input (missing required structure), not on field misses.
    if not isinstance(key, dict) or not isinstance(run, dict):
        return 2
    if "fields" not in key or "fields" not in run:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
