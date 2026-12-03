#!/usr/bin/env python3
"""Turn a PDF into the page-marked text the prompts expect.

usage:
  python3 pages.py DOC.pdf                 -> "=== PAGE n ===" blocks (one document)
  python3 pages.py DOC.pdf --doc-id my-doc -> "=== DOC my-doc PAGE n ===" blocks (two-document prompts)

Uses `pdftotext -layout` and splits on form feed, so page n is the nth chunk.
That is the same text layer the answer keys were built against.
"""
import argparse, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("pdf")
ap.add_argument("--doc-id")
a = ap.parse_args()
text = subprocess.run(["pdftotext", "-layout", a.pdf, "-"], check=True,
                      capture_output=True, text=True).stdout
pages = text.split("\f")
if pages and not pages[-1].strip():
    pages = pages[:-1]
for n, p in enumerate(pages, 1):
    tag = f"=== DOC {a.doc_id} PAGE {n} ===" if a.doc_id else f"=== PAGE {n} ==="
    sys.stdout.write(tag + "\n" + p.rstrip() + "\n\n")
