// Tiny read-only backend for the deck: GET /api/optimizer returns a compact view of an
// Agent Optimizer job (status + candidates) from Foundry, using Entra auth only.
using System.Net.Http.Headers;
using System.Text.Json.Nodes;
using Azure.Core;
using Azure.Identity;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddCors(o => o.AddDefaultPolicy(p => p.AllowAnyOrigin().AllowAnyMethod().AllowAnyHeader()));
builder.Services.AddHttpClient();
var app = builder.Build();
app.UseCors();

var project = (app.Configuration["FOUNDRY_PROJECT_ENDPOINT"]
    ?? throw new InvalidOperationException("Set FOUNDRY_PROJECT_ENDPOINT")).TrimEnd('/');
var configuredJob = app.Configuration["OPTIMIZER_JOB_ID"];
var credential = new DefaultAzureCredential();
var scope = new TokenRequestContext(["https://ai.azure.com/.default"]);

async Task<JsonNode?> Get(HttpClient http, string path, CancellationToken ct)
{
    var token = await credential.GetTokenAsync(scope, ct);
    var sep = path.Contains('?') ? '&' : '?';
    using var req = new HttpRequestMessage(HttpMethod.Get, $"{project}/agent_optimization_jobs{path}{sep}api-version=v1");
    req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token.Token);
    using var res = await http.SendAsync(req, ct);
    res.EnsureSuccessStatusCode();
    return JsonNode.Parse(await res.Content.ReadAsStringAsync(ct));
}

app.MapGet("/api/optimizer", async (string? job, IHttpClientFactory factory, CancellationToken ct) =>
{
    var http = factory.CreateClient();
    var jobId = job ?? configuredJob
        ?? (await Get(http, "?limit=1&order=desc", ct))?["data"]?[0]?["id"]?.GetValue<string>();
    if (jobId is null) return Results.NotFound(new { error = "No optimization jobs in this project." });

    var j = await Get(http, $"/{Uri.EscapeDataString(jobId)}", ct);
    var c = await Get(http, $"/{Uri.EscapeDataString(jobId)}/candidates?limit=100&order=asc", ct);

    var candidates = (c?["data"]?.AsArray() ?? []).Select(x => new
    {
        name = x?["name"]?.GetValue<string>(),
        status = x?["status"]?.GetValue<string>(),
        score = x?["evaluation"]?["score"]?.GetValue<double>(),
        costPerTask = x?["evaluation"]?["candidate_cost"]?["estimated_cost_per_task"]?.GetValue<double>(),
        strategy = string.Join(", ", (x?["output"]?["mutations"]?.AsArray() ?? [])
            .Select(m => m?["type"]?.GetValue<string>()).OrderBy(t => t)),
    }).ToList();

    var activities = j?["activity_progress"]?["activities"]?.AsArray() ?? [];
    var current = activities.LastOrDefault(a => a?["status"]?.GetValue<string>() != "pending");

    return Results.Ok(new
    {
        id = jobId,
        status = j?["status"]?.GetValue<string>(),
        agent = j?["target_configuration"]?["name"]?.GetValue<string>(),
        phase = current?["title"]?.GetValue<string>(),
        createdAt = j?["created_at"]?.GetValue<long>(),
        runDurationMs = j?["run_duration_ms"]?.GetValue<long>(),
        maxCandidates = j?["optimization_configuration"]?["candidate_search_configuration"]?["max_candidates"]?.GetValue<int>(),
        best = candidates.Where(x => x.score is not null).MaxBy(x => x.score)?.name,
        candidates,
    });
});

app.Run();
