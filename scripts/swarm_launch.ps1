

Write-Host "=== HOMIEVERSE SWARM LAUNCHER ===" -ForegroundColor Cyan

$bots = @(
    "autonomy",
    "automation",
    "memory",
    "engineer",
    "api",
    "architect",
    "deployment",
    "debugger",
    "evaluator",
    "ui"
)

foreach ($bot in $bots) {
    Write-Host "Launching $bot..." -ForegroundColor Yellow
    Start-Process -FilePath "python" -ArgumentList "bots/$bot/main.py" -WindowStyle Minimized
    Start-Sleep -Milliseconds 300
}

Write-Host ""
Write-Host "Swarm launch complete. All bots should now be running." -ForegroundColor Green
