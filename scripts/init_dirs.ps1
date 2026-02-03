$paths = @(
    "tasks/pending",
    "tasks/in_progress",
    "tasks/done",
    "memory",
    "messages",
    "logs"
)

foreach ($p in $paths) {
    $full = Join-Path $PSScriptRoot $p
    if (-not (Test-Path $full)) {
        New-Item -ItemType Directory -Path $full | Out-Null
        Write-Host "Created $p"
    }
}
