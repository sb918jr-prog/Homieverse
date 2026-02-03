# ==========================================================
#   HOMIEVERSE OS — DIAGNOSTIC SERVICE AUTO‑RECOVERY DAEMON
#   Self‑healing supervisor that restarts the service if it
#   stops, crashes, or becomes unresponsive.
# ==========================================================

$ServiceName = "HomieverseDiagnosticDaemon"
$CheckIntervalSeconds = 5

Write-Host "`n===========================================================" -ForegroundColor Cyan
Write-Host "   HOMIEVERSE OS — DIAGNOSTIC SERVICE AUTO‑RECOVERY" -ForegroundColor Cyan
Write-Host "===========================================================`n" -ForegroundColor Cyan
Write-Host "Monitoring service: $ServiceName" -ForegroundColor Yellow
Write-Host "Check interval: $CheckIntervalSeconds seconds`n"
Write-Host "Press Ctrl+C to stop.`n"

function Get-ServiceStatusSafe {
    try {
        return Get-Service -Name $ServiceName -ErrorAction Stop
    }
    catch {
        return $null
    }
}

function Restart-ServiceSafe {
    Write-Host "[AutoRecover] Restarting service..." -ForegroundColor Yellow
    try {
        Restart-Service -Name $ServiceName -ErrorAction Stop
        Write-Host "[AutoRecover] Service restarted successfully." -ForegroundColor Green
    }
    catch {
        Write-Host "[AutoRecover] Restart failed, attempting full start..." -ForegroundColor Red
        try {
            Start-Service -Name $ServiceName -ErrorAction Stop
            Write-Host "[AutoRecover] Service started successfully." -ForegroundColor Green
        }
        catch {
            Write-Host "[AutoRecover] Unable to start service." -ForegroundColor Red
        }
    }
}

while ($true) {
    $svc = Get-ServiceStatusSafe

    if (-not $svc) {
        Write-Host "[AutoRecover] Service not installed or inaccessible." -ForegroundColor Red
    }
    else {
        switch ($svc.Status) {
            "Running" {
                # Service is healthy
                Write-Host "[OK] Service running." -ForegroundColor Green
            }
            "Stopped" {
                Write-Host "[WARN] Service stopped — triggering recovery." -ForegroundColor Yellow
                Restart-ServiceSafe
            }
            "Paused" {
                Write-Host "[WARN] Service paused — attempting restart." -ForegroundColor Yellow
                Restart-ServiceSafe
            }
            default {
                Write-Host "[WARN] Service in unexpected state: $($svc.Status)" -ForegroundColor Yellow
                Restart-ServiceSafe
            }
        }
    }

    Start-Sleep -Seconds $CheckIntervalSeconds
}
