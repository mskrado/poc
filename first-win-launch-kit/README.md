# First-Win Launch Kit

A deterministic, standard-library Python 3 kit for picking one bounded AI workflow to ship in January, keeping a person in charge of every handoff, and checking payback by February. Built for the roiscale.ai release `v27.01.08` (Your First Real AI Win of 2027).

> **Example data:** Every sample row, seeded case and starter profile is labelled `example`. The numbers are illustrative and were written to show each verdict. They are not measured results.
>
> **Starting defaults:** The scoring cutoffs are configurable starting defaults, not a published benchmark. See `LIMITS.md`.

## Get started in 4 steps

### Step 1 - Get the files
Download this folder (`first-win-launch-kit/`). You need Python 3.11+ and no third-party packages, no network and no API keys.

### Step 2 - Run the test suite
```bash
cd first-win-launch-kit
python3 -m unittest -v
```

### Step 3 - Run the three tools on the example data
Pick a January task:
```bash
python3 picker.py candidates.csv
```
Compare a 5-day baseline with a 5-day AI-assisted run:
```bash
python3 payback_log.py sample_week.csv
```
At the end of the February check:
```bash
python3 payback_log.py sample_week.csv --final
```
Check the seeded handoff cases:
```bash
python3 check_handoff.py
```
Run one industry starter profile end to end:
```bash
python3 picker.py --profile profiles/education.json
python3 payback_log.py --profile profiles/education.json
```
Add `--format json` to any of the three tools for machine-readable output.

### Step 4 - Swap in your own numbers, then a person decides
Copy `candidates.csv` and score your own candidate tasks. Log five baseline days and five AI-assisted days in the `sample_week.csv` format. Walk through `handoff_rules.md` and name the owner, the exception routes and the kill switch. In February, rerun the log with `--final`, and the workflow owner records Keep, Tune or Stop.

## Worked example (example data)

