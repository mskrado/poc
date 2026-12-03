# Paperwork, Checked

> **Let a model read the paperwork. Then make it prove every field** before anyone pays, ships or files.

A model that reads a contract, a bill of lading, an insurer notice, an invoice or a spec sheet gives you a tidy answer. Sometimes a confident wrong one. This pack is the check that sits between that answer and the payment, the shipment or the listing: **five tested prompts, one shared check layer, the scripts, and honest limits.**

Companion to the members-only **Paperwork, Checked** toolkit on roiscale.ai. The prompts live here so you can read, copy and edit them.

---

## Who it's for

Finance, operations, claims and catalog teams who already handle these documents, and the one person who has to sign off on them.

## The idea in 30 seconds

1. The model must **quote the page it read**, and say so when the document doesn't state a value or states two.
2. A script **checks the quote exists on that page**, and that the sums and dates agree.
3. Anything that fails, drifts between runs, or touches a bank detail goes to **a person**.
4. A confidence score only *routes* a field. It never verifies one.

## What's in the box

| Folder / file | What it is |
|---|---|
| [`prompts/`](prompts/) | **The five prompts**, one file each. Edit these. |
| [`shared/check-layer.md`](shared/check-layer.md) | The three checks and what the person sees |
| [`shared/answer-key-format.md`](shared/answer-key-format.md) | How to write an answer key, with real examples |
| [`shared/score.py`](shared/score.py), [`answer-key.schema.json`](shared/answer-key.schema.json), [`test_score.py`](shared/test_score.py) | The scorer, its schema and its 22 tests |
| [`shared/pages.py`](shared/pages.py) | Turns a PDF into the page-marked text the prompts expect |
| [`shared/requirements.txt`](shared/requirements.txt) | Pinned Python packages |
| [`desks/`](desks/) | Per document type: answer key, reconciliation rules, what a script does vs. what a person does, scores |
| [`samples/`](samples/) | The **synthetic** documents we built, each marked SYNTHETIC with planted values labelled |
| [`examples/`](examples/) | A real run record you can score and reconcile without running a model |
| [`SOURCES.md`](SOURCES.md) | The public documents we tested: named, dated, linked to their official pages |
| [`LIMITS.md`](LIMITS.md) | **Read this.** Every limit of the test. |

The five prompts:

| # | Document | Prompt | Desk folder |
|---|---|---|---|
| 1 | Vendor terms into dated obligations | [`01-vendor-terms.md`](prompts/01-vendor-terms.md) | [`desks/1-vendor-terms`](desks/1-vendor-terms/) |
| 2 | Bill of lading | [`02-bill-of-lading.md`](prompts/02-bill-of-lading.md) | [`desks/2-bills-of-lading`](desks/2-bills-of-lading/) |
| 3 | Insurer notice against provider bill | [`03-insurer-notice-vs-bill.md`](prompts/03-insurer-notice-vs-bill.md) | [`desks/3-insurer-notice-vs-bill`](desks/3-insurer-notice-vs-bill/) |
| 4 | Invoice against agreement or purchase order | [`04-invoice-vs-agreement.md`](prompts/04-invoice-vs-agreement.md) | [`desks/4-invoice-vs-agreement`](desks/4-invoice-vs-agreement/) |
| 5 | Supplier spec sheet into listing fields | [`05-spec-sheet.md`](prompts/05-spec-sheet.md) | [`desks/5-spec-sheets`](desks/5-spec-sheets/) |

---

## What you need

- A computer with **Python 3.13** (what we tested on) and **`pdftotext`** from poppler (we used 25.03.0).
- **A small language model you can run on your own machine.** We tested a model of about 4 billion parameters, 4-bit quantised, on CPU. Settings: temperature 0, seed 42, top_k 1, 32,768-token context, JSON output mode, reasoning mode off. Any local runner that lets you set these will do.
- Your document as a PDF, from its owner's own page.

## Get started in 7 steps

### Step 1. Get the files

```bash
git clone https://github.com/mskrado/poc.git
cd poc/paperwork-checked
python3 -m venv .venv && . .venv/bin/activate
pip install -r shared/requirements.txt
```

Check the scorer works: `pip install pytest && pytest -q shared/test_score.py` (22 tests should pass).

### Step 2. Pick your prompt

Open the file in [`prompts/`](prompts/) that matches your document. Each has a **System** part and a **User** part with a numbered field list.

Swap the field list for your own fields if you like. **Keep the wording that forces three things: a quote, a page and a status** (`found`, `not_in_document` or `conflict`). That wording is the whole trick.

### Step 3. Turn your PDF into pages the prompt can read

```bash
python3 shared/pages.py my-document.pdf > my-document.pages.txt
```

For the two-document prompts (invoice against agreement, insurer notice against bill), add `--doc-id some-name` for each file and put both outputs one after the other. The result replaces `{DOCUMENT}` in the prompt.

