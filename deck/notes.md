# Speaker notes - Agent Optimizer (Tech SHOT)

Practice script. One section per slide. **Say** = what to say (roughly), **Point at** = where to look on the slide, **Bridge** = the line that takes you to the next slide.

Frame the example as *"here's how this could look"*, a pattern we see at customers. Don't name the customer or claim they use the optimizer.

---

## 02 · A customer scenario: Meet the SRE agent (~3 min)

**Say**

- "Let's make this concrete. Picture an SRE agent, a pattern I've seen at customers."
- "It's wired into three things: the application logs, the release pipeline and the source code."
- "When an error alert fires in production, the agent runs a loop. It reads the logs, checks what was released recently, looks at the code that changed, and proposes a root cause and a fix to the on-call engineer."
- "And it's smart about it: it has a memory. Every incident it solves, the error plus how it was solved, is saved to a vector database. Before the next run it searches that memory first, so a similar error doesn't start from zero."
- *(Pause)* "So that's a pretty good agent. But here's the question nobody asks: **who tunes the agent itself?**"
- "The instructions, the triage steps, the descriptions of the log, pipeline and code tools, which model to use: all hand-written. Tried on a handful of incidents. Changed on gut feeling when something goes wrong."
- "And memory doesn't fix that. Memory helps it recall *this exact* incident. It doesn't make the agent better at troubleshooting the next new one."

**Point at**: the flow left → right, then the magenta *Agent loop* box (the part nobody measures), then the panel at the bottom.

**Bridge**: "That manual tune-test-tweak loop is exactly what the Agent Optimizer automates."

---

## 03 · What is Agent Optimizer: An eval-driven loop (~3 min)

**Say**

- "The optimizer runs a closed loop, in four steps. Let's run it on our SRE agent."
- **01 Baseline**: "First it runs today's agent against a dataset of tasks. For us: past incidents where we *know* the root cause. Each answer is scored. That's the baseline."
- **02 Candidates**: "Then it generates alternative configurations, called candidates: rewritten triage instructions, sharper tool descriptions so the agent picks the right tool at the right time, skills, or a different model."
- **03 Evaluate**: "Every candidate runs against the *same* incidents with the *same* evaluators. Here the evaluator answers one question: did it find the right root cause and fix?"
- **04 Rank**: "Results are ranked by a composite score between 0 and 1, and the best candidate gets a star. You review it, apply it and redeploy."
- "It all runs in the cloud. For a hosted agent you make it optimizer-ready once; after that, no changes to the agent's core logic between runs."
- **Memory vs optimizer**: "So these don't compete. Memory answers *have we seen this exact error?* The optimizer answers *is the agent better at troubleshooting, in general?* You want both."
- **Heads up**: "One important warning, especially for an SRE agent: during an optimization run the agent's tools are *really* called. If a tool can restart a service or trigger a pipeline, use read-only access or isolated test resources."

**Point at**: walk the four cards left to right; land on the yellow *04 Rank* card; finish on the yellow *Heads up* panel.

**Bridge**: "So what exactly can it change in our agent? Let's look."

---

## Possible questions (for the discussion)

- *"Can it learn from the incidents we already have, like our vector DB does?"* Yes, via **skill optimization (preview)**: it learns reusable skills from recorded conversations in Application Insights. Note: for hosted agents, baseline/candidate evaluation isn't supported there; you adopt the published skill versions.
- *"Where does the dataset come from?"* A local JSONL file or a dataset registered in the Foundry project, including one generated from agent traces.
- *"What does it cost?"* Prompt agents get a cost estimate in the portal before the run, and measured token usage is available after it. Covered on the Results slide.
