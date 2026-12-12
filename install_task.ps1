# Registers a Windows scheduled task that updates the wallpaper widget:
#   - when you log on
#   - every time the laptop wakes from sleep or hibernate
#
# Put this file in the project root (next to pyproject.toml) and run:
#   powershell -ExecutionPolicy Bypass -File .\install_task.ps1

$TaskName = "DailyDhamma"
$Project  = $PSScriptRoot
$Python   = Join-Path $Project ".venv\Scripts\pythonw.exe"   # pythonw = no console window
$Script   = Join-Path $Project "core\set_widget.py"

if (-not (Test-Path $Python)) { throw "Not found: $Python  (run 'uv sync' in the project first)" }
if (-not (Test-Path $Script)) { throw "Not found: $Script" }

# What to run
$action = New-ScheduledTaskAction `
    -Execute $Python `
    -Argument "`"$Script`"" `
    -WorkingDirectory $Project

# Trigger 1: at log on (short delay so the desktop is ready)
$logon = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$logon.Delay = "PT10S"

# Trigger 2: wake from sleep/hibernate (System log, Power-Troubleshooter, event 1)
$eventClass = Get-CimClass -ClassName MSFT_TaskEventTrigger `
    -Namespace Root/Microsoft/Windows/TaskScheduler
$wake = New-CimInstance -CimClass $eventClass -ClientOnly
$wake.Enabled = $true
$wake.Delay = "PT10S"
$wake.Subscription = @"
<QueryList>
  <Query Id="0" Path="System">
    <Select Path="System">*[System[Provider[@Name='Microsoft-Windows-Power-Troubleshooter'] and EventID=1]]</Select>
  </Query>
</QueryList>
"@

# Settings: also run on battery, don't pile up duplicates, give up after 5 minutes
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 5)

# Run as you, only while you are logged on (needed to change your wallpaper)
$principal = New-ScheduledTaskPrincipal `
    -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $action `
    -Trigger @($logon, $wake) `
    -Settings $settings `
    -Principal $principal `
    -Description "Shows the Dhammapada verse of the day on the desktop wallpaper." `
    -Force | Out-Null

Write-Host "Task '$TaskName' installed. Triggers: log on, wake from sleep."
Write-Host "Test it now with:  Start-ScheduledTask -TaskName $TaskName"
