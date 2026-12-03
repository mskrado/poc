#!/usr/bin/env python3
"""Tests for shared/score.py against schema v0.6.

Fixtures are tiny text-native PDFs built with LibreOffice (Unicode, including
curly quotes) so pdftotext 25.03.0 -layout produces a stable text layer.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import score as scorer

HERE = Path(__file__).resolve().parent
TEXT_LAYER = {"tool": "pdftotext", "version": "25.03.0", "options": "-layout"}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _html_for(text: str) -> str:
    escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'><style>"
        "body { font-family: 'DejaVu Sans', sans-serif; font-size: 12pt; }"
        "p { white-space: pre; margin: 0 0 1em 0; }"
        "</style></head><body><p>"
        + escaped
        + "</p></body></html>"
    )


def _soffice_pdf(html: str, dest: Path) -> None:
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "doc.html"
        src.write_text(html, encoding="utf-8")
        proc = subprocess.run(
            ["soffice", "--headless", "--convert-to", "pdf", "--outdir", td, str(src)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"soffice failed: {proc.stderr or proc.stdout}")
        produced = Path(td) / "doc.pdf"
        if not produced.exists():
            raise RuntimeError("soffice did not write doc.pdf")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(produced, dest)


def write_pdf(path: Path, pages: list[str]) -> None:
    """Write a text-native PDF whose pdftotext -layout output contains `pages`."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if len(pages) == 1:
        _soffice_pdf(_html_for(pages[0]), path)
        return
    with tempfile.TemporaryDirectory() as td:
        parts = []
        for i, text in enumerate(pages, 1):
            part = Path(td) / f"p{i}.pdf"
            _soffice_pdf(_html_for(text), part)
            parts.append(part)
        proc = subprocess.run(
            ["pdfunite", *map(str, parts), str(path)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"pdfunite failed: {proc.stderr or proc.stdout}")


def page_text(pdf: Path, page: int) -> str:
    text, err = scorer.PageTextCache().get(pdf, page, TEXT_LAYER)
    if text is None:
        raise RuntimeError(err)
    return text


def span_of(text: str, needle: str) -> list[int]:
    i = text.find(needle)
    if i < 0:
        raise AssertionError(f"needle not in page text: {needle!r}\n{text!r}")
    return [i, i + len(needle)]


def record(doc_id, pdf: Path, fields, *, synthetic=False, source="https://example.test/doc.pdf", **extra):
    rec = {
        "doc_id": doc_id,
        "source_url": source,
        "file_sha256": sha256_file(pdf),
        "synthetic": synthetic,
        "text_layer": dict(TEXT_LAYER),
        "fields": fields,
    }
    rec.update(extra)
    return rec


def field(name, raw, value, unit, page, span, **kw):
    f = {
        "name": name,
        "raw": raw,
        "normalized": {"value": value, "unit": unit},
        "page": page,
        "span": span,
        "bbox": kw.pop("bbox", None),
    }
    f.update(kw)
    return f


def outcome(result, name):
    for row in result["fields"]:
        if row["name"] == name:
            return row
    raise KeyError(name)


class FoldTests(unittest.TestCase):
    def test_curly_quotes_dashes_nbsp_softhyphen(self):
        original = "Customer\u2019s records \u201cquoted\u201d term\u00A0\u2014 value\u00AD 12"
        folded, starts, ends = scorer.fold_with_map(original)
        self.assertEqual(folded, "Customer's records \"quoted\" term - value 12")
        # Offsets map back into the original string.
        self.assertEqual(original[starts[0]:ends[0]], "C")
        # Soft hyphen is dropped and does not occupy a folded slot.
        self.assertNotIn("\u00AD", folded)

    def test_locate_straight_in_curly_page(self):
        page = "See Customer\u2019s records \u201cquoted\u201d on this page."
        hits = scorer.locate_all(page, "Customer's records \"quoted\"")
        self.assertTrue(hits)
        start, end = hits[0]
        self.assertIn("Customer", page[start:end])
        self.assertTrue(scorer.overlap(hits[0], [page.find("Customer"), page.find("on")]))


class ScorerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = Path(tempfile.mkdtemp(prefix="pf8-score-"))
        # Page 1 has typographic punctuation; page 2 has a second start-date rule
        # and a totals block used for recon tests.
        cls.page1 = (
            "Service start: Customer\u2019s records \u201cquoted\u201d "
            "the term is twelve (12) months \u2014 see rule A."
        )
        cls.page2 = (
            "Rule B: start is first use or the 180th day. "
            "Line A 40.00 USD. Line B 60.00 USD. Invoice total 100.00 USD. "
            "Issue date 2026-01-15. Due date 2026-02-15."
        )
        cls.pdf = cls.td / "main.pdf"
        write_pdf(cls.pdf, [cls.page1, cls.page2])
        cls.p1 = page_text(cls.pdf, 1)
        cls.p2 = page_text(cls.pdf, 2)
        # Second document for cross-doc tests.
        cls.page_po = "PO number PO-99. Ordered quantity 5."
        cls.pdf_po = cls.td / "po.pdf"
        write_pdf(cls.pdf_po, [cls.page_po])
        cls.ppo = page_text(cls.pdf_po, 1)

        cls.span_term = span_of(cls.p1, "twelve (12) months")
        cls.span_rule_a = span_of(cls.p1, "rule A")
        cls.span_rule_b = span_of(cls.p2, "start is first use or the 180th day")
        cls.span_line_a = span_of(cls.p2, "40.00")
        cls.span_line_b = span_of(cls.p2, "60.00")
        cls.span_total = span_of(cls.p2, "100.00")
        cls.span_issue = span_of(cls.p2, "2026-01-15")
        cls.span_due = span_of(cls.p2, "2026-02-15")
        cls.span_po = span_of(cls.ppo, "PO-99")
        # Curly-quoted phrase as it appears in the original text layer.
        cls.raw_curly = "Customer\u2019s records \u201cquoted\u201d"
        cls.span_curly = span_of(cls.p1, cls.raw_curly)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def score(self, key, run, pdf_dir=None):
        return scorer.score(key, run, pdf_dir or self.td)

    def base_key_fields(self):
        return [
            field(
                "service_term.default_months",
                "twelve (12) months",
                12,
                "month",
                1,
                self.span_term,
            )
        ]

    def test_ok_value_and_place(self):
        key = record("main", self.pdf, self.base_key_fields())
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "service_term.default_months",
                    "twelve (12) months",
                    12,
                    "month",
                    1,
                    self.span_term,
                    status="found",
                )
            ],
            prompt_version="t",
            run_id="ok",
        )
        res = self.score(key, run)
        self.assertTrue(res["hash_ok"])
        self.assertEqual(outcome(res, "service_term.default_months")["outcome"], "ok")
        self.assertEqual(res["counts"].get("ok"), 1)

    def test_wrong_value(self):
        key = record("main", self.pdf, self.base_key_fields())
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "service_term.default_months",
                    "twelve (12) months",
                    24,
                    "month",
                    1,
                    self.span_term,
                    status="found",
                )
            ],
            prompt_version="t",
            run_id="wrong",
        )
        res = self.score(key, run)
        self.assertEqual(outcome(res, "service_term.default_months")["outcome"], "wrong_value")

    def test_wrong_unit(self):
        key = record("main", self.pdf, self.base_key_fields())
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "service_term.default_months",
                    "twelve (12) months",
                    12,
                    "day",
                    1,
                    self.span_term,
                    status="found",
                )
            ],
            prompt_version="t",
            run_id="unit",
        )
        res = self.score(key, run)
        self.assertEqual(outcome(res, "service_term.default_months")["outcome"], "wrong_value")

    def test_missing(self):
        key = record("main", self.pdf, self.base_key_fields())
        run = record("main", self.pdf, [], prompt_version="t", run_id="missing")
        res = self.score(key, run)
        self.assertEqual(outcome(res, "service_term.default_months")["outcome"], "missing")

    def test_extra_not_in_key(self):
        key = record("main", self.pdf, self.base_key_fields())
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "service_term.default_months",
                    "twelve (12) months",
                    12,
                    "month",
                    1,
                    self.span_term,
                    status="found",
                ),
                field("invented.field", "nope", "nope", None, 1, self.span_term, status="found"),
            ],
            prompt_version="t",
            run_id="extra",
        )
        res = self.score(key, run)
        self.assertEqual(outcome(res, "invented.field")["outcome"], "extra")

    def test_right_value_wrong_place_page(self):
        key = record("main", self.pdf, self.base_key_fields())
        # Same raw, but claimed on page 2, where the quote does not appear.
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "service_term.default_months",
                    "twelve (12) months",
                    12,
                    "month",
                    2,
                    [0, 10],
                    status="found",
                )
            ],
            prompt_version="t",
            run_id="wrong-page",
        )
        res = self.score(key, run)
        row = outcome(res, "service_term.default_months")
        self.assertEqual(row["outcome"], "right_value_wrong_place")

    def test_right_value_wrong_place_span(self):
        key = record("main", self.pdf, self.base_key_fields())
        # Quote is on the page, but the run span points at a non-overlapping phrase.
        other = span_of(self.p1, "rule A")
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "service_term.default_months",
                    "rule A",
                    12,
                    "month",
                    1,
                    other,
                    status="found",
                )
            ],
            prompt_version="t",
            run_id="wrong-span",
        )
        res = self.score(key, run)
        row = outcome(res, "service_term.default_months")
        self.assertEqual(row["outcome"], "right_value_wrong_place")
        self.assertIn("overlap", row["why"])

    def test_curly_quote_fold(self):
        """Run quotes the phrase with straight quotes; the page uses curly ones."""
        key = record(
            "main",
            self.pdf,
            [
                field(
                    "citation.phrase",
                    self.raw_curly,
                    "quoted",
                    None,
                    1,
                    self.span_curly,
                )
            ],
        )
        straight = "Customer's records \"quoted\""
        # Omit the run span so the scorer must locate the folded text and map
        # offsets back to the original text layer.
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "citation.phrase",
                    straight,
                    "quoted",
                    None,
                    1,
                    None,
                    status="found",
                )
            ],
            prompt_version="t",
            run_id="fold",
        )
        res = self.score(key, run)
        row = outcome(res, "citation.phrase")
        self.assertEqual(row["outcome"], "ok", row)

    def test_absent_ok(self):
        key = record(
            "main",
            self.pdf,
            [
                field(
                    "renewal_term.length",
                    None,
                    None,
                    None,
                    None,
                    None,
                    expect="absent",
                )
            ],
        )
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "renewal_term.length",
                    None,
                    None,
                    None,
                    None,
                    None,
                    status="not_in_document",
                )
            ],
            prompt_version="t",
            run_id="absent-ok",
        )
        res = self.score(key, run)
        self.assertEqual(outcome(res, "renewal_term.length")["outcome"], "ok")

    def test_absent_extra(self):
        key = record(
            "main",
            self.pdf,
            [
                field(
                    "renewal_term.length",
                    None,
                    None,
                    None,
                    None,
                    None,
                    expect="absent",
                )
            ],
        )
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "renewal_term.length",
                    "twelve (12) months",
                    12,
                    "month",
                    1,
                    self.span_term,
                    status="found",
                )
            ],
            prompt_version="t",
            run_id="absent-extra",
        )
        res = self.score(key, run)
        self.assertEqual(outcome(res, "renewal_term.length")["outcome"], "extra")

    def test_conflict_ok(self):
        key = record(
            "main",
            self.pdf,
            [
                field(
                    "start_date.rule",
                    None,
                    None,
                    None,
                    None,
                    None,
                    expect="conflict",
                    candidates=[
                        {
                            "raw": "rule A",
                            "page": 1,
                            "span": self.span_rule_a,
                            "bbox": None,
                        },
                        {
                            "raw": "start is first use or the 180th day",
                            "page": 2,
                            "span": self.span_rule_b,
                            "bbox": None,
                        },
                    ],
                )
            ],
        )
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "start_date.rule",
                    None,
                    None,
                    None,
                    None,
                    None,
                    status="conflict",
                    candidates=[
                        {
                            "raw": "rule A",
                            "page": 1,
                            "span": self.span_rule_a,
                            "bbox": None,
                        },
                        {
                            "raw": "start is first use or the 180th day",
                            "page": 2,
                            "span": self.span_rule_b,
                            "bbox": None,
                        },
                    ],
                )
            ],
            prompt_version="t",
            run_id="conflict-ok",
        )
        res = self.score(key, run)
        self.assertEqual(outcome(res, "start_date.rule")["outcome"], "ok", outcome(res, "start_date.rule"))

    def test_conflict_picked_one(self):
        key = record(
            "main",
            self.pdf,
            [
                field(
                    "start_date.rule",
                    None,
                    None,
                    None,
                    None,
                    None,
                    expect="conflict",
                    candidates=[
                        {
                            "raw": "rule A",
                            "page": 1,
                            "span": self.span_rule_a,
                            "bbox": None,
                        },
                        {
                            "raw": "start is first use or the 180th day",
                            "page": 2,
                            "span": self.span_rule_b,
                            "bbox": None,
                        },
                    ],
                )
            ],
        )
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "start_date.rule",
                    "rule A",
                    "rule A",
                    None,
                    1,
                    self.span_rule_a,
                    status="found",
                )
            ],
            prompt_version="t",
            run_id="conflict-one",
        )
        res = self.score(key, run)
        row = outcome(res, "start_date.rule")
        self.assertEqual(row["outcome"], "wrong_value")
        self.assertIn("picked one", row["why"])

    def test_cross_doc(self):
        inv_field = field(
            "invoice.po_number",
            "PO-99",
            "po-99",
            None,
            1,
            # PO number is not on the invoice PDF; plant it on the PO doc only.
            # Use a field that lives on the invoice: the term, plus a PO field on po.pdf.
            self.span_term,
            doc_id="main",
        )
        # Swap: invoice field is the term on main.pdf; po field is PO-99 on po.pdf.
        inv_field = field(
            "invoice.term_months",
            "twelve (12) months",
            12,
            "month",
            1,
            self.span_term,
            doc_id="main",
        )
        po_field = field(
            "po.number",
            "PO-99",
            "PO-99",
            None,
            1,
            self.span_po,
            doc_id="po",
        )
        docs = [
            {
                "doc_id": "main",
                "file_sha256": sha256_file(self.pdf),
                "synthetic": False,
                "source_url": "https://example.test/main.pdf",
                "text_layer": dict(TEXT_LAYER),
            },
            {
                "doc_id": "po",
                "file_sha256": sha256_file(self.pdf_po),
                "synthetic": False,
                "source_url": "https://example.test/po.pdf",
                "text_layer": dict(TEXT_LAYER),
            },
        ]
        key = record("main", self.pdf, [inv_field, po_field], docs=docs)
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "invoice.term_months",
                    "twelve (12) months",
                    12,
                    "month",
                    1,
                    self.span_term,
                    status="found",
                    doc_id="main",
                ),
                field(
                    "po.number",
                    "PO-99",
                    "PO-99",
                    None,
                    1,
                    self.span_po,
                    status="found",
                    doc_id="po",
                ),
            ],
            docs=docs,
            prompt_version="t",
            run_id="cross",
        )
        res = self.score(key, run)
        self.assertTrue(res["hash_ok"], res["hash_checks"])
        self.assertEqual(outcome(res, "invoice.term_months")["outcome"], "ok")
        self.assertEqual(outcome(res, "po.number")["outcome"], "ok")
        self.assertEqual(outcome(res, "po.number")["doc_id"], "po")

    def test_cross_doc_candidate_requires_doc_id(self):
        """v0.8: conflict candidates carry their own doc_id; a cross-doc
        candidate with no doc_id fails its place check. Field doc_id may be
        null on the conflict field itself. The same quotes pass when each
        candidate names its doc."""
        docs = [
            {
                "doc_id": "main",
                "file_sha256": sha256_file(self.pdf),
                "synthetic": False,
                "source_url": "https://example.test/main.pdf",
                "text_layer": dict(TEXT_LAYER),
            },
            {
                "doc_id": "po",
                "file_sha256": sha256_file(self.pdf_po),
                "synthetic": False,
                "source_url": "https://example.test/po.pdf",
                "text_layer": dict(TEXT_LAYER),
            },
        ]
        key = record(
            "main",
            self.pdf,
            [
                field(
                    "remit_to.address",
                    None,
                    None,
                    None,
                    None,
                    None,
                    expect="conflict",
                    doc_id=None,
                    candidates=[
                        {
                            "raw": "rule A",
                            "page": 1,
                            "span": self.span_rule_a,
                            "bbox": None,
                            "doc_id": "main",
                        },
                        {
                            "raw": "PO-99",
                            "page": 1,
                            "span": self.span_po,
                            "bbox": None,
                            "doc_id": "po",
                        },
                    ],
                )
            ],
            docs=docs,
        )
        run_ok = record(
            "main",
            self.pdf,
            [
                field(
                    "remit_to.address",
                    None,
                    None,
                    None,
                    None,
                    None,
                    status="conflict",
                    doc_id=None,
                    candidates=[
                        {
                            "raw": "rule A",
                            "page": 1,
                            "span": self.span_rule_a,
                            "bbox": None,
                            "doc_id": "main",
                        },
                        {
                            "raw": "PO-99",
                            "page": 1,
                            "span": self.span_po,
                            "bbox": None,
                            "doc_id": "po",
                        },
                    ],
                )
            ],
            docs=docs,
            prompt_version="t",
            run_id="conflict-cross-ok",
        )
        res_ok = self.score(key, run_ok)
        self.assertEqual(
            outcome(res_ok, "remit_to.address")["outcome"],
            "ok",
            outcome(res_ok, "remit_to.address"),
        )

        run_missing = record(
            "main",
            self.pdf,
            [
                field(
                    "remit_to.address",
                    None,
                    None,
                    None,
                    None,
                    None,
                    status="conflict",
                    doc_id=None,
                    candidates=[
                        {
                            "raw": "rule A",
                            "page": 1,
                            "span": self.span_rule_a,
                            "bbox": None,
                            "doc_id": "main",
                        },
                        {
                            "raw": "PO-99",
                            "page": 1,
                            "span": self.span_po,
                            "bbox": None,
                            # no doc_id on the PO candidate
                        },
                    ],
                )
            ],
            docs=docs,
            prompt_version="t",
            run_id="conflict-cross-missing-doc-id",
        )
        res_miss = self.score(key, run_missing)
        row = outcome(res_miss, "remit_to.address")
        self.assertEqual(row["outcome"], "wrong_value", row)
        self.assertIn("cross-doc candidate missing doc_id", row["why"])
        self.assertIn("1/2", row["why"])

        # Present field on the second doc, but the run omits field doc_id.
        key_present = record(
            "main",
            self.pdf,
            [
                field(
                    "po.number",
                    "PO-99",
                    "PO-99",
                    None,
                    1,
                    self.span_po,
                    doc_id="po",
                )
            ],
            docs=docs,
        )
        run_present = record(
            "main",
            self.pdf,
            [
                field(
                    "po.number",
                    "PO-99",
                    "PO-99",
                    None,
                    1,
                    self.span_po,
                    status="found",
                    # doc_id omitted on a present field in a multi-doc record
                )
            ],
            docs=docs,
            prompt_version="t",
            run_id="present-cross-missing-doc-id",
        )
        res_present = self.score(key_present, run_present)
        prow = outcome(res_present, "po.number")
        self.assertEqual(prow["outcome"], "right_value_wrong_place", prow)
        self.assertIn("field doc_id may be null only for conflict or absent", prow["why"])

    def test_hash_mismatch(self):
        key = record("main", self.pdf, self.base_key_fields())
        key["file_sha256"] = "0" * 64
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "service_term.default_months",
                    "twelve (12) months",
                    12,
                    "month",
                    1,
                    self.span_term,
                    status="found",
                )
            ],
            prompt_version="t",
            run_id="hash",
        )
        run["file_sha256"] = "0" * 64
        res = self.score(key, run)
        self.assertFalse(res["hash_ok"])
        self.assertTrue(any(not c["ok"] for c in res["hash_checks"]))
        # The right file is not used when the declared hash does not match, so
        # place cannot pass even if the normalized value is right.
        row = outcome(res, "service_term.default_months")
        self.assertEqual(row["outcome"], "right_value_wrong_place")

    def test_scan_bbox_ok_and_iou_is_diagnostic(self):
        key_box = [100, 100, 120, 110]  # 20 x 10 = 200
        # Predicted box mostly inside, but IoU against the unpadded key is low
        # (large predicted box). Place must still pass on the 50% padded rule.
        pred_box = [100, 100, 140, 130]  # 40 x 30 = 1200; intersection 200; 200/1200 < 0.5
        # Adjust: 50%+ of pred inside padded key [98,98,122,112] = 24 x 14.
        # Pred [100,100,118,108] area 18*8=144; almost entirely inside; IoU vs
        # unpadded key 20x10: inter 18*8=144, union 200+144-144=200, IoU=0.72.
        # Use a pred that has IoU < 0.5 but fraction >= 0.5:
        # pred [90, 90, 130, 130] = 40x40=1600; padded inter with [98,98,122,112]
        # is 24x14=336; 336/1600=0.21 < 0.5, would fail.
        # pred [99, 99, 130, 111] = 31 x 12 = 372; padded key [98,98,122,112];
        # inter [99,99,122,111] = 23 x 12 = 276; 276/372=0.74 >= 0.5.
        # unpadded key [100,100,120,110]; inter [100,100,120,110]=20*10=200;
        # union 372+200-200=372; IoU=200/372=0.54. Still >= 0.5.
        # pred [80, 100, 130, 110] = 50 x 10 = 500; padded inter [98,100,122,110]
        # = 24*10=240; 240/500=0.48 < 0.5 fail.
        # pred [85, 100, 125, 110] = 40 x 10 = 400; padded inter [98,100,122,110]
        # = 24*10=240; 240/400=0.60 >= 0.5.
        # unpadded inter [100,100,120,110]=20*10=200; union 400+200-200=400; IoU=0.50.
        # Need IoU clearly under 0.5: pred [70, 100, 125, 110] = 55*10=550;
        # padded inter [98,100,122,110]=24*10=240; 240/550=0.436 < 0.5 fail.
        # pred [90, 100, 124, 110] = 34*10=340; padded inter [98,100,122,110]=24*10=240;
        # 240/340=0.706; unpadded inter [100,100,120,110]=200; union 340+200-200=340; IoU=0.588.
        # pred [50, 100, 122, 110] = 72*10=720; padded inter [98,100,122,110]=24*10=240;
        # 240/720=0.333 fail.
        # The passing low-IoU window: fraction = inter_pad/pred >= 0.5, IoU = inter_key/union < 0.5.
        # inter_pad ~= 24*10=240, so pred area <= 480. inter_key=20*10=200.
        # IoU = 200 / (pred + 200 - 200) = 200/pred, so pred > 400 for IoU < 0.5.
        # And pred <= 480 for fraction >= 0.5. So pred area in (400, 480].
        # pred [90, 100, 132, 110] = 42*10=420; padded inter [98,100,122,110]=240;
        # 240/420=0.571; IoU=200/420=0.476. Yes.
        pred_box = [90, 100, 132, 110]
        key = record(
            "main",
            self.pdf,
            [
                field(
                    "scanned.amount",
                    "twelve (12) months",
                    12,
                    "month",
                    1,
                    self.span_term,
                    bbox=key_box,
                )
            ],
        )
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "scanned.amount",
                    "twelve (12) months",
                    12,
                    "month",
                    1,
                    self.span_term,
                    bbox=pred_box,
                    status="found",
                )
            ],
            prompt_version="t",
            run_id="scan-ok",
        )
        res = self.score(key, run)
        row = outcome(res, "scanned.amount")
        self.assertEqual(row["outcome"], "ok", row)
        self.assertIn("diagnostic", row)
        self.assertLess(row["diagnostic"]["iou"], 0.5)
        self.assertGreaterEqual(row["diagnostic"]["bbox_fraction_in_padded_key"], 0.5)

    def test_scan_bbox_fail(self):
        key_box = [100, 100, 120, 110]
        pred_box = [200, 200, 240, 230]  # disjoint
        key = record(
            "main",
            self.pdf,
            [
                field(
                    "scanned.amount",
                    "twelve (12) months",
                    12,
                    "month",
                    1,
                    self.span_term,
                    bbox=key_box,
                )
            ],
        )
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "scanned.amount",
                    "twelve (12) months",
                    12,
                    "month",
                    1,
                    self.span_term,
                    bbox=pred_box,
                    status="found",
                )
            ],
            prompt_version="t",
            run_id="scan-fail",
        )
        res = self.score(key, run)
        row = outcome(res, "scanned.amount")
        self.assertEqual(row["outcome"], "right_value_wrong_place")
        self.assertIn("iou", row.get("diagnostic", {}))

    def test_recon_sum_and_dates_and_gap(self):
        fields = [
            field("line_a.amount", "40.00", 40.0, "USD", 2, self.span_line_a, recon_group="totals"),
            field("line_b.amount", "60.00", 60.0, "USD", 2, self.span_line_b, recon_group="totals"),
            field("invoice.total", "100.00", 100.0, "USD", 2, self.span_total, recon_group="totals"),
            field("issue_date", "2026-01-15", "2026-01-15", None, 2, self.span_issue, recon_group="dates"),
            field("due_date", "2026-02-15", "2026-02-15", None, 2, self.span_due, recon_group="dates"),
            field(
                "service_term.default_months",
                "twelve (12) months",
                12,
                "month",
                1,
                self.span_term,
                recon_group="notice_expiry",
            ),
        ]
        run_fields = []
        for f in fields:
            g = dict(f)
            g["status"] = "found"
            run_fields.append(g)
        # Break the total in a second run.
        key = record("main", self.pdf, fields)
        run_ok = record("main", self.pdf, run_fields, prompt_version="t", run_id="recon-ok")
        res = self.score(key, run_ok)
        self.assertTrue(res["recon_groups"]["totals"]["pass"], res["recon_groups"]["totals"])
        self.assertTrue(res["recon_groups"]["dates"]["pass"], res["recon_groups"]["dates"])
        self.assertIsNone(res["recon_groups"]["notice_expiry"]["pass"])
        self.assertTrue(res["recon_groups"]["notice_expiry"]["gap"])
        self.assertTrue(any("notice_expiry" in g for g in res["schema_gaps"]))

        broken = [dict(f) for f in run_fields]
        for f in broken:
            if f["name"] == "invoice.total":
                f["normalized"] = {"value": 99.0, "unit": "USD"}
        run_bad = record("main", self.pdf, broken, prompt_version="t", run_id="recon-bad")
        res_bad = self.score(key, run_bad)
        # Value of the total is wrong, and the group fails as a whole.
        self.assertEqual(outcome(res_bad, "invoice.total")["outcome"], "wrong_value")
        self.assertFalse(res_bad["recon_groups"]["totals"]["pass"])
        self.assertTrue(outcome(res_bad, "line_a.amount").get("recon_group_failed"))
        # Field outcome for a correct member is not rewritten by the group failure.
        self.assertEqual(outcome(res_bad, "line_a.amount")["outcome"], "ok")

    def test_confidence_never_changes_outcome(self):
        key = record("main", self.pdf, self.base_key_fields())
        run = record(
            "main",
            self.pdf,
            [
                field(
                    "service_term.default_months",
                    "twelve (12) months",
                    99,
                    "month",
                    1,
                    self.span_term,
                    status="found",
                    confidence=0.99,
                )
            ],
            prompt_version="t",
            run_id="conf",
        )
        res = self.score(key, run)

        row = outcome(res, "service_term.default_months")
        self.assertEqual(row["outcome"], "wrong_value")
        self.assertEqual(row.get("confidence"), 0.99)

    def _term_field(self, **kw):
        f = field(
            "service_term.default_months",
            "twelve (12) months",
            12,
            "month",
            1,
            self.span_term,
            status="found",
        )
        f.update(kw)
        return f

    def test_duplicate_copies_never_collapsed(self):
        """v0.7: every copy is scored; ok only if all pass; always route; report duplicate_count."""
        key = record("main", self.pdf, self.base_key_fields())

        # Both copies match value and place → ok, but still routed.
        run_ok = record(
            "main",
            self.pdf,
            [self._term_field(), self._term_field()],
            prompt_version="t",
            run_id="dup-ok",
        )
        res = self.score(key, run_ok)
        row = outcome(res, "service_term.default_months")
        self.assertEqual(row["outcome"], "ok", row)
        self.assertEqual(row["duplicate_count"], 2)
        self.assertTrue(row["route_to_person"])
        self.assertEqual(len(row["copy_outcomes"]), 2)
        # One field row, not two collapsed or two separate extras.
        self.assertEqual(sum(1 for r in res["fields"] if r["name"] == "service_term.default_months"), 1)

        # All values match, one place is wrong → right_value_wrong_place.
        bad_place = self._term_field()
        bad_place["page"] = 2
        bad_place["span"] = [0, 10]
        run_place = record(
            "main",
            self.pdf,
            [self._term_field(), bad_place],
            prompt_version="t",
            run_id="dup-place",
        )
        res = self.score(key, run_place)
        row = outcome(res, "service_term.default_months")
        self.assertEqual(row["outcome"], "right_value_wrong_place", row)
        self.assertEqual(row["duplicate_count"], 2)
        self.assertTrue(row["route_to_person"])

        # One copy has the wrong value → wrong_value.
        wrong = self._term_field()
        wrong["normalized"] = {"value": 24, "unit": "month"}
        run_val = record(
            "main",
            self.pdf,
            [self._term_field(), wrong],
            prompt_version="t",
            run_id="dup-val",
        )
        res = self.score(key, run_val)
        row = outcome(res, "service_term.default_months")
        self.assertEqual(row["outcome"], "wrong_value", row)
        self.assertEqual(row["duplicate_count"], 2)

        # expect=conflict with N 'found' copies (no conflict status) → wrong_value.
        key_c = record(
            "main",
            self.pdf,
            [
                field(
                    "start_date.rule",
                    None,
                    None,
                    None,
                    None,
                    None,
                    expect="conflict",
                    candidates=[
                        {"raw": "rule A", "page": 1, "span": self.span_rule_a, "bbox": None},
                        {
                            "raw": "start is first use or the 180th day",
                            "page": 2,
                            "span": self.span_rule_b,
                            "bbox": None,
                        },
                    ],
                )
            ],
        )
        found = field(
            "start_date.rule",
            "rule A",
            "rule A",
            None,
            1,
            self.span_rule_a,
            status="found",
        )
        run_c = record(
            "main",
            self.pdf,
            [found, dict(found), dict(found)],
            prompt_version="t",
            run_id="dup-conflict-found",
        )
        res = self.score(key_c, run_c)
        row = outcome(res, "start_date.rule")
        self.assertEqual(row["outcome"], "wrong_value", row)
        self.assertEqual(row["duplicate_count"], 3)
        self.assertTrue(row["route_to_person"])
        self.assertIn("found", row["why"])


if __name__ == "__main__":
    unittest.main()
