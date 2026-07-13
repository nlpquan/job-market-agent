<#
Removes the scheduled task created by register_scheduled_task.ps1.
#>

$TaskName = "JobMarketAgentDailyRun"

Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
Write-Host "Removed scheduled task '$TaskName'."
