# Limits, plainly

- The tests and the drill were written and run by the kit's author (Dr. Orion Kade) on his own box, on synthetic data. Nobody else has graded them.
- Drill timings are in-process milliseconds on one machine. They measure the kit's code path, not a revoke through a real identity provider, queue or cloud API.
- The restore check in the drill uses a synthetic stand-in command. The provider commands in `examples/restore-check-examples.md` have not been run by the author against a real account.
- The gate can't recall an action already in flight. Its result is recorded when it returns.
- Staging can't undo outside effects (email, payments, third-party APIs). Keep those behind human approval.
- The staged-commit wrapper is shown on SQLite. On a real database, the separation between the agent and the promoter is a grant you set, not a check in Python.
- The revocation list only stops agents that go through the gate. An agent holding a credential that reaches the system directly bypasses it; move that credential behind the gate first.
- Readiness check 7 counts a timed one-table restore in the last 92 days as "this quarter".
- Section 5, the rollback cost worksheet by Av Ledger (`05-rollback-cost-worksheet.md`, `.xlsx` and `.csv`), uses defaults labelled as starting values, modelled figures or examples, not measured costs. Customer credits, bad runs per year and control build costs are blank inputs because no public benchmark exists. The restore path has a blank input for re-entering legitimate writes lost on restore, a cost that staged commits avoid.
