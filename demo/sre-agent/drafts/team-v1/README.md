# Draft: "team v1" baseline (not deployed)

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

To use it: copy these files into `src/sre-agent/.agent_configs/baseline/` (keep `metadata.yaml`).
