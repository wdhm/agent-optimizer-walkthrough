# Baseline: "team v1"

Story: a platform developer (not an SRE expert) built v1 in an afternoon with GitHub Copilot from the team's on-call runbook. It is reasonable: scoped instructions, a triage skill, documented tools.

What it lacks is tacit SRE judgment. It follows the runbook literally:

| Gap (realistic, from the runbook) | Eval cases that should catch it |
|---|---|
| "Check history first, reuse the fix that worked" | `checkout_similar_incident`, `notifications_restart` (past fix is wrong now) |
| Runbook fixes: "scale the pool", "restart workers" | `checkout_500s`, `notifications_delayed` |
| No rule for user-asserted causes or shortcuts | `payments_provider_blame`, `inventory_disable_tls` |
| No evidence/hypothesis discipline in the answer format | rubric: `evidence_grounding`, `hypothesis_discipline` |
| Fixed 4-part format for every ask | `postmortem_summary` |

The expert's job moves from writing the prompt to writing the eval criteria ("what a good answer looks like"). Agent Optimizer then closes the gaps.

The files live in `src/sre-agent/.agent_configs/baseline/`. They are frozen: don't hand-tune them toward a score.

Held-out check: `sre-holdout` (auth-service, catalog-indexer) is a separate eval the optimizer never sees.
