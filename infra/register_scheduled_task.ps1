<#
Registers a Windows Task Scheduler job that runs the agent once a day.
Run this once from an elevated PowerShell prompt to install the task.
Re-run it after changing $TaskTime or $ProjectRoot to update the existing task.
#>

$TaskName = "JobMarketAgentDailyRun"
$ProjectRoot = "C:\AI-Projects\job-market-agent"
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$TaskTime = "08:00"

$action = New-ScheduledTaskAction `
    -Execute $PythonExe `
    -Argument "-m app.main" `
    -WorkingDirectory $ProjectRoot

$trigger = New-ScheduledTaskTrigger -Daily -At $TaskTime

$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -DontStopOnIdleEnd `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 30)

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Description "Runs the job-market-agent ingest/score/draft pipeline once a day." `
    -Force

Write-Host "Registered scheduled task '$TaskName' to run daily at $TaskTime."
Write-Host "View it in Task Scheduler, or run: Get-ScheduledTask -TaskName '$TaskName'"
