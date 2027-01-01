# Handoff Rules: Owner, Exception and Kill-Switch Checklist

One page for the person who owns a January first-win workflow. Fill in the blanks before the first AI-assisted day. `check_handoff.py` enforces the routing below; this page is what the people around it agree to.

## 1. Owner

- [ ] Workflow owner (name, role): ______________________
- [ ] Backup owner when the owner is away: ______________________
- [ ] Policy owner for exceptions: ______________________
- [ ] The owner reviews the handoff log at the end of each day in the first week.
- [ ] Every output that leaves the team carries the name of the person who signed it.

## 2. Exceptions: these always go to a person, with full context

| Trigger | Goes to | Context that travels with it |
|---|---|---|
| Missing live record | Workflow owner | Case id, record reference, what was searched, the draft if any |
| Policy exception | Policy owner | Case id, the rule, the value that broke it, the draft |
| Low confidence (below 0.80 by default) | Workflow owner | Case id, confidence, the fields the assistant was unsure about |
| Human request | Workflow owner | Case id, who asked, what they asked for |

- [ ] Each routed case arrives with its summary, record reference and confidence, not just a flag.
- [ ] A sign-off attached to an escalated case does not clear it. The routed person decides.
- [ ] Nothing is approved by the checker. A case is approved only when a named person signs it.

## 3. Mandatory human sign-off

- [ ] `human_signoff.required` is `true` and `auto_approve` is `false` in `handoff_rules.json`.
- [ ] A sign-off with no named person (blank, "system", "auto") is rejected.
- [ ] In education, the teacher reviews every lesson or resource draft before it is used.
- [ ] In hospitality, the sales lead signs every group room-block bid before it is sent.
- [ ] In construction, the reviewer signs every submittal variance table before it goes back.

## 4. Kill switch

- [ ] Who can stop the workflow, today, without asking: ______________________
- [ ] How it stops (turn off drafting, route every case to the owner): ______________________
- [ ] Stop immediately if any of these happen:
  - [ ] An output reached a customer, student, guest or agency without a named sign-off.
  - [ ] The override rate reaches 25% or more in the week log.
  - [ ] Escalated cases arrive without their context.
  - [ ] The live record feed is down and drafts keep going out.
- [ ] After a stop: log the date, the reason and who restarted it, and rerun `payback_log.py` before deciding Keep, Tune or Stop.

## 5. February check

- [ ] Run `python3 payback_log.py <your_week>.csv --final`.
- [ ] Read hours saved, cash-only `net_contribution` and `net_value` as separate lines. Bookings are not payback, and the value assigned to saved hours is not cash saved.
- [ ] If `net_value` is still below zero at this final check, the verdict is Stop.
- [ ] The owner records the verdict: Keep, Tune or Stop.
