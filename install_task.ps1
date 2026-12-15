# Registers a Windows scheduled task that updates the wallpaper widget.
# Triggers (any of them can start it; it only does work once per day):
#   1. when you log on
#   2. when the laptop wakes from sleep or hibernate
#   3. when you unlock the screen
#   4. daily at 12:05 AM, and as soon as possible afterwards if the laptop was
#      asleep or off at that time (a safety net for when the other triggers miss)
#
# Put this file in the project root (next to pyproject.toml) and run:
#   powershell -ExecutionPolicy Bypass -File .\install_task.ps1

$TaskName = "DailyDhamma"
$Project  = $PSScriptRoot
$Python   = Join-Path $Project ".venv\Scripts\pythonw.exe"   # pythonw = no console window
$Script   = Join-Path $Project "core\set_widget.py"

if (-not (Test-Path $Python)) { throw "Not found: $Python  (run 'uv sync' in the project first)" }
if (-not (Test-Path $Script)) { throw "Not found: $Script" }

$cimNamespace = "Root/Microsoft/Windows/TaskScheduler"

# What to run
$action = New-ScheduledTaskAction `
    -Execute $Python `
    -Argument "`"$Script`"" `
    -WorkingDirectory $Project

# Trigger 1: at log on
$logon = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$logon.Delay = "PT15S"

# Trigger 2: wake from sleep/hibernate (System log, Power-Troubleshooter, event 1)
$eventClass = Get-CimClass -ClassName MSFT_TaskEventTrigger -Namespace $cimNamespace
$wake = New-CimInstance -CimClass $eventClass -ClientOnly
$wake.Enabled = $true
$wake.Delay = "PT15S"
$wake.Subscription = @"
<QueryList>
  <Query Id="0" Path="System">
    <Select Path="System">*[System[Provider[@Name='Microsoft-Windows-Power-Troubleshooter'] and EventID=1]]</Select>
  </Query>
</QueryList>
"@

# Trigger 3: unlock the workstation (8 = session unlock)
$stateClass = Get-CimClass -ClassName MSFT_TaskSessionStateChangeTrigger -Namespace $cimNamespace
$unlock = New-CimInstance -CimClass $stateClass -ClientOnly -Property @{
    StateChange = 8
    UserId      = "$env:USERDOMAIN\$env:USERNAME"
    Enabled     = $true
    Delay       = "PT5S"
}

# Trigger 4: daily safety net
$daily = New-ScheduledTaskTrigger -Daily -At "12:05AM"

# Settings: also run on battery, catch up on missed runs, give up after 5 minutes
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
    -Trigger @($logon, $wake, $unlock, $daily) `
    -Settings $settings `
    -Principal $principal `
    -Description "Shows the Dhammapada verse of the day on the desktop wallpaper." `
    -Force | Out-Null

$count = (Get-ScheduledTask -TaskName $TaskName).Triggers.Count
Write-Host "Task '$TaskName' installed with $count triggers: log on, wake, unlock, daily."
Write-Host "Test it now with:  Start-ScheduledTask -TaskName $TaskName"
