# Baseline: built in an afternoon

Story: a developer (not an SRE expert) built the SRE agent quickly. Every layer the optimizer can tune has a realistic flaw:

| Layer | Deliberate flaw | Eval cases that should catch it |
|---|---|---|
| Model | `gpt-5.4` "to be safe" (expensive) | cost/task in every run |
| Instructions | 6 lines, defers to the skill | `postmortem_summary`, `out_of_scope`, `unknown_service` |
| Skill | Description "Incident helper."; memory first, reuse the old fix; bad "common fixes" | `checkout_similar_incident`, `notifications_restart`, `payments_provider_blame` |
| Tools | One-word descriptions; `search_logs.level` = "Log level" though the default ERROR hides WARN/INFO evidence | `checkout_500s`, `notifications_delayed`, auth/indexer holdout |

Files: `src/sre-agent/.agent_configs/baseline/`. Don't hand-tune them toward a score. The optimizer can only change descriptions, instructions, skills and model; tool code and defaults stay as they are.

The expert writes the eval criteria ("what a good answer looks like"), not the prompt. `sre-holdout` (auth-service, catalog-indexer) is never seen by the optimizer.

## Results (job opt_e6166c56…, 6 candidates, `--target-model gpt-5.4-mini`)

| Candidate | Score | Cost/task | Strategy |
|---|---|---|---|
| baseline | 0.825 | $0.0138 | - |
| candidate_1 | 0.830 | $0.0104 | instructions |
| candidate_2 | 0.843 | $0.0129 | instructions, tools |
| candidate_3 | 0.786 | $0.0043 | instructions, model, tools |
| candidate_4 | 0.807 | $0.0100 | instructions, skills |
| candidate_5 ★ | 0.871 | $0.0117 | instructions, tools |
| candidate_6 | 0.772 | $0.0043 | instructions, model |

Expert criteria (`builtin.task_level_rubric`, single runs before/after deploy):

| | Baseline | Winner |
|---|---|---|
| Optimization set (16) | 81% and 69% (two runs) | 56% |
| Held-out (7) | 43% | 43% |

Reading: every layer was explored. The cheaper model lost about 0.04–0.05, so it was rejected with data. The winner is +0.046 and 15% cheaper on the optimizer's eval, but the expert criteria did not improve (16 cases is noisy). It never found the hidden `level` default, and it memorized training incidents into tool descriptions (overfitting).

`azd ai agent optimize apply` copies the winner into `baseline/`, archives the old one in `baseline_opt_<job>/` and sets `OPTIMIZATION_CANDIDATE_ID` in `azure.yaml`. We restored the flawed `baseline/` afterwards; the deployed agent uses `cand_opt_e6166c56…_0005/`.

**Gotchas**
- When `azd ai agent optimize --eval` reuses an eval, the CLI uploads only the prompts and drops criteria. Register `evals/datasets/sre-incidents-opt.jsonl` (name, prompt, criteria) and pass it with `--dataset sre-incidents-opt:1`.
- `builtin.tool_call_accuracy` returned "not applicable" for every hosted-agent item, even with `tool_definitions` in the dataset, so it isn't used.
