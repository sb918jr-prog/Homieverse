# ================================
#  HomieverseAI Swarm Status
# ================================

$BotNames = @(
    "architect",
    "engineer",
    "debugger",
    "automation",
    "deployment",
    "memory",
    "evaluator",
    "autonomy"
)

Write-Host "`n=== HOMIEVERSE SWARM STATUS ===`n"

$python = Get-Process python -ErrorAction SilentlyContinue

if (!$python) {
    Write-Host "No Python processes running."
    exit
}

foreach ($bot in $BotNames) {
    $match = $python | Where-Object { $_.CommandLine -match $bot }

    if ($match) {
        $pid = $match.Id

        try {
            $start = $match.StartTime
            $uptime = (Get-Date) - $start
            $uptimeText = $uptime.ToString()
        }
        catch {
            $uptimeText = "unknown"
        }

        Write-Host "$bot : RUNNING (PID $pid, Uptime $uptimeText)"
    }
    else {
        Write-Host "$bot : NOT RUNNING" -ForegroundColor Yellow
    }
}

Write-Host ""
