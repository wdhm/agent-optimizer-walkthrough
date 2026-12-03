# status-api

Tiny read-only .NET backend for the deck's **Live status** panel (slide 6). It reads an Agent Optimizer job from Foundry with Entra auth (`DefaultAzureCredential`, no keys).

```powershell
az login
cd demo/status-api
dotnet run            # http://localhost:5179
curl http://localhost:5179/api/optimizer
```

- `GET /api/optimizer[?job=<id>]` returns status, phase, elapsed time and candidates (score, cost/task, strategy, best).
- `GET /api/diff[?job=<id>&candidate=<name|id>]` returns a line diff of baseline vs a candidate (default: best score) for `instructions`, `skills`, `tools` and `model`, with +/- counts per section. Used by the "Live diff" view on the deck's "What changed" slide.
- Without `job`, it uses `OPTIMIZER_JOB_ID` if set, otherwise the latest job in the project.
- Project endpoint: `FOUNDRY_PROJECT_ENDPOINT` in `appsettings.json` (or an env var with the same name).
- Your signed-in identity needs access to the Foundry project.
