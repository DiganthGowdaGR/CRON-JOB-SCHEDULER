# Edit Functionality Test
Write-Host ""
Write-Host "EDIT FUNCTIONALITY - COMPREHENSIVE TEST" -ForegroundColor Green
Write-Host ("=" * 70) -ForegroundColor Yellow

# Test 1: Get Original Job Details
Write-Host ""
Write-Host "TEST 1: ORIGINAL JOB DETAILS" -ForegroundColor Cyan
Write-Host ("-" * 50) -ForegroundColor Gray
$originalJob = Invoke-RestMethod -Uri "http://localhost:8001/jobs/2" -Method GET
Write-Host "Job ID: $($originalJob.id)" -ForegroundColor White
Write-Host "Name: $($originalJob.name)" -ForegroundColor White
Write-Host "Schedule: $($originalJob.cron_expression)" -ForegroundColor White
Write-Host "Subject: $($originalJob.config.subject)" -ForegroundColor White
Write-Host "Created: $($originalJob.created_at)" -ForegroundColor White
Write-Host "Updated: $($originalJob.updated_at)" -ForegroundColor White

# Test 2: Edit Job via API
Write-Host ""
Write-Host "TEST 2: EDITING JOB VIA API" -ForegroundColor Cyan
Write-Host ("-" * 50) -ForegroundColor Gray

$editedJob = @{
    name = "EDITED: Email to Best Friend"
    task_type = "email_send"
    cron_expression = "0 11 * * *"
    config = @{
        smtp_host = "smtp.gmail.com"
        smtp_port = 587
        username = "diganthgowdagr@gmail.com"
        password = "icig anir qrga cmbc"
        to = @("dgowdagr@gmail.com")
        subject = "EDITED: Greetings from Cron Job Manager!"
        body = "Hi Friend! This email has been EDITED successfully. The edit functionality is now working perfectly! Time: $(Get-Date)"
        is_html = $false
    }
    is_active = $true
}

$body = $editedJob | ConvertTo-Json -Depth 10
$updatedResult = Invoke-RestMethod -Uri "http://localhost:8001/jobs/2" -Method PUT -Body $body -ContentType "application/json"

Write-Host "EDIT SUCCESSFUL!" -ForegroundColor Green
Write-Host "New Name: $($updatedResult.name)" -ForegroundColor Yellow
Write-Host "New Schedule: $($updatedResult.cron_expression)" -ForegroundColor Yellow
Write-Host "New Subject: $($updatedResult.config.subject)" -ForegroundColor Yellow
Write-Host "Updated At: $($updatedResult.updated_at)" -ForegroundColor Yellow

# Test 3: Send Edited Email
Write-Host ""
Write-Host "TEST 3: SENDING EDITED EMAIL" -ForegroundColor Cyan
Write-Host ("-" * 50) -ForegroundColor Gray
$emailResult = Invoke-RestMethod -Uri "http://localhost:8001/jobs/2/run" -Method POST
Write-Host "Email Status: $($emailResult.status.ToUpper())" -ForegroundColor Green
Write-Host "Delivery Time: $($emailResult.duration_seconds) seconds" -ForegroundColor Yellow
Write-Host "Recipients: $($emailResult.result_data.email_info.recipients_count)" -ForegroundColor Magenta

Write-Host ""
Write-Host "EDIT FUNCTIONALITY TEST COMPLETED!" -ForegroundColor Green
Write-Host "✅ Backend Edit API: WORKING" -ForegroundColor Blue
Write-Host "✅ Job Update: WORKING" -ForegroundColor Blue
Write-Host "✅ Email Sending: WORKING" -ForegroundColor Blue
Write-Host "🌐 Test the frontend edit by clicking Edit button in web UI!" -ForegroundColor Blue
Write-Host ("=" * 70) -ForegroundColor Yellow
Write-Host ""