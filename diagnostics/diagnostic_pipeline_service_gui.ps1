# ==========================================================
#   HOMIEVERSE OS — DIAGNOSTIC PIPELINE SERVICE CONTROL PANEL
#   WPF GUI: Start / Stop / Restart + Live Logs
# ==========================================================

Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase

$ServiceName = "HomieverseDiagnosticDaemon"

# ---------------- XAML UI ----------------
[xml]$xaml = @"
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="HomieverseOS Diagnostic Service Control"
        Height="600" Width="900"
        Background="#11131a" Foreground="#e5e5e5"
        WindowStartupLocation="CenterScreen">
  <Grid Margin="10">
    <Grid.RowDefinitions>
      <RowDefinition Height="Auto"/>
      <RowDefinition Height="Auto"/>
      <RowDefinition Height="*"/>
    </Grid.RowDefinitions>

    <StackPanel Orientation="Horizontal" Grid.Row="0" Margin="0,0,0,8">
      <TextBlock Text="Service:" FontSize="14" Margin="0,0,6,0"/>
      <TextBlock x:Name="ServiceNameText" FontSize="14" FontWeight="Bold"/>
      <TextBlock Text="   Status:" FontSize="14" Margin="16,0,6,0"/>
      <TextBlock x:Name="StatusText" FontSize="14" FontWeight="Bold"/>
      <TextBlock Text="   Uptime:" FontSize="14" Margin="16,0,6,0"/>
      <TextBlock x:Name="UptimeText" FontSize="14" FontWeight="Bold"/>
    </StackPanel>

    <StackPanel Orientation="Horizontal" Grid.Row="1" Margin="0,0,0,8">
      <Button x:Name="StartButton"   Content="Start"   Width="80" Margin="0,0,8,0"/>
      <Button x:Name="StopButton"    Content="Stop"    Width="80" Margin="0,0,8,0"/>
      <Button x:Name="RestartButton" Content="Restart" Width="80" Margin="0,0,8,0"/>
      <Button x:Name="RefreshButton" Content="Refresh" Width="80" Margin="0,0,8,0"/>
    </StackPanel>

    <Grid Grid.Row="2">
      <Grid.RowDefinitions>
        <RowDefinition Height="Auto"/>
        <RowDefinition Height="*"/>
      </Grid.RowDefinitions>

      <TextBlock Text="Live Logs" FontSize="14" Margin="0,0,0,4"/>

      <ScrollViewer Grid.Row="1" VerticalScrollBarVisibility="Auto" Background="#0b0c10">
        <TextBox x:Name="LogText"
                 FontFamily="Consolas"
                 FontSize="12"
                 Background="#0b0c10"
                 Foreground="#e5e5e5"
                 IsReadOnly="True"
                 TextWrapping="Wrap"
                 AcceptsReturn="True"
                 BorderThickness="0"/>
      </ScrollViewer>
    </Grid>
  </Grid>
</Window>
"@

$reader = New-Object System.Xml.XmlNodeReader $xaml
$window = [Windows.Markup.XamlReader]::Load($reader)

# Get controls
$ServiceNameText = $window.FindName("ServiceNameText")
$StatusText      = $window.FindName("StatusText")
$UptimeText      = $window.FindName("UptimeText")
$StartButton     = $window.FindName("StartButton")
$StopButton      = $window.FindName("StopButton")
$RestartButton   = $window.FindName("RestartButton")
$RefreshButton   = $window.FindName("RefreshButton")
$LogText         = $window.FindName("LogText")

$ServiceNameText.Text = $ServiceName

# ---------------- Helpers ----------------
function Get-ServiceStatusInfo {
    $svc = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
    if (-not $svc) {
        return [pscustomobject]@{
            Exists = $false
            Status = "Not Installed"
            Uptime = ""
        }
    }

    $uptimeStr = ""
    if ($svc.Status -eq "Running") {
        try {
            $wmi = Get-WmiObject Win32_Service -Filter "Name='$ServiceName'"
            if ($wmi.Started) {
                $startDT = [Management.ManagementDateTimeConverter]::ToDateTime($wmi.Started)
                $uptime = (Get-Date) - $startDT
                $uptimeStr = [string]::Format("{0:%d}d {0:%h}h {0:%m}m {0:%s}s", $uptime)
            }
        } catch {}
    }

    [pscustomobject]@{
        Exists = $true
        Status = $svc.Status.ToString()
        Uptime = $uptimeStr
    }
}

function Refresh-Status {
    $info = Get-ServiceStatusInfo
    $StatusText.Text = $info.Status
    $UptimeText.Text = $info.Uptime

    switch ($info.Status) {
        "Running" { $StatusText.Foreground = "LightGreen" }
        "Stopped" { $StatusText.Foreground = "Tomato" }
        default   { $StatusText.Foreground = "Gold" }
    }
}

$global:LastRecord = 0

function Init-LogState {
    try {
        $last = Get-EventLog -LogName Application -Source $ServiceName -Newest 1 -ErrorAction SilentlyContinue
        if ($last) { $global:LastRecord = $last.Index } else { $global:LastRecord = 0 }
    } catch {
        $global:LastRecord = 0
    }
}

function Append-Logs {
    try {
        $entries = Get-EventLog -LogName Application -Source $ServiceName -Newest 20 -ErrorAction SilentlyContinue |
                   Where-Object { $_.Index -gt $global:LastRecord } |
                   Sort-Object Index

        foreach ($e in $entries) {
            $line = "[{0}] {1}: {2}" -f $e.TimeGenerated, $e.EntryType, $e.Message
            $LogText.AppendText($line + "`r`n")
            $global:LastRecord = $e.Index
        }

        $LogText.ScrollToEnd()
    } catch {}
}

# ---------------- Button handlers ----------------
$StartButton.Add_Click({
    try {
        Start-Service -Name $ServiceName -ErrorAction Stop
    } catch {}
    Start-Sleep -Milliseconds 500
    Refresh-Status
})

$StopButton.Add_Click({
    try {
        Stop-Service -Name $ServiceName -ErrorAction Stop
    } catch {}
    Start-Sleep -Milliseconds 500
    Refresh-Status
})

$RestartButton.Add_Click({
    try {
        Restart-Service -Name $ServiceName -ErrorAction Stop
    } catch {}
    Start-Sleep -Milliseconds 800
    Refresh-Status
})

$RefreshButton.Add_Click({
    Refresh-Status
    Init-LogState
    Append-Logs
})

# ---------------- Timers ----------------
$timerStatus = New-Object System.Windows.Threading.DispatcherTimer
$timerStatus.Interval = [TimeSpan]::FromSeconds(3)
$timerStatus.Add_Tick({ Refresh-Status })

$timerLogs = New-Object System.Windows.Threading.DispatcherTimer
$timerLogs.Interval = [TimeSpan]::FromMilliseconds(700)
$timerLogs.Add_Tick({ Append-Logs })

# ---------------- Init + Run ----------------
Refresh-Status
Init-LogState
Append-Logs

$timerStatus.Start()
$timerLogs.Start()

$window.ShowDialog() | Out-Null
