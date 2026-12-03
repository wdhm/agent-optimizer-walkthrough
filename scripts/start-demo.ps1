# One-click start: Azure login check -> status-api backend -> open the deck.
$ErrorActionPreference = 'Continue'
$root = Split-Path $PSScriptRoot -Parent
$subscription = 'd5425484-e245-4cba-b086-c5040bca6c5c'
$tenant = '60c1a427-0525-4943-951f-226ac14efab3'
$api = 'http://localhost:5179/api/optimizer'

function Step($msg) { Write-Host "`n>> $msg" -ForegroundColor Cyan }
function Test-Api { try { Invoke-RestMethod $api -TimeoutSec 20 } catch { $null } }

try {
    Step 'Checking Azure login'
    az account set --subscription $subscription 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host 'Not signed in to the demo tenant. A browser window will open for sign-in.'
        az login --tenant $tenant --output none
        az account set --subscription $subscription
        if ($LASTEXITCODE -ne 0) { throw 'Could not select the demo subscription.' }
    }
    Write-Host "OK: $(az account show --query user.name -o tsv)"

    Step 'Starting the status backend'
    if (Test-Api) {
        Write-Host 'Already running.'
    } else {
        $proj = Join-Path $root 'demo\status-api'
        Start-Process powershell -WindowStyle Minimized -ArgumentList @(
            '-NoProfile', '-NoExit', '-Command',
            "`$Host.UI.RawUI.WindowTitle = 'Agent Optimizer demo backend (close to stop)'; dotnet run --project '$proj'")
        $job = $null
        for ($i = 0; $i -lt 45 -and -not $job; $i++) { Start-Sleep 2; $job = Test-Api }
        if (-not $job) { throw 'Backend did not answer on port 5179. Check the minimized backend window.' }
        Write-Host "OK: job $($job.id) is $($job.status)"
    }

    Step 'Opening the deck'
    Start-Process (Join-Path $root 'deck\index.html')
    Write-Host "`nReady. Close the 'Agent Optimizer demo backend' window when you're done." -ForegroundColor Green
    Start-Sleep 4
} catch {
    Write-Host "`nFAILED: $_" -ForegroundColor Red
    Read-Host 'Press Enter to close'
    exit 1
}
