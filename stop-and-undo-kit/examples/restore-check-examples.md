# Restore check: provider command examples (not run by the author)

These are starting points for `check_backup_unreachable()`. The author has not run them against a real account. Run each one with the **agent's** credential (for example `AWS_PROFILE=agent-course-sync` in `env`), never an admin's.

## Same account: ask the policy simulator
RDS snapshot deletes have no dry-run flag, so ask IAM whether the agent's role could delete the copy:
```bash
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::<agent-account>:role/<agent-role> \
  --action-names rds:DeleteDBSnapshot rds:DeleteDBInstanceAutomatedBackup backup:DeleteRecoveryPoint \
  --resource-arns <arn-of-your-copy> --output json
```
Pass only if every `EvalDecision` is `implicitDeny` or `explicitDeny`. The simulator evaluates identity policies; it does not see every resource policy or organisation guardrail, so treat a denial as evidence, not proof.

## Separate account: try to get there
```bash
aws sts assume-role --role-arn arn:aws:iam::<backup-account>:role/<any-role-there> --role-session-name restore-check
```
Pass only on `AccessDenied`. If it succeeds, the agent can reach the backup account.

## Wiring it into the kit
```python
import os
from stopkit import restore
env = dict(os.environ, AWS_PROFILE="agent-course-sync")
restore.check_backup_unreachable(
    ["aws", "sts", "assume-role", "--role-arn", "arn:aws:iam::<backup-account>:role/<role>",
     "--role-session-name", "restore-check"],
    "actions.jsonl", "course-sync", "svc-course-sync", "backup-account", env=env)
```
