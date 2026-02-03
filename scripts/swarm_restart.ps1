Write-Host "=== HOMIEVERSE SWARM RESTART ===" -ForegroundColor Cyan

Write-Host "Stopping running bot processes..." -ForegroundColor Yellow
Get-Process python -ErrorAction SilentlyContinue | Where-Object {
    $_.Path -like "*python*" -and $_.MainWindowTitle -eq ""
} | Stop-Process -Force

Start-Sleep -Seconds 1
Write-Host "All bot processes stopped." -ForegroundColor Green

Write-Host "Restarting swarm..." -ForegroundColor Yellow
& ".\swarm_launch.ps1"

Write-Host "=== SWARM RESTART COMPLETE ===" -ForegroundColor Green
