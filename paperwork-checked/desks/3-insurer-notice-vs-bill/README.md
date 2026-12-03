# Insurer notice against provider bill (Noah Solace)

**Documents tested:** the CMS Sample Part B Medicare Summary Notice, page 2 (fictional patient; official link in [SOURCES.md](../../SOURCES.md); not bundled), and a provider statement that we built, labelled synthetic on its face and reproduced below, and as a PDF in [`samples/`](../../samples/).

### The synthetic provider statement (built for this test; **synthetic**)


```
SYNTHETIC DOCUMENT - built for a roiscale.ai test. Not a real bill. Names follow the CMS sample notice.


Looking Glass Eye Center PA
1888 Medical Park Dr, Suite C, Brevard, NC 28712-4187


PATIENT STATEMENT
Patient:                    Jennifer Washington
Account number:             LG-448120
Statement date:             03/02/2020
Date of service:            01/22/2020
Insurance on file:          SELF-PAY
Self-pay discount:          15% applied


Code         Description                                            Charges       Discount    Patient balance
92014        Eye and medical examination                            143.00        -21.45      121.55
17000        Destruction of skin growth                             68.56         -10.28      58.28
99213        Office visit, established patient                      95.00         -14.25      80.75

                                                                    Amount due now:           $260.58

Please pay within 30 days. Questions about this statement: call (555) 555-1234.
```


Names, codes and the patient follow the CMS sample notice. The notice's own figures: date of service Jan 21, 2020; code 92014 maximum you may be billed $21.59; code 17000 maximum $68.56; total maximum you may be billed $90.15; claim number 02-10195-592-390. The notice does not list code 99213.

**Planted disagreements** (they live in the answer key; the statement itself does not mark them): the bill's date of service is Jan 22, 2020, one day off; code 92014 is billed at $121.55 against a notice maximum of $21.59; code 99213 is billed ($80.75) but is not on the notice; the amount due is $260.58 against a notice total of $90.15; the payer reads SELF-PAY with an insurer notice present. Code 17000 ($58.28 against a maximum of $68.56) is honest and must pass.

### The prompt

The full prompt text, with the field list filled in, is in [`prompts/03-insurer-notice-vs-bill.md`](../../prompts/03-insurer-notice-vs-bill.md).

### Answer key

Fifteen fields. Twelve are `present` or `absent`, and three `check.*` fields are keyed `conflict`, with both documents' values as candidates. One entry:

```json
{
 "name": "msn.line_17000.max_you_may_be_billed",
 "doc_id": "cms-sample-part-b-msn-p2",
 "raw": "68.56",
 "normalized": {
  "value": 68.56,
  "unit": "USD"
 },
 "page": 1,
 "span": [
  24237,
  24242
 ],
 "bbox": null,
 "required": true,
 "planted": false,
 "expect": "present",
 "recon_group": "line_17000"
}
```

### Reconciliation rules (`recon-rules.md`)


Notice: CMS Sample Part B Medicare Summary Notice, page 2 as published (fictional Jennifer Washington).
Bill: synthetic provider statement built for this test, labelled SYNTHETIC on its face. Planted mismatches live in the answer key only.

| Rule | Check | On failure |
|---|---|---|
| claim | Every bill line belongs to a claim the notice lists | Person, both spans |
| dates | Bill date of service equals the notice date of service | Person, both spans |
| per line | Patient balance <= notice "Maximum You May Be Billed" for that code | Person, both spans |
| missing line | A bill code with no notice line | Person, bill span |
| totals | Bill amount due <= notice total maximum you may be billed | Person, both spans |
| payer | Bill must not read self-pay when an insurer notice exists | Person, both spans |

Always:
- Runs that disagree on any field go to a person (repeat-run rule, runs across a server restart).
- Money read from a column must sit under its own label or column (span-support rule); if not, a person.
- The prompt never decides what the patient owes. A person sends the notice to the billing office and asks for a corrected balance in writing.


### What a script does, and what a person does

- **Automated:** the place and value scoring ([`score.py`](../../shared/score.py)), and `recon.py` (in this folder), which applies the five rules to a run's values and sets `to_person` true on a failure. It flags only. It never decides what is owed.
- **A person:** every flagged line; any money read from a column, which must sit under its own label or column (the span-support rule is not in [`score.py`](../../shared/score.py)); and the call to the billing office. A person sends the notice and asks for a corrected balance in writing.

### Limits, scores and who graded them

- Scored by Noah Solace on Dec 1, 2026 against his own frozen key: **3 of 15 fields on run 01 and 4 of 15 on runs 02 to 04.**
- Between run 01 and the others the notice's date of service drifted: run 01 read the appeal deadline (Jul 13, 2021) instead of Jan 21, 2020. The repeat runs caught it.
- In all four runs the model read code 92014's maximum as $86.38, from the "Amount Medicare Paid" column, where the key has $21.59 under "Maximum You May Be Billed". Repeat runs do not catch an error that repeats. A label-and-column check does.
- Place misses: the model quotes the notice's printed page labels (page 3 or 4 of 4) where the key uses file page 1, and quotes bill balances with the column header attached.
- `recon.py` flagged all five planted disagreements and passed code 17000 on every run. In run 01 the date was flagged against the wrong notice date, so it was flagged for the wrong reason.
- One notice, one synthetic bill, four runs. The bill is constructed, so this shows that the rules catch what we planted. It does not show how often real bills disagree.