### Step 4. Run it, twice

Run the prompt on your model with the settings above. Then **restart your model server and run it again.** In our tests, identical requests with a restart in between did not always return identical output.

> **Any field on which the two runs disagree goes to a person**, whatever each run scored.

### Step 5. Write your answer key (once, by hand)

An answer key says what the document *really* states, and where. Build it by hand, **freeze it before the first scored run**, and write down who graded it. The format, with three real entries, is in [`shared/answer-key-format.md`](shared/answer-key-format.md); full keys for our test documents are in each desk folder. A key is tied to the exact bytes of one file (its SHA-256), so a different version of the document needs its own key.

### Step 6. Run the checks

```bash
# score a run record against the key (needs the exact PDF the key was built on in --pdf-dir)
python3 shared/score.py --key YOUR-KEY.json --run YOUR-RUN-RECORD.json --pdf-dir ./pdfs --out results.json
```

Each field comes back as `ok`, `wrong_value`, `missing`, `extra` or `right_value_wrong_place`. Then run the desk's reconciliation script if there is one ([`recon.py`](desks/3-insurer-notice-vs-bill/recon.py) for insurer notice vs bill, [`desk_recon.py`](desks/4-invoice-vs-agreement/desk_recon.py) for invoice vs agreement). The other desks' reconciliation rules are written down in their folders for a person to apply.

### Step 7. A person decides

Read what's flagged. For each flagged field, look at the page with the quote highlighted, the value, and the one-line reason. Then **accept**, **correct** (cite a new quote) or mark it **not in the document**.

Two things are always a person's job:

- **Span and label checks.** Does the quote sit under the field's *own* label or column, and does it state the value? No script here checks that.
- **A bank, remit-to or payee change.** Confirm it with the supplier on a contact **already in your supplier record, never one printed on the document under review.** Log who confirmed, how and when. Nothing is paid until the queue is empty.

---

## Try it without a model: a worked example

[`examples/noah-eob-run-01.record.json`](examples/noah-eob-run-01.record.json) is a real run record: a model read a public sample Medicare notice and our **synthetic** provider statement ([`samples/synthetic-provider-statement-washington.pdf`](samples/synthetic-provider-statement-washington.pdf), marked SYNTHETIC on its face). The bill has disagreements planted in it. Run the reconciliation script on that record:

```bash
python3 desks/3-insurer-notice-vs-bill/recon.py examples/noah-eob-run-01.record.json
```

You get one line per rule. What it printed for us:

| Rule | Goes to a person? | Detail |
|---|---|---|
| dates | **yes** | bill 2020-01-22 vs notice 2021-07-13 |
| line 92014 | **yes** | bill 121.55 vs notice max 86.38 |
| line 17000 | no | bill 58.28 vs notice max 68.56 |
| line 99213 | **yes** | bill 80.75, no notice line |
| totals | **yes** | due 260.58 vs notice max 90.15 |
| payer | **yes** | bill payer self-pay with an insurer notice present |

Now read it like the person at the desk would. The script flagged the date, but the model had read the notice's *appeal deadline* instead of its date of service, so it was flagged for the wrong reason. Line 92014's "86.38" came from the *Amount Medicare Paid* column, not *Maximum You May Be Billed*. The script flags; **a person checks the page and the column.** That is the point of the pack. [`desks/3-insurer-notice-vs-bill/README.md`](desks/3-insurer-notice-vs-bill/README.md) has the whole story.

Scoring this record against Noah's key gave 3 of 15 fields `ok` on this run. To reproduce that exactly you need the exact bytes of the notice page we tested (`SHA-256 34079e2b…`, a page-2 cut of the CMS sample). Your own cut of the same PDF will have a different hash, so the scorer will tell you the file doesn't match. That's the scorer working as intended.

---

## What we don't claim

Short version (the full list is in [`LIMITS.md`](LIMITS.md)):

- Zara's spec-sheet check covers **only the Vari 54x26 column**.
- Av's **GMU pair is keyed but was never run**.
- Rex's **support check is not automated**; span and label checks are **a person's job**.
- All scores are **self-graded** on one or two documents per desk. They show where each prompt slipped; they are **not accuracy figures**.
- Public documents are **named, dated and linked, not bundled**. The only files that ship here are our synthetic ones.
- This pack does not include the harness that turns raw model output into a run record (it was written around one local model runner). Build the record in the shape of [`examples/`](examples/), validated by [`shared/answer-key.schema.json`](shared/answer-key.schema.json).

## Editing the prompts later

Each prompt is a plain Markdown file. Change the wording or the field list, bump the version name in its heading (for example `-v2`), re-run twice, and re-score against a key you froze beforehand. Don't rescore an old key against a new prompt's fields without saying so.
