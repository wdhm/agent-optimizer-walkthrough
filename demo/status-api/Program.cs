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
// DefaultAzureCredential does not cache Azure CLI tokens (each call spawns `az`), so reuse until near expiry.
AccessToken cached = default;
var tokenLock = new SemaphoreSlim(1, 1);
async Task<AccessToken> Token(CancellationToken ct)
{
    await tokenLock.WaitAsync(ct);
    try
    {
        if (cached.ExpiresOn < DateTimeOffset.UtcNow.AddMinutes(5)) cached = await credential.GetTokenAsync(scope, ct);
        return cached;
    }
    finally { tokenLock.Release(); }
}

async Task<JsonNode?> Get(HttpClient http, string path, CancellationToken ct)
{
    var token = await Token(ct);
    var sep = path.Contains('?') ? '&' : '?';
    using var req = new HttpRequestMessage(HttpMethod.Get, $"{project}/agent_optimization_jobs{path}{sep}api-version=v1");
    req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token.Token);
    using var res = await http.SendAsync(req, ct);
    res.EnsureSuccessStatusCode();
    return JsonNode.Parse(await res.Content.ReadAsStringAsync(ct));
}

async Task<string?> ResolveJob(HttpClient http, string? job, CancellationToken ct) => job ?? configuredJob
    ?? (await Get(http, "?limit=1&order=desc", ct))?["data"]?[0]?["id"]?.GetValue<string>();

app.MapGet("/api/optimizer", async (string? job, IHttpClientFactory factory, CancellationToken ct) =>
{
    var http = factory.CreateClient();
    var jobId = await ResolveJob(http, job, ct);
    if (jobId is null) return Results.NotFound(new { error = "No optimization jobs in this project." });

    var jp = $"/{Uri.EscapeDataString(jobId)}";
    var both = await Task.WhenAll(Get(http, jp, ct), Get(http, $"{jp}/candidates?limit=100&order=asc", ct));
    var (j, c) = (both[0], both[1]);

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

// GET /api/diff[?job=&candidate=<name|id>]: baseline vs candidate (default: best score) as line diffs.
app.MapGet("/api/diff", async (string? job, string? candidate, IHttpClientFactory factory, CancellationToken ct) =>
{
    var http = factory.CreateClient();
    var jobId = await ResolveJob(http, job, ct);
    if (jobId is null) return Results.NotFound(new { error = "No optimization jobs in this project." });
    var jobPath = $"/{Uri.EscapeDataString(jobId)}";

    var list = (await Get(http, $"{jobPath}/candidates?limit=100&order=asc", ct))?["data"]?.AsArray() ?? [];
    double? Score(JsonNode? x) => x?["evaluation"]?["score"]?.GetValue<double>();
    string? Str(JsonNode? x, string key) => x?[key]?.GetValue<string>();
    var baseline = list.FirstOrDefault(x => Str(x, "name") == "baseline");
    var target = candidate is null
        ? list.Where(x => Str(x, "name") != "baseline" && Score(x) is not null).MaxBy(Score)
        : list.FirstOrDefault(x => Str(x, "name") == candidate || Str(x, "candidate_id") == candidate);
    if (baseline is null || target is null) return Results.NotFound(new { error = "Baseline or candidate not found." });

    async Task<JsonNode?> Config(JsonNode c)
    {
        var id = Uri.EscapeDataString(Str(c, "candidate_id")!);
        var files = (await Get(http, $"{jobPath}/candidates/{id}", ct))?["files"]?.AsArray() ?? [];
        var path = files.Where(f => Str(f, "type") == "config").Select(f => Str(f, "path")).FirstOrDefault() ?? "config.json";
        return await Get(http, $"{jobPath}/files?candidate_id={id}&path={Uri.EscapeDataString(path)}", ct);
    }
    var configs = await Task.WhenAll(Config(baseline), Config(target));
    var (before, after) = (configs[0], configs[1]);

    var sections = new[] { "instructions", "skills", "tools", "model" }.Select(key =>
    {
        var lines = Diff.Lines(Diff.Text(key, before?[key]), Diff.Text(key, after?[key]));
        return new
        {
            key,
            added = lines.Count(l => l.op == "+"),
            removed = lines.Count(l => l.op == "-"),
            lines,
        };
    }).ToList();

    return Results.Ok(new
    {
        job = jobId,
        baseline = new { name = "baseline", score = Score(baseline) },
        candidate = new
        {
            name = Str(target, "name"),
            id = Str(target, "candidate_id"),
            score = Score(target),
            strategy = string.Join(", ", (target["output"]?["mutations"]?.AsArray() ?? [])
                .Select(m => m?["type"]?.GetValue<string>()).OrderBy(t => t)),
        },
        sections,
    });
});

app.Run();

static class Diff
{
    // Candidate configs may hold JSON-encoded strings (e.g. instructions, skills); unwrap them.
    static JsonNode? Unwrap(JsonNode? n)
    {
        if (n is JsonValue v && v.TryGetValue<string>(out var s) && s.TrimStart() is ['"' or '[' or '{', ..])
        {
            try { return Unwrap(JsonNode.Parse(s)); } catch (System.Text.Json.JsonException) { }
        }
        return n;
    }

    public static string Text(string key, JsonNode? raw)
    {
        var n = Unwrap(raw);
        if (n is JsonValue v) return v.ToString();
        if (n is not JsonArray arr) return "";
        return key switch
        {
            "skills" => string.Join("\n\n", arr.Select(s =>
                $"## {s?["name"]}\n{s?["description"]}\n\n{s?["body"]}".TrimEnd())),
            "tools" => string.Join("\n", arr.Select(t => t?["function"] ?? t).Select(f =>
                $"{f?["name"]}: {f?["description"]}" + string.Concat(
                    (f?["parameters"]?["properties"]?.AsObject() ?? []).Select(p => $"\n  - {p.Key}: {p.Value?["description"]}")))),
            _ => n.ToJsonString(),
        };
    }

    // Plain LCS line diff; configs are small (< a few hundred lines).
    public record Line(string op, string text);

    public static List<Line> Lines(string a, string b)
    {
        var x = a.Replace("\r", "").Split('\n');
        var y = b.Replace("\r", "").Split('\n');
        var lcs = new int[x.Length + 1, y.Length + 1];
        for (var i = x.Length - 1; i >= 0; i--)
            for (var j = y.Length - 1; j >= 0; j--)
                lcs[i, j] = x[i] == y[j] ? lcs[i + 1, j + 1] + 1 : Math.Max(lcs[i + 1, j], lcs[i, j + 1]);
        var result = new List<Line>();
        int p = 0, q = 0;
        while (p < x.Length || q < y.Length)
        {
            if (p < x.Length && q < y.Length && x[p] == y[q]) { result.Add(new(" ", x[p])); p++; q++; }
            else if (p < x.Length && (q == y.Length || lcs[p + 1, q] >= lcs[p, q + 1])) result.Add(new("-", x[p++]));
            else result.Add(new("+", y[q++]));
        }
        return result;
    }
}
