# Sources

- Day 1 spec, PF-20261211-ai-you-can-stop-and-undo (Dec 15, 2026): record formats, readiness checks and drill fields.
- #9 Agent Action Gate Kit (`../agent-action-gate-kit`, release v26.12.11): the gate and action record, reused unchanged.
- Alexey Grigorev, "How I Dropped Our Production Database and Now Pay 10% More for AWS", Mar 6, 2026, https://alexeyondata.substack.com/p/how-i-dropped-our-production-database (first-party postmortem; the incident that frames the drill). Accessed Dec 15, 2026.
- Amazon RDS User Guide, "Deleting a DB instance", https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_DeleteInstance.html, accessed Dec 15, 2026.
- Terraform AWS provider v6.75.0 (released Dec 3, 2026), `aws_db_instance`: https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/db_instance, accessed Dec 15, 2026.
- AWS CLI, IAM `simulate-principal-policy`: https://docs.aws.amazon.com/cli/latest/reference/iam/simulate-principal-policy.html, accessed Dec 15, 2026.