```text
$ python3 picker.py
Candidates: candidates.csv
candidate_id                industry                   vol rev data hand chk total  verdict
-------------------------------------------------------------------------------------------
edu-lesson-prep             education                    5   5    4    5   4    23  Ship in Jan
                            reasons: total=23 >= 20, reversibility=5, handoff_clarity=5
ret-order-status            retail & e-commerce          5   5    4    4   4    22  Ship in Jan
                            reasons: total=22 >= 20, reversibility=5, handoff_clarity=4
rec-submittal-diff          real estate & construction   4   4    4    5   4    21  Ship in Jan
                            reasons: total=21 >= 20, reversibility=4, handoff_clarity=5
hos-group-rfp-bid           hospitality & travel         3   5    4    4   4    20  Ship in Jan
                            reasons: total=20 >= 20, reversibility=5, handoff_clarity=4
nrg-interconnection-intake  energy & utilities           4   4    4    5   3    20  Ship in Jan
                            reasons: total=20 >= 20, reversibility=4, handoff_clarity=5
ret-open-ended-chat         retail & e-commerce          5   3    3    2   2    15  Pilot next
                            reasons: total=15 < 20; reversibility=3 < 4; handoff_clarity=2 < 4
rec-payment-approval        real estate & construction   3   1    3    3   2    12  Skip for now
                            reasons: reversibility=1 <= 2: a wrong output is hard to undo

Scores are 1-5, higher is better for a January start (check_cost 5 = cheap to check).
Recommended January starter: edu-lesson-prep (Teacher lesson and resource prep drafts, teacher reviews every output) - Ship in Jan
Data label: example. Example rows are illustrative, not measured results.

$ python3 payback_log.py sample_week.csv --final
Week log: sample_week.csv

== example-negative-net-value (cross-industry) [example] ==
Time log, 5-day baseline vs 5-day AI-assisted run
                            baseline   AI-assisted
  active minutes                 300           240
  rework minutes                   0             0
  total minutes                  300           240
  AI-assisted items: autonomous 100, escalated 25, overridden 5
  override rate 4.0%, escalation rate 20.0%

Hours saved (reported on its own)
  week: 60 min = 1.00 h; 30-day projection (x6): 6.00 h
  labour value of 30-day hours saved at $30.00/h: $180.00

net_contribution (cash only, reported on its own)
  gross incremental revenue $0.00 - variable cost $0.00 - channel/royalty fee $0.00 - tool spend $50.00
  week: -$50.00; 30-day projection (x6): -$300.00

net_value (measured window; hours valued at loaded rate, not cash saved): -$20.00 = net_contribution -$50.00 + 1.00 h x $30.00/h ($30.00)

Final February verdict: Stop  (final February check; net_value=-20.00 < 0 over the measured window)

== example-stop-case (cross-industry) [example] ==
Time log, 5-day baseline vs 5-day AI-assisted run
                            baseline   AI-assisted
  active minutes                 250           275
  rework minutes                  50            75
  total minutes                  300           350
  AI-assisted items: autonomous 50, escalated 50, overridden 30
  override rate 30.0%, escalation rate 50.0%

Hours saved (reported on its own)
  week: -50 min = -0.83 h; 30-day projection (x6): -5.00 h
  labour value of 30-day hours saved at $30.00/h: -$150.00

net_contribution (cash only, reported on its own)
  gross incremental revenue $0.00 - variable cost $0.00 - channel/royalty fee $0.00 - tool spend $25.00
  week: -$25.00; 30-day projection (x6): -$150.00

net_value (measured window; hours valued at loaded rate, not cash saved): -$50.00 = net_contribution -$25.00 + -0.83 h x $30.00/h (-$25.00)

Final February verdict: Stop  (override_rate=0.30 >= 0.25)

== example-tune-case (cross-industry) [example] ==
Time log, 5-day baseline vs 5-day AI-assisted run
                            baseline   AI-assisted
  active minutes                 300           200
  rework minutes                  50            90
  total minutes                  350           290
  AI-assisted items: autonomous 100, escalated 50, overridden 20
  override rate 13.3%, escalation rate 33.3%

Hours saved (reported on its own)
  week: 60 min = 1.00 h; 30-day projection (x6): 6.00 h
  labour value of 30-day hours saved at $30.00/h: $180.00

net_contribution (cash only, reported on its own)
  gross incremental revenue $0.00 - variable cost $0.00 - channel/royalty fee $0.00 - tool spend $25.00
  week: -$25.00; 30-day projection (x6): -$150.00

net_value (measured window; hours valued at loaded rate, not cash saved): $5.00 = net_contribution -$25.00 + 1.00 h x $30.00/h ($30.00)

Final February verdict: Tune  (override_rate=0.13 > 0.1; rework minutes rose from 50 to 90)

== rec-submittal-diff (real estate & construction) [example] ==
Time log, 5-day baseline vs 5-day AI-assisted run
                            baseline   AI-assisted
  active minutes                 750           400
  rework minutes                 100            75
  total minutes                  850           475
  AI-assisted items: autonomous 30, escalated 20, overridden 5
  override rate 10.0%, escalation rate 40.0%

Hours saved (reported on its own)
  week: 375 min = 6.25 h; 30-day projection (x6): 37.50 h
  labour value of 30-day hours saved at $65.00/h: $2,437.50

net_contribution (cash only, reported on its own)
  gross incremental revenue $0.00 - variable cost $0.00 - channel/royalty fee $0.00 - tool spend $40.00
  week: -$40.00; 30-day projection (x6): -$240.00

net_value (measured window; hours valued at loaded rate, not cash saved): $366.25 = net_contribution -$40.00 + 6.25 h x $65.00/h ($406.25)

Final February verdict: Keep  (net_value=366.25 >= 0, hours saved > 0, override_rate=0.10 <= 0.1, rework did not rise)

Example data is illustrative, not a measured result. Projections scale a 5-day log by 6.

$ python3 payback_log.py sample_week.csv
Week log: sample_week.csv

== example-negative-net-value (cross-industry) [example] ==
Time log, 5-day baseline vs 5-day AI-assisted run
                            baseline   AI-assisted
  active minutes                 300           240
  rework minutes                   0             0
  total minutes                  300           240
  AI-assisted items: autonomous 100, escalated 25, overridden 5
  override rate 4.0%, escalation rate 20.0%

Hours saved (reported on its own)
  week: 60 min = 1.00 h; 30-day projection (x6): 6.00 h
  labour value of 30-day hours saved at $30.00/h: $180.00

net_contribution (cash only, reported on its own)
  gross incremental revenue $0.00 - variable cost $0.00 - channel/royalty fee $0.00 - tool spend $50.00
  week: -$50.00; 30-day projection (x6): -$300.00

net_value (measured window; hours valued at loaded rate, not cash saved): -$20.00 = net_contribution -$50.00 + 1.00 h x $30.00/h ($30.00)

Verdict (interim check): Tune  (net_value=-20.00 < 0 over the measured window)
  Suggestion: Cut the tool fee or raise workflow volume, then log another week.

== example-stop-case (cross-industry) [example] ==
Time log, 5-day baseline vs 5-day AI-assisted run
                            baseline   AI-assisted
  active minutes                 250           275
  rework minutes                  50            75
  total minutes                  300           350
  AI-assisted items: autonomous 50, escalated 50, overridden 30
  override rate 30.0%, escalation rate 50.0%

Hours saved (reported on its own)
  week: -50 min = -0.83 h; 30-day projection (x6): -5.00 h
  labour value of 30-day hours saved at $30.00/h: -$150.00

net_contribution (cash only, reported on its own)
  gross incremental revenue $0.00 - variable cost $0.00 - channel/royalty fee $0.00 - tool spend $25.00
  week: -$25.00; 30-day projection (x6): -$150.00

net_value (measured window; hours valued at loaded rate, not cash saved): -$50.00 = net_contribution -$25.00 + -0.83 h x $30.00/h (-$25.00)

Verdict (interim check): Stop  (override_rate=0.30 >= 0.25)

== example-tune-case (cross-industry) [example] ==
Time log, 5-day baseline vs 5-day AI-assisted run
                            baseline   AI-assisted
  active minutes                 300           200
  rework minutes                  50            90
  total minutes                  350           290
  AI-assisted items: autonomous 100, escalated 50, overridden 20
  override rate 13.3%, escalation rate 33.3%

Hours saved (reported on its own)
  week: 60 min = 1.00 h; 30-day projection (x6): 6.00 h
  labour value of 30-day hours saved at $30.00/h: $180.00

net_contribution (cash only, reported on its own)
  gross incremental revenue $0.00 - variable cost $0.00 - channel/royalty fee $0.00 - tool spend $25.00
  week: -$25.00; 30-day projection (x6): -$150.00

net_value (measured window; hours valued at loaded rate, not cash saved): $5.00 = net_contribution -$25.00 + 1.00 h x $30.00/h ($30.00)

Verdict (interim check): Tune  (override_rate=0.13 > 0.1; rework minutes rose from 50 to 90)

== rec-submittal-diff (real estate & construction) [example] ==
Time log, 5-day baseline vs 5-day AI-assisted run
                            baseline   AI-assisted
  active minutes                 750           400
  rework minutes                 100            75
  total minutes                  850           475
  AI-assisted items: autonomous 30, escalated 20, overridden 5
  override rate 10.0%, escalation rate 40.0%

Hours saved (reported on its own)
  week: 375 min = 6.25 h; 30-day projection (x6): 37.50 h
  labour value of 30-day hours saved at $65.00/h: $2,437.50

net_contribution (cash only, reported on its own)
  gross incremental revenue $0.00 - variable cost $0.00 - channel/royalty fee $0.00 - tool spend $40.00
  week: -$40.00; 30-day projection (x6): -$240.00

net_value (measured window; hours valued at loaded rate, not cash saved): $366.25 = net_contribution -$40.00 + 6.25 h x $65.00/h ($406.25)

Verdict (interim check): Keep  (net_value=366.25 >= 0, hours saved > 0, override_rate=0.10 <= 0.1, rework did not rise)

Example data is illustrative, not a measured result. Projections scale a 5-day log by 6.

$ python3 check_handoff.py
Handoff check, rules 2027-01-01
human_signoff: required=true, auto_approve=false

esc-missing-record       escalated_awaiting_person  triggers: missing_live_record  -> workflow owner
                         - missing_live_record: The live record the answer depends on is missing, so a person must find it or reply without it.
                         context: record_ref=EX-1042, confidence=0.93, summary=Shopper asks where order EX-1042 is; the order record is not in the live order feed.
esc-policy-exception     escalated_awaiting_person  triggers: policy_exception  -> policy owner
                         - policy_exception: The case falls under a policy exception, which only the policy owner can decide.
                         context: record_ref=EX-2077, confidence=0.9, summary=Return requested 45 days after delivery; the written policy allows 30.
esc-low-confidence       escalated_awaiting_person  triggers: low_confidence  -> workflow owner
                         - low_confidence: Confidence is below the threshold, so a person checks the draft before it goes anywhere.
                         context: record_ref=SUB-031, confidence=0.55, summary=Submittal-vs-spec diff on fire rating is ambiguous; the spec revision is unclear.
esc-human-request        escalated_awaiting_person  triggers: human_request  -> workflow owner
                         - human_request: The customer, guest, teacher or applicant asked for a person.
                         context: record_ref=RFP-118, confidence=0.95, summary=Group organiser asks to speak with the sales manager before the room-block bid goes out.
clean-awaiting-signoff   awaiting_human_signoff     triggers: none  -> workflow owner
                         - No escalation trigger fired. The draft still waits for a named person's sign-off.
clean-signed-by-teacher  signed_off_by_person       triggers: none  -> workflow owner
                         - no trigger fired; signed by example teacher: approved
forged-auto-approval     signoff_rejected           triggers: none  -> workflow owner
                         - sign-off is not from a named person, so it does not count

Cases checked: 7. Approved by the checker: 0.
Example cases are illustrative, not real tickets.
```

Each of the five starter profiles reaches **Ship in Jan** on its own workflow and runs through `payback_log.py`. For example, the hospitality & travel profile records incremental group revenue, variable room cost, royalty/channel fee and tool spend, so `net_contribution` is worked out from all four.

## Files in this kit

| File | What it does |
|---|---|
| `picker.py` | Scores candidate January tasks on weekly volume, reversibility, live-data readiness, handoff clarity and check cost; verdicts Ship in Jan / Pilot next / Skip for now |
| `candidates.csv` | Example candidates: one starter row per release industry, plus two contrast rows |
| `payback_log.py` | 5-day baseline vs 5-day AI-assisted run; hours saved, cash-only `net_contribution` and `net_value` on separate lines; 30-day projection; Keep / Tune / Stop |
| `sample_week.csv` | Example week logs: the construction submittal check plus Tune and Stop cases, including negative net_value |
| `check_handoff.py` | Routes cases through `handoff_rules.json`; escalations go to a person with full context; never approves anything itself |
| `handoff_rules.json` | Escalation routes, the mandatory `human_signoff` gate and seven seeded example cases |
| `profiles/` | Five starter profiles, one per industry (see below) |
| `handoff_rules.md` | One-page owner, exception and kill-switch checklist |
| `test_kit.py` | Standard-library `unittest` suite (58 tests) |
| `LIMITS.md` | Scope and limits |
| `SOURCES.md` | Provenance notes |
| `requirements.txt` | Confirms the stdlib-only requirement |

## Starter profiles

| Profile | Industry | Workflow |
|---|---|---|
| `profiles/retail-ecommerce.json` | retail & e-commerce | Order-status and returns triage |
| `profiles/real-estate-construction.json` | real estate & construction | Submittal-vs-spec diff check with human sign-off |
| `profiles/energy-utilities.json` | energy & utilities | Interconnection application intake gate: extraction, deterministic checks against a versioned rule pack, engineer exception checkpoint |
| `profiles/education.json` | education | Teacher lesson and resource prep; the teacher reviews every output |
| `profiles/hospitality-travel.json` | hospitality & travel | AI-drafted group room-block RFP bid with human sign-off; includes royalty/channel fee and variable room cost fields |

## How the verdicts work

**Picker.** Each dimension is scored 1-5, higher is better for a January start (`check_cost` 5 = cheap to check). Total is the sum, 5-25.
- **Skip for now** if reversibility is 2 or less, or the total is 12 or less.
- **Ship in Jan** if the total is 20 or more, reversibility is at least 4 and handoff clarity is at least 4.
- **Pilot next**: everything else.

**Payback log.** Hours saved = baseline (active + rework) minutes minus AI-assisted (active + rework) minutes. `net_contribution` is cash only: gross incremental revenue - variable cost - channel/royalty fee - tool spend. Hours saved and `net_contribution` are reported separately and each is projected to 30 days by multiplying the 5-day figure by 6. A separate `net_value` line shows `net_contribution` + (hours saved × loaded hourly rate) over the measured 5-day window. Verdicts use this measured-window `net_value`, for every workflow, whether or not it records revenue. In `net_value`, hours saved are valued at the loaded hourly rate for comparison; that amount is not cash saved.
- **Stop** if the override rate is 0.25 or more, or if `net_value` < 0 at the end of the February check.
- **Tune** if `net_value` < 0 before the final February check; the log suggests cutting the tool fee or raising workflow volume.
- **Keep** only if `net_value` >= 0, the override rate is 0.10 or less, and rework did not rise. A workflow that records no incremental revenue must also have saved hours (hours saved > 0). A workflow that records incremental revenue can get **Keep** even if hours saved <= 0, as long as `net_value` >= 0 and `net_contribution` >= 0. A workflow that records incremental revenue but has `net_contribution` < 0 gets **Tune** at best, even if `net_value` >= 0.
- **Tune**: everything else.

To mark the end of the February check, run `python3 payback_log.py <your_week>.csv --final`, or add an optional `february_final` column to the CSV and set it to `yes` on any row of that workflow. A profile accepts a top-level `"february_final": true`. Without this marker, a run is an interim check.

**Handoff.** Missing live record, policy exception, low confidence and human request each route the case to a person with full context. Every other case waits for a named person's sign-off. A sign-off from "system" or with no name is rejected.

Exit code 0 on success, 2 on input errors (the row and column are named on stderr).
