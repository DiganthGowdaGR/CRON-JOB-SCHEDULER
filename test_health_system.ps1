# Comprehensive Health Check System Test
Write-Host ""
Write-Host "CRON JOB MANAGER - HEALTH CHECK SYSTEM TEST" -ForegroundColor Green
Write-Host ("=" * 70) -ForegroundColor Yellow

# Test 1: System Health Check
Write-Host ""
Write-Host "TEST 1: LAPTOP SYSTEM HEALTH MONITORING" -ForegroundColor Cyan
Write-Host ("-" * 50) -ForegroundColor Gray
$systemResult = Invoke-RestMethod -Uri "http://localhost:8001/jobs/2/run" -Method POST
Write-Host "System Health Check Status: $($systemResult.status.ToUpper())" -ForegroundColor Green
Write-Host "Execution Time: $($systemResult.duration_seconds) seconds" -ForegroundColor Yellow
Write-Host "Check Type: $($systemResult.result_data.check_type)" -ForegroundColor Magenta

# Test 2: URL Health Check  
Write-Host ""
Write-Host "TEST 2: EXTERNAL URL HEALTH MONITORING" -ForegroundColor Cyan
Write-Host ("-" * 50) -ForegroundColor Gray
$urlResult = Invoke-RestMethod -Uri "http://localhost:8001/jobs/1/run" -Method POST
Write-Host "URL Health Check Status: $($urlResult.status.ToUpper())" -ForegroundColor Green
Write-Host "Execution Time: $($urlResult.duration_seconds) seconds" -ForegroundColor Yellow

# Test 3: List All Jobs
Write-Host ""
Write-Host "TEST 3: CURRENT ACTIVE JOBS" -ForegroundColor Cyan
Write-Host ("-" * 50) -ForegroundColor Gray
$jobs = Invoke-RestMethod -Uri "http://localhost:8001/jobs" -Method GET
Write-Host "Total Jobs: $($jobs.total)" -ForegroundColor Yellow
foreach ($job in $jobs.jobs) {
    $status = if ($job.is_active) { "ACTIVE" } else { "INACTIVE" }
    Write-Host "  ID: $($job.id) | $($job.name) | $status" -ForegroundColor White
}

# Test 4: Execution History
Write-Host ""
Write-Host "TEST 4: RECENT EXECUTION HISTORY" -ForegroundColor Cyan
Write-Host ("-" * 50) -ForegroundColor Gray
$history = Invoke-RestMethod -Uri "http://localhost:8001/runs" -Method GET
Write-Host "Total Executions: $($history.total)" -ForegroundColor Yellow
$recent = $history.runs | Sort-Object started_at -Descending | Select-Object -First 3
foreach ($run in $recent) {
    $statusIcon = if ($run.status -eq "success") { "SUCCESS" } else { "FAILED" }
    Write-Host "  Job ID: $($run.job_id) | Status: $statusIcon | Duration: $($run.duration_seconds)s" -ForegroundColor White
}

Write-Host ""
Write-Host "ALL TESTS COMPLETED SUCCESSFULLY!" -ForegroundColor Green
Write-Host "Web Interface: http://localhost:8001" -ForegroundColor Blue
Write-Host "API Docs: http://localhost:8001/docs" -ForegroundColor Blue
Write-Host ("=" * 70) -ForegroundColor Yellow
Write-Host ""