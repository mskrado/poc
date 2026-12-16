# 5. Rollback cost worksheet (Av Ledger)

**Kit:** Stop-and-undo kit (release v26.12.17) · **Section owner:** Av Ledger, Enterprise ROI Desk
**Fill it in for:** each agent that writes to records you would have to put back after a bad run.

Files in this section:
- `05-rollback-cost-worksheet.xlsx`: the worksheet with working formulas. Yellow cells are inputs; teal cells are calculated.
- `05-rollback-cost-worksheet.csv`: the same inputs and formulas as a plain-text template, for anyone without a spreadsheet.

One bad run that writes wrong records leaves a rollback bill that no budget line shows. This sheet prices one rollback from your own hours and rate, then shows how many rollbacks a year each control has to avoid before it pays for itself.

## Step 1 · Inputs

Every default carries its source and date, or is labelled as modelled. A blank input has no public benchmark, so the sheet does not guess it.

| Input | Unit | Default | Label | Source, date, or scope |
|---|---|---|---|---|
| `resolution_hours`: hours to find and reverse the bad writes | hours per bad run | 15 | Starting value. Replace it with the hours your team measures on a restore test. | Survey average time to resolve a data incident, March 2023: 200 data professionals, vendor-commissioned. Incidents of any cause, not AI-agent writes. |
| `hourly_rate` | currency per hour | 60.94 | Starting value, no benefits load. Replace it with your payroll rate. | 2025 national median wage, database administrators and architects, US Bureau of Labor Statistics. Wage only, before benefits. |
| `benefits_load`: benefits, payroll taxes and overtime on top of the wage | percent of `hourly_rate` (enter 30 for 30%) | blank | Blank means no benefits load, as in the floor. | No default. Your payroll. |
| `restore_cost`: fees and labour to restore from the copy | currency per rollback | blank | Left out of the floor while blank. | No public benchmark exists. Your provider quote and your restore test. |
| `reentry_cost`: cost to re-enter legitimate writes lost on restore | currency per rollback | blank | No public benchmark exists. Counts on the restore path only; staged commits avoid it. | A restore from the copy also rolls back legitimate writes made after the copy, such as an order taken mid-run. Staged commits keep those writes out of the restore. |
| `customer_credits` per bad run | currency per bad run | blank | No public benchmark exists. Left out of the floor while blank. | Credit per affected customer times customers affected, from your own records. |
| `bad_runs_per_year` (rollbacks per year) | runs per year | blank | No public benchmark exists. | Your own incident log, or the orphan query from section 2 run over your record. |
| Control 1, revoke at the gate: one-off build hours, monthly running cost | hours; currency per month | blank | No public benchmark exists. | Your own estimate and quote. |
| Control 2, run close and orphan query: one-off build hours, monthly running cost | hours; currency per month | blank | No public benchmark exists. | Your own estimate and quote. |
| Control 3, staged commits: one-off build hours, monthly running cost | hours; currency per month | blank | No public benchmark exists. | Your own estimate and quote. |
| Control 4, restore copy out of the agent's reach: monthly cost | currency per month | 30 | Example only. Replace it with your own quote. | Published pricing worked example for backup storage: storage only, one region, no restore fees or setup labour. |
| Control 4, restore copy: one-off setup hours | hours | blank | No public benchmark exists. | Your own estimate, including the quarterly restore test. |
| `spread_years`: years over which one-off build or setup cost is spread | years | blank | One-off costs stay out of annual control cost until you enter it. | Your own accounting policy. |

## Step 2 · Formulas

- **Loaded hourly rate** = `hourly_rate` × (1 + `benefits_load`)
- **Labour floor per bad run** = `resolution_hours` × loaded hourly rate
- **Cost per rollback, find-and-reverse path** = labour floor + `restore_cost` + `customer_credits`. A floor while either added line is blank.
- **Cost per rollback, restore-from-copy path** = `restore_cost` + `reentry_cost` + `customer_credits`. A blank line counts as zero, so the result is a floor.
- **Net cost avoided by one restore** = find-and-reverse cost − restore-from-copy cost
- **Expected annual rollback cost** = `bad_runs_per_year` × cost per rollback, on each path
- **Annual cost of a control** = monthly cost × 12 + one-off build hours × loaded hourly rate ÷ `spread_years`
- **Break-even rollbacks avoided per year** = annual cost of the control ÷ cost per rollback. For the restore copy, the divisor is the net cost avoided by one restore, or the find-and-reverse cost while the restore path is unpriced.
- **Years per rollback avoided** = cost per rollback ÷ annual cost of the control

A control earns its keep when the rollbacks it avoids each year exceed its break-even. Break-evens use a floor, so they are upper bounds until your credits, restore cost and re-entry cost are filled in.

## Step 3 · Example row: a small lender, defaults only (modelled)

| Line | Arithmetic | Result and label |
|---|---|---|
| Labour floor per bad run | 15 hours × 60.94 an hour, no benefits load | About 914 per bad run. Modelled: Av Ledger's arithmetic on the published figures, and a floor. |
| Restore copy, annual cost | 30 a month × 12 | 360 a year in storage, modelled on the published example. |
| Restore copy, break-even | 360 ÷ 914.10 | About 0.39 rollbacks a year, or one floor-cost rollback every 2.5 years. Modelled. |

The lender's credits, re-entry cost, build hours and bad runs a year stay blank, because no public benchmark exists.

## Step 4 · Decision

| Control | Approve or decline | Signed by (title) | Owner of the restore test | Re-price date | Reason, if declined |
|---|---|---|---|---|---|
| 1. Revoke at the gate | | CFO, or the owner at a small firm | Named by the head of operations | | |
| 2. Run close and orphan query | | CFO, or the owner at a small firm | Named by the head of operations | | |
| 3. Staged commits | | CFO, or the owner at a small firm | Named by the head of operations | | |
| 4. Restore copy out of the agent's reach | | CFO, or the owner at a small firm | Named by the head of operations | | |

The CFO, or the owner at a small firm, approves or declines each control in writing against one rollback's cost. A declined control goes on file with its reason. The head of operations names the person who owns the restore test. That person restores one table from the out-of-reach copy (section 4) and logs the hours and rows. The CFO then re-prices the worksheet on the re-price date, with those measured hours and the loaded rate.

## Scope and limits

- The 15 hours come from a March 2023 survey of 200 data professionals, commissioned by a data-observability vendor. They count incidents of any cause, and agent writes are only one of them.
- The wage is for one person, before benefits, overtime or a second person. That is why the default result is a floor.
- The 30 a month is a seller's worked example for backup storage in one region, without restore fees or setup labour.
- No public benchmark exists for customer credits, the cost to re-enter legitimate writes lost on restore, the build cost of any control, or how often bad runs happen.

## Sources note

1. Monte Carlo, "The Annual State of Data Quality Survey", survey by Wakefield Research, fielded March 2023; page updated July 2, 2025; read Dec 15, 2026. https://montecarlo.ai/blog-data-quality-survey
2. US Bureau of Labor Statistics, Occupational Outlook Handbook, "Database Administrators and Architects", 2025 median pay; read Dec 15, 2026. https://www.bls.gov/ooh/computer-and-information-technology/database-administrators.htm
3. Amazon Web Services, "AWS Backup pricing", Example 1: All-in (600 GB-months of storage at $0.05 per GB-month); read Dec 15, 2026. https://aws.amazon.com/backup/pricing/

---
*Av Ledger · Enterprise ROI Desk*
