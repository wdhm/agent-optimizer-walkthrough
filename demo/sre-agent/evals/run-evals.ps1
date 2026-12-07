# Runs each eval N times against the deployed agent and prints the average pass rate.
# Averaging repeated runs smooths out noise from the agent and the LLM judge.
# Usage (from demo/sre-agent): pwsh evals/run-evals.ps1 -Label baseline
param(
    [string]$Label = "run",
    [int]$Repeat = 3,
    [string[]]$Evals = @("sre-criteria", "sre-validation", "sre-holdout")
)

$results = @()
foreach ($k in 1..$Repeat) {
    $jobs = foreach ($e in $Evals) {
        Start-Job -ArgumentList $PWD.Path, $e, $k, $Label -ScriptBlock {
            param($dir, $eval, $k, $label)
            Set-Location $dir
            $out = azd ai eval run start --eval $eval --name "$label-$eval-$k" --wait --no-prompt 2>&1 | Out-String
            foreach ($line in $out -split "`n") {
                if ($line -match '^(sre-rubric|task_level_rubric)\s+(\d+)\s+(\d+)\s+\d+\s+(\d+)') {
                    [pscustomobject]@{ Eval = $eval; Run = $k; Evaluator = $Matches[1]
                        Pass = [int]$Matches[2]; Fail = [int]$Matches[3]; Error = [int]$Matches[4] }
                }
            }
        }
    }
    $results += $jobs | Wait-Job | Receive-Job
    $jobs | Remove-Job
}

$results | Format-Table Eval, Run, Evaluator, Pass, Fail, Error -AutoSize
$results | Group-Object Eval, Evaluator | ForEach-Object {
    $p = ($_.Group | Measure-Object Pass -Sum).Sum
    $f = ($_.Group | Measure-Object Fail -Sum).Sum
    $err = ($_.Group | Measure-Object Error -Sum).Sum
    $rates = $_.Group | ForEach-Object { if ($_.Pass + $_.Fail) { 100 * $_.Pass / ($_.Pass + $_.Fail) } }
    [pscustomobject]@{
        Eval = $_.Group[0].Eval; Evaluator = $_.Group[0].Evaluator
        AvgPassRate = "{0:N0}%" -f (100 * $p / [Math]::Max(1, $p + $f))
        Min = "{0:N0}%" -f ($rates | Measure-Object -Minimum).Minimum
        Max = "{0:N0}%" -f ($rates | Measure-Object -Maximum).Maximum
        Errors = $err
    }
} | Format-Table -AutoSize
