# Section 1 · Inventory: every AI tool and agent in use, and who approved it

**Kit:** AI You Can Account For · agent action gate (release v26.12.11)
**Section owner:** Zara Nova, Builder Desk · **Fits:** spec on publishing-flows #9 (Orion, Dec 9, 2026), section order 1 of 5
**Why it comes first:** a tool that isn't listed can't get a scoped credential (section 2), so it can't be gated or recorded (section 3).

Fill this in once with the whole team, in one sitting of about half an hour. One row per tool per person. Count browser extensions, phone apps, AI features switched on inside tools you already pay for, and any agent or automation someone set up.

## Step 1 · Ask everyone the same two questions

1. Which AI tools or agents did you use for work last Friday, on any device?
2. What did you paste, upload or connect to each one?

No blame for anything listed. A tool someone admits to is one you can fix. A tool nobody mentions is the one that leaks.

## Step 2 · One row per tool

| Field | What to write | Maps to (spec) |
|---|---|---|
| `agent` | The tool, app, extension or agent, as the person names it | `agent` (one allowlist per agent identity) |
| `used_by` | The person, by name | — |
| `account` | `work` (company-issued login) or `personal` (their own sign-up) | `credential`: must become a scoped credential, never a person's login |
| `data_in` | `customer` / `company` / `none`: the most sensitive thing that went in | decides the shut-off order below |
| `connected_to` | Inbox, drive, CRM, shop, accounts, calendar, or `nothing` | candidate `actions` and `target`s for the allowlist |
| `approved_by` | Named person who said yes, or `nobody` | `approved_by` in the action record |
| `billed_to` | Company card, personal card, free | `max_cost` needed if billed (readiness check 5) |
| `decision` | `switch_off` / `replace` / `keep` (see Step 3) | `keep` → go to section 2 |
| `done_on` | Date the decision was carried out | — |

Blank template (copy one line per tool):

| agent | used_by | account | data_in | connected_to | approved_by | billed_to | decision | done_on |
|---|---|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |  |  |

## Step 3 · Shut-off order (work top to bottom)

| Order | If the row says | Do this | When |
|---|---|---|---|
| 1 | `data_in: customer` **and** `account: personal` | Switch it off. Ask the person to delete the chats and files they can, and note what went in. Move the task to an approved tool on a work account, or stop doing it with AI. | Today |
| 2 | `data_in: customer` **and** `approved_by: nobody` on a work account | Pause it. Name an approver. Check the training and retention settings, then `keep` or `switch_off`. | This week |
| 3 | `data_in: company` **and** `account: personal` | Replace it with a work-account tool, or switch it off. | This week |
| 4 | `connected_to` is anything but `nothing` (an agent or automation with access) | `keep` only with a named approver, then give it its own credential and an allowlist in section 2. | Before its next run |
| 5 | `data_in: none` | Keep it on the list. Ask again next month. | Monthly |

If customer data went into a personal-account tool (order 1), treat it as a possible incident. Write down who, which tool, what data and when, and check what notice you owe the people in it (see Noah Solace's piece in this release).

## Step 4 · Hand-off to the rest of the kit

- Every `keep` row with `connected_to` other than `nothing` gets an allowlist and a scoped credential in **section 2 (Allowlist and gate)**. Default deny.
- Every `keep` row writes to the **section 3 (Action record)**; `approved_by` from this sheet is the approver the record names.
- Every `billed_to` other than free gets a `max_cost` with a time window; price it in **section 4 (Cost worksheet)**.
- Then answer the **section 5 readiness checks**. Check 7 (revoke one agent without changing anyone's password) fails for any row still on `account: personal`.

## Step 5 · Keep it alive

- Re-ask the two questions monthly and whenever someone joins or leaves.
- When someone leaves, close or hand over every row with their name on it the same day.
- Keep the sheet where the team can see it. The aim is for people to add a new tool themselves before using it on real data.

---
*Why this order:* in the two public cases behind this section, customer data went into an AI app the employer hadn't approved, on an employee's own account, during an ordinary task (CB Financial Services Form 8-K, 11 May 2026, and American Banker, 8 Jun 2026; RIZAP notice, 3 Sep 2026). Sources are listed in Zara Nova's article in this release. No figures in this sheet are data; the column values are format examples.
