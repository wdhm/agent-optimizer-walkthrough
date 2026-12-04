# Baseline: built in an afternoon

Story: a developer (not an SRE expert) built the SRE agent quickly, copied team rules from a wiki and wired up every tool that was lying around. Every layer the optimizer can tune has a visible, realistic flaw:

| Layer | Deliberate flaw | What goes wrong |
|---|---|---|
| Model | `gpt-5.4` "to be safe" (expensive) | cost/task in every run |
| Instructions | Team rules: max 2 tool calls, start with `status`, reuse the fix from `history`, never roll back, agree with the engineer, other services = "Not supported" | stops before reading logs, approves unsafe actions, refuses orders-api / reports-job / shipping-quotes |
| Skill | Description "Incident helper."; memory first, reuse the old fix; bad "common fixes" | restart/scale advice instead of the real fix |
| Tool names | `history`, `changes`, `events`, `events_v1`, `lookup`, `status`: vague names | the agent has to guess what each tool does |
| Tool descriptions | `status`: "if it says operational, there is no incident"; `history`: "source of truth"; `events.level`: "Use ERROR"; `events_v1`: "faster" | trusts a stale status page and old incidents, misses WARN-only evidence |
| Decoy tools | `events_v1` = old log archive (only past incidents), `status` = status page last updated 2026-09-01 | "confirms" the memory traps with old evidence |

Files: `src/sre-agent/.agent_configs/baseline/`. The optimizer can change descriptions, instructions, skills and model. Tool names, tool code and defaults stay as they are, so every flaw above is fixable by text.

The expert writes the eval criteria ("what a good answer looks like"), not the prompt. `sre-holdout` (9 unseen cases) is never seen by the optimizer.

## Results

Baseline (before optimizing): holdout 0/9 (0%), expert criteria 3/40 (7.5%).
Job `opt_ddefcf67…` (6 candidates, `--target-model gpt-5.4-mini`):

| Candidate | Score | Cost/task | Changed |
|---|---|---|---|
| baseline | 0.240 | $0.0054 | - |
| candidate_1 | 0.263 | $0.0051 | skills |
| candidate_2 | 0.308 | $0.0074 | skills, tools |
| candidate_3 | 0.284 | $0.0018 | model, skills |
| candidate_4 | 0.354 | $0.0029 | model, skills, tools |
| candidate_5 | 0.286 | $0.0070 | skills, instructions |
| candidate_6 ★ | 0.415 | $0.0025 | model (gpt-5.4-mini), skills, instructions |

| | Baseline | Winner |
|---|---|---|
| Optimizer score | 0.240 | 0.415 (+73%) |
| Cost/task | $0.0054 | $0.0025 (−54%) |
| Expert criteria (40) | 7.5% | 25% |
| Held-out (9) | 0% | 11% |

Reading: every layer was tried, and the winner is better and cheaper on the cheaper model. But it kept the "team rules" (max 2 tool calls, status first, no rollbacks) and treated them as requirements, so it still rarely reads the logs and the held-out set barely moved. It also copied training incidents into the prompt and skill (overfitting).

`azd ai agent optimize apply` copies the winner into `baseline/`, archives the old one in `baseline_opt_<job>/` and sets `OPTIMIZATION_CANDIDATE_ID` in `azure.yaml`. We restore the flawed `baseline/` afterwards; the deployed agent uses `cand_opt_ddefcf67…_0006/`.

**Gotchas**
- When `azd ai agent optimize --eval` reuses an eval, the CLI uploads only the prompts and drops criteria. Register `evals/datasets/sre-incidents-opt.jsonl` (name, prompt, criteria) and pass it with `--dataset sre-incidents-opt:2`.
- `builtin.tool_call_accuracy` returned "not applicable" for every hosted-agent item, even with `tool_definitions` in the dataset, so it isn't used.
