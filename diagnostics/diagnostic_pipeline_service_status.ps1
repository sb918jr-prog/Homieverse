# ==========================================================
#   HOMIEVERSE OS — DIAGNOSTIC PIPELINE SERVICE STATUS
# ==========================================================

$ServiceName = "HomieverseDiagnosticDaemon"

Write-Host "`n===========================================================" -ForegroundColor Cyan
Write-Host "   HOMIEVERSE OS — DIAGNOSTIC PIPELINE SERVICE STATUS" -ForegroundColor Cyan
Write-Host "===========================================================`n" -ForegroundColor Cyan

# Check if service exists
$svc = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue

if (-not $svc) {
    Write-Host "Service not installed: $ServiceName" -ForegroundColor Red
    exit
}

# Display basic status
Write-Host "Service Name: $ServiceName"
Write-Host "Status:       $($svc.Status)" -ForegroundColor Yellow

# If running, compute uptime
if ($svc.Status -eq "Running") {
    try {
        $proc = Get-WmiObject Win32_Service -Filter "Name='$ServiceName'"
        $startTime = $proc.Started -and $proc.StartMode -ne $null

        if ($proc.Started) {
            $start = $proc.Started
            $startDT = [Management.ManagementDateTimeConverter]::ToDateTime($start)
            $uptime = (Get-Date) - $startDT

            Write-Host "Uptime:       $([string]::Format("{0:%d}d {0:%h}h {0:%m}m {0:%s}s", $uptime))" -ForegroundColor Green
            Write-Host "Started At:   $startDT"
        }
    }
    catch {
        Write-Host "Unable to determine uptime." -ForegroundColor Red
    }
}

# Show last 10 Event Log entries for this service
Write-Host "`nRecent Log Entries:" -ForegroundColor Cyan
try {
    Get-EventLog -LogName Application -Source $ServiceName -Newest 10 |
        Select-Object TimeGenerated, EntryType, Message |
        Format-Table -AutoSize
}
catch {
    Write-Host "No event log entries found for this service." -ForegroundColor DarkYellow
}

Write-Host "`n===========================================================" -ForegroundColor Cyan
