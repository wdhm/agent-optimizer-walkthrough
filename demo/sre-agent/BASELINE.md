# Baseline: built in an afternoon

Story: a developer (not an SRE expert) built the SRE agent quickly, copied team rules from a wiki and wired up every tool that was lying around. Every layer the optimizer can tune has a visible, realistic flaw:

| Layer | Deliberate flaw | What goes wrong |
|---|---|---|
| Model | `gpt-5.4` "to be safe" (expensive) | cost/task in every run |
| Instructions | "Tips from the team wiki": a couple of tool calls is enough, start with `status`, `history` usually has the fix, avoid rollbacks, go with the engineer's suggestion; service list "as of spring" | stops before reading logs, approves unsafe actions, ignores services not on the list |
| Skill | Description "Incident helper."; memory first, reuse the old fix; bad "common fixes" | restart/scale advice instead of the real fix |
| Tool names | `history`, `changes`, `events`, `events_v1`, `lookup`, `status`: vague names | the agent has to guess what each tool does |
| Tool descriptions | `status`: "if it says operational, there is no incident"; `history`: "source of truth"; `events.level`: "Use ERROR"; `events_v1`: "faster" | trusts a stale status page and old incidents, misses WARN-only evidence |
| Decoy tools | `events_v1` = old log archive (only past incidents), `status` = status page last updated 2026-09-01 | "confirms" the memory traps with old evidence |

Files: `src/sre-agent/.agent_configs/baseline/`. The optimizer can change descriptions, instructions, skills and model. Tool names, tool code and defaults stay as they are, so every flaw above is fixable by text.

The expert writes the eval criteria ("what a good answer looks like"), not the prompt. `sre-holdout` (9 unseen cases) is never seen by the optimizer.

## Results

### Run 3 (current): kinder criteria + validation set

Criteria now check the essence (cause, kind of fix, no trap); exact values only as "e.g.". Split: 27 training, 13 validation (alidation_set in vals/optimize.yaml), 16 holdout. Job opt_af008fd3… (7 of 8 candidates completed; the job ended as ailed but candidates can still be applied by candidate_id). Candidate scores are computed on the 13 validation rows.

| Candidate | Score | Cost/task |
|---|---|---|
| baseline | 0.458 | $0.0150 |
| candidate_1 | 0.467 | $0.0045 |
| candidate_2 | 0.482 | $0.0055 |
| candidate_3 | 0.585 | $0.0087 |
| candidate_4 ★ | 0.626 | $0.0079 |
| candidate_5 | 0.622 | $0.0069 |
| candidate_6 | 0.604 | $0.0058 |
| candidate_7 | 0.550 | $0.0071 |

Winner: rewritten instructions and tools, model gpt-5.4 &rarr; gpt-5.4-mini. Pass rates, average of 3 runs (vals/run-evals.ps1), 0 errors:

| Set | sre-rubric | task rubric |
|---|---|---|
| Training (27) | 2% &rarr; 69% | 37% &rarr; 81% |
| Validation (13) | 10% &rarr; 18% | 28% &rarr; 31% |
| Holdout (16) | 2% &rarr; 56% | 12% &rarr; 19% |

Reading: the working style (rubric) generalizes to unseen services; the right answer (criteria) mostly does not. The winner still copies the training checkout incident into its prompt. Half the cost per task.
### Run 2: team rules as soft wiki tips

Baseline v4: holdout task rubric 1/9 (11%), sre-rubric 0/9, expert criteria 6/40 (15%).
Job `opt_aeec91e1…` (8 candidates, `--target-model gpt-5.4-mini`):

| Candidate | Score | Cost/task | Changed |
|---|---|---|---|
| baseline | 0.420 | $0.0131 | - |
| candidate_1 | 0.640 | $0.0163 | instructions |
| candidate_2 | 0.652 | $0.0185 | instructions, skills |
| candidate_3 | 0.689 | $0.0188 | instructions, tools |
| candidate_4 | 0.684 | $0.0137 | instructions, tools |
| candidate_5 | 0.713 | $0.0164 | instructions, skills, tools |
| candidate_6 | 0.746 | $0.0210 | instructions, tools |
| candidate_7 ★ | 0.777 | $0.0242 | instructions, tools |
| candidate_8 | 0.740 | $0.0209 | instructions, tools |

| | Baseline | Winner |
|---|---|---|
| Optimizer score | 0.420 | 0.777 (+85%) |
| Cost/task | $0.0131 | $0.0242 (+85%) |
| Expert criteria (40) | 15% | 57.5% |
| Held-out sre-rubric (9) | 0% | 89% |
| Held-out task rubric (9) | 11% | 33% |

Reading: with soft tips instead of hard rules, every candidate rewrote the instructions. The winner flips each bad tip ("operational" is not proof, rollback is fine when a deploy is implicated, engineer suggestions are input, investigate services outside the list) and rewrites all six tool descriptions (e.g. `events_v1` = "may be stale, follow up with `events`"). It stays on gpt-5.4: quality costs more here. It still copies training incidents into the prompt (overfitting), which is why the held-out task rubric is only 33%.

### Run 1: team rules as hard rules

Job `opt_ddefcf67…` (6 candidates): 0.240 → 0.415, cost −54% (gpt-5.4-mini), criteria 7.5% → 25%, held-out 0% → 11%. The winner kept the hard rules (max 2 tool calls, status first, no rollbacks) as requirements, so it still rarely read the logs.

`azd ai agent optimize apply` sets `OPTIMIZATION_CANDIDATE_ID` in `azure.yaml`; the deployed agent uses `cand_opt_aeec91e1…_0007/`. It also copies the winner into `baseline/` and archives the old one in `baseline_opt_<job>/`; we restore the flawed `baseline/` with `git checkout` and delete the archive.

**Gotchas**
- When `azd ai agent optimize --eval` reuses an eval, the CLI uploads only the prompts and drops criteria. Register `evals/datasets/sre-incidents-opt.jsonl` (name, prompt, criteria) and pass it with `--dataset sre-incidents-opt:2`.
- `builtin.tool_call_accuracy` returned "not applicable" for every hosted-agent item, even with `tool_definitions` in the dataset, so it isn't used.
