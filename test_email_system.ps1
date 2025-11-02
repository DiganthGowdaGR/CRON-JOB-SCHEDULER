# Email System Test
Write-Host ""
Write-Host "EMAIL SEND SYSTEM - COMPREHENSIVE TEST" -ForegroundColor Green
Write-Host ("=" * 70) -ForegroundColor Yellow

# Test 1: Send Real Email
Write-Host ""
Write-Host "TEST 1: SENDING REAL EMAIL" -ForegroundColor Cyan
Write-Host ("-" * 50) -ForegroundColor Gray
Write-Host "From: diganthgowdagr@gmail.com" -ForegroundColor White
Write-Host "To: dgowdagr@gmail.com" -ForegroundColor White
Write-Host "Subject: Hello from Cron Job Manager!" -ForegroundColor White

$emailResult = Invoke-RestMethod -Uri "http://localhost:8001/jobs/2/run" -Method POST
Write-Host "Email Status: $($emailResult.status.ToUpper())" -ForegroundColor Green
Write-Host "Delivery Time: $($emailResult.duration_seconds) seconds" -ForegroundColor Yellow
Write-Host "Recipients: $($emailResult.result_data.email_info.recipients_count)" -ForegroundColor Magenta

# Test 2: Check Email Job Details
Write-Host ""
Write-Host "TEST 2: EMAIL JOB CONFIGURATION" -ForegroundColor Cyan
Write-Host ("-" * 50) -ForegroundColor Gray
$emailJob = Invoke-RestMethod -Uri "http://localhost:8001/jobs/2" -Method GET
Write-Host "Job Name: $($emailJob.name)" -ForegroundColor White
Write-Host "Schedule: $($emailJob.cron_expression)" -ForegroundColor White
Write-Host "SMTP Server: $($emailJob.config.smtp_host):$($emailJob.config.smtp_port)" -ForegroundColor White
Write-Host "Active: $($emailJob.is_active)" -ForegroundColor White

# Test 3: List All Jobs
Write-Host ""
Write-Host "TEST 3: ALL ACTIVE JOBS" -ForegroundColor Cyan
Write-Host ("-" * 50) -ForegroundColor Gray
$jobs = Invoke-RestMethod -Uri "http://localhost:8001/jobs" -Method GET
foreach ($job in $jobs.jobs) {
    $icon = switch ($job.task_type) {
        "healthcheck" { "HEALTH" }
        "email_send" { "EMAIL" }
        "run_script" { "SCRIPT" }
        "fetch_api" { "API" }
        "cleanup" { "CLEANUP" }
        default { "JOB" }
    }
    $status = if ($job.is_active) { "ACTIVE" } else { "INACTIVE" }
    Write-Host "  $icon ID: $($job.id) | $($job.name) | $status" -ForegroundColor White
}

Write-Host ""
Write-Host "EMAIL SYSTEM TEST COMPLETED!" -ForegroundColor Green
Write-Host "Check dgowdagr@gmail.com inbox for the test email!" -ForegroundColor Blue
Write-Host ("=" * 70) -ForegroundColor Yellow
Write-Host ""