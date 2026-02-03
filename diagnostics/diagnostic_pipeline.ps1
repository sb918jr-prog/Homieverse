# ==========================================================
#   HOMIEVERSE OS — DIAGNOSTIC PIPELINE (PowerShell)
# ==========================================================

$Root = "F:\HomieverseAI\JarvisProject"
$Diag = Join-Path $Root "diagnostics"
$TraceLog = Join-Path $Diag "pipeline_trace.log"
$Baseline = Join-Path $Diag "baseline.json"

$Scripts = @{
    trace_analyzer   = "pipeline_trace_analyzer.py"
    latency_profiler = "pipeline_latency_profiler.py"
    failure_heatmap  = "pipeline_failure_heatmap.py"
    drift_detector   = "pipeline_drift_detector.py"
    drift_visualizer = "pipeline_drift_visualizer.py"
    mp4_batch        = "pipeline_drift_mp4_batch_generator.py"
}

function Write-Section($label, $color="Cyan") {
    $ts = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    Write-Host "`n=== $label ($ts) ===" -ForegroundColor $color
}

function Run-Step($label, $script, $args) {
    Write-Section $label "Yellow"
    try {
        & python $script @args
        Write-Host "[OK] $label" -ForegroundColor Green
    }
    catch {
        Write-Host "[ERROR] $label failed" -ForegroundColor Red
    }
}

Write-Host "`n===========================================================" -ForegroundColor Cyan
Write-Host "        HOMIEVERSE OS — FULL DIAGNOSTIC PIPELINE" -ForegroundColor Cyan
Write-Host "===========================================================`n" -ForegroundColor Cyan

if (!(Test-Path $TraceLog)) {
    Write-Host "[FATAL] Missing pipeline_trace.log at:" -ForegroundColor Red
    Write-Host "  $TraceLog"
    exit 1
}

Set-Location $Diag

# 1. Pipeline Trace Analyzer → current_signature.json
Run-Step "Pipeline Trace Analyzer" $Scripts.trace_analyzer @($TraceLog)

# 2. Latency Profiler → latency_summary.json
Run-Step "Latency Profiler" $Scripts.latency_profiler @($TraceLog)

# 3. Failure Heatmap → failure_heatmap.json
Run-Step "Failure Heatmap" $Scripts.failure_heatmap @($TraceLog)

# 4. Drift Detector → drift_summary.json
Run-Step "Drift Detector" $Scripts.drift_detector @($TraceLog, $Baseline)

# 5. Drift Visualizer → pipeline_drift.html
Run-Step "Drift Visualizer" $Scripts.drift_visualizer @($TraceLog, $Baseline)

# 6. MP4 Batch Generator → pipeline_drift.mp4
Run-Step "MP4 Batch Generator" $Scripts.mp4_batch @()

Write-Host "`n===========================================================" -ForegroundColor Cyan
Write-Host " DIAGNOSTIC PIPELINE COMPLETE — ARTIFACTS GENERATED:" -ForegroundColor Cyan
Write-Host "-----------------------------------------------------------" -ForegroundColor Cyan
Write-Host "  • current_signature.json"
Write-Host "  • latency_summary.json"
Write-Host "  • failure_heatmap.json"
Write-Host "  • drift_summary.json"
Write-Host "  • pipeline_drift.html"
Write-Host "  • pipeline_drift.mp4"
Write-Host "  • pipeline_trace.log (input)"
Write-Host "===========================================================`n" -ForegroundColor Cyan
