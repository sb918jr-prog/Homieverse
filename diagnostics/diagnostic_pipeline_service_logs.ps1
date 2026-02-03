# ==========================================================
#   HOMIEVERSE OS — DIAGNOSTIC PIPELINE SERVICE LOG STREAM
#   Live tail of Windows Event Log for the service
# ==========================================================

$ServiceName = "HomieverseDiagnosticDaemon"

Write-Host "`n===========================================================" -ForegroundColor Cyan
Write-Host "   HOMIEVERSE OS — DIAGNOSTIC PIPELINE SERVICE LOG STREAM" -ForegroundColor Cyan
Write-Host "===========================================================`n" -ForegroundColor Cyan
Write-Host "Streaming logs for service: $ServiceName" -ForegroundColor Yellow
Write-Host "Press Ctrl+C to stop.`n"

# Track last record ID so we only show new entries
$lastRecord = (Get-EventLog -LogName Application -Source $ServiceName -Newest 1 -ErrorAction SilentlyContinue).Index

if (-not $lastRecord) {
    $lastRecord = 0
}

while ($true) {
    try {
        $entries = Get-EventLog -LogName Application -Source $ServiceName -Newest 20 |
                   Where-Object { $_.Index -gt $lastRecord } |
                   Sort-Object Index

        foreach ($e in $entries) {
            $color = "White"
            if ($e.EntryType -eq "Error") { $color = "Red" }
            elseif ($e.EntryType -eq "Warning") { $color = "Yellow" }
            elseif ($e.EntryType -eq "Information") { $color = "Green" }

            Write-Host ("[{0}] {1}: {2}" -f $e.TimeGenerated, $e.EntryType, $e.Message) -ForegroundColor $color
            $lastRecord = $e.Index
        }
    }
    catch {
        Write-Host "[ERROR] Unable to read event log." -ForegroundColor Red
    }

    Start-Sleep -Milliseconds 500
}
