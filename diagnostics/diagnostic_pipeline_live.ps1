# ==========================================================
#   HOMIEVERSE OS — LIVE DIAGNOSTIC WATCHER
#   Re-runs diagnostics whenever pipeline_trace.log changes
# ==========================================================

$Root = "F:\HomieverseAI\JarvisProject"
$Diag  = Join-Path $Root "diagnostics"
$Trace = Join-Path $Diag  "pipeline_trace.log"
$Pipeline = Join-Path $Diag "diagnostic_pipeline.py"

if (!(Test-Path $Trace)) {
    Write-Host "[FATAL] pipeline_trace.log not found at:" -ForegroundColor Red
    Write-Host "  $Trace"
    exit 1
}

Write-Host "`n===========================================================" -ForegroundColor Cyan
Write-Host "   HOMIEVERSE OS — LIVE DIAGNOSTIC WATCHER (File Monitor)" -ForegroundColor Cyan
Write-Host "===========================================================`n" -ForegroundColor Cyan
Write-Host "Watching:" -ForegroundColor Yellow
Write-Host "  $Trace`n"

# Track last write time
$lastWrite = (Get-Item $Trace).LastWriteTime

function Run-Diagnostics {
    Write-Host "`n>>> Change detected — running diagnostics..." -ForegroundColor Green
    try {
        & python $Pipeline
        Write-Host ">>> Diagnostics complete." -ForegroundColor Green
    }
    catch {
        Write-Host "[ERROR] Diagnostic pipeline failed." -ForegroundColor Red
    }
}

# Initial run
Run-Diagnostics

# Live watch loop
while ($true) {
    Start-Sleep -Milliseconds 500

    $currentWrite = (Get-Item $Trace).LastWriteTime

    if ($currentWrite -ne $lastWrite) {
        $lastWrite = $currentWrite
        Run-Diagnostics
    }
}
