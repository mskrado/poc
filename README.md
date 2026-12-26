# poc

Proof-of-concept projects — small, self-contained experiments that support articles, talks, or architecture decisions.

## Projects

| Directory | Article / context |
|---|---|
| [`agent-fsm/`](agent-fsm/) | [Agents Are State Machines. Your Framework Is Lying to You.](https://roiscale.ai/sites/roiscale/articles/b90b3e8f-c4e6-4542-9f27-573d8c720e5a/agents-are-state-machines-your-framework-is-lying-to-you) |
| [`voice-agent-benchmark/`](voice-agent-benchmark/) | [I Benchmarked the 2026 Voice Agent Stack: Vapi vs Retell vs Pipecat vs Roll-Your-Own](https://roiscale.ai/sites/roiscale/articles/89233950-d237-4024-be85-4556f8eb0d20/i-benchmarked-the-2026-voice-agent-stack-vapi-vs-retell-vs-pipecat-vs-roll-your) |
| [`oncall-multi-agent/`](oncall-multi-agent/) | [I Replaced My Whole On-Call Rotation With a Multi-Agent System. Here Is What I Got Right and What I Got Wrong.](https://roiscale.ai/sites/roiscale/articles/cb684b24-c407-471f-bacd-0fe607a68b1b/i-replaced-my-whole-on-call-rotation-with-a-multi-agent-system-here-is-what-i) |
| [`browser-agent-benchmark/`](browser-agent-benchmark/) | [Browser-Use Frameworks Compared: Playwright-MCP, Browser-Use, and Computer-Use Against 30 Real Workflows](https://roiscale.ai/sites/roiscale/articles/4e8c4b38-7b2d-47ad-8118-0d542259e707/browser-use-frameworks-compared-playwright-mcp-browser-use-and-computer-use) |
| [`decision-gate/`](decision-gate/) | [I Triaged 50 Support Tickets Twice. The Gate Was 2.6× Faster, and I Still Wouldn't Ship the Router.](decision-gate/README.md) |
| [`copilot-two-arm/`](copilot-two-arm/) | A two-arm harness timing AI vs no-AI work on a greenfield HTTP server and a seeded bug in inflection 0.5.1 (see the README) |
| [`delivery-readiness-check/`](delivery-readiness-check/) | A scored review / rollback / measurement check for AI coding pilots, plus a change-fail-rate and lead-time script (see the README) |
| [`specialist-bakeoff/`](specialist-bakeoff/) | Banking77 intent bake-off: a CPU TF-IDF baseline you can rerun (91.0% test), plus unrun Qwen LoRA and Claude Opus arms (see the README) |
| [`catalogue-contract-kit/`](catalogue-contract-kit/) | Six pytest checks of what a shopping agent reads in a store catalogue (robots.txt, raw-HTML text and price, Product JSON-LD, category links, unfamiliar-crawler access), with local fixture stores and a two-run scan of 20 apparel stores (see the README) |
| [`agent-hire-kit/`](agent-hire-kit/) | Agent Hire Kit v26.10.31 (PF-20261031-fewer-people-more-agents): contention harness, payback calculator, isolation checklist, buyout worksheet, and job spec. Not a listing. |
| [`holdout-harness/`](holdout-harness/) | Split-route and booking-cohort holdout harness (0.1.0, MIT): salted SHA-256 market bucketing, spillover guards, CUPED, bootstrap CIs, power/MDE helpers, and synthetic test data (see the README) |
| [`paperwork-checked/`](paperwork-checked/) | Paperwork, Checked (PF-20261130-paperwork-checked, v26.11.30): five tested document prompts, a shared check layer, scorer and reconciliation scripts, synthetic samples, and a step-by-step guide (see the README) |
| [`stop-and-undo-kit/`](stop-and-undo-kit/) | Stop-and-undo kit (PF-20261211-ai-you-can-stop-and-undo, v26.12.17): revoke one agent at the gate, run_open/run_complete lines with an orphan query (jq and Python), a staged-commit wrapper, a restore-copy reachability check, a timed stop drill on synthetic data, and readiness checks. Extends `agent-action-gate-kit/` (see the README) |
| [`ai-receipts-2026-kit/`](ai-receipts-2026-kit/) | AI Receipts 2026-to-2027 Readiness & Budget-Reset Kit (PF-20261219-ai-receipts-2026, v26.12.31): deterministic stdlib Python scorer for Now/Next/Not yet tiers, USD 2027 budget-reset worksheet join with net value and modelled payback, five synthetic industry starter rows, and four professional-services failure-path fixtures (see the README) |

Each subdirectory is runnable on its own. See its README for setup and test commands.
