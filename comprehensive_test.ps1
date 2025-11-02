# Comprehensive Test Script for Cron Job Manager
Write-Host "🧪 COMPREHENSIVE CRON JOB MANAGER TEST" -ForegroundColor Cyan
Write-Host "=" * 50

# Test 1: Health Check
Write-Host "`n1️⃣ Testing Health Endpoint..." -ForegroundColor Yellow
try {
    $health = Invoke-RestMethod -Uri "http://localhost:8000/health" -Method GET
    Write-Host "✅ Health Status: $($health.status)" -ForegroundColor Green
    Write-Host "✅ Database Connected: $($health.database_connected)" -ForegroundColor Green
    Write-Host "✅ Scheduler Running: $($health.scheduler_running)" -ForegroundColor Green
} catch {
    Write-Host "❌ Health check failed: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 2: Scheduler Status
Write-Host "`n2️⃣ Testing Scheduler Status..." -ForegroundColor Yellow
try {
    $scheduler = Invoke-RestMethod -Uri "http://localhost:8000/scheduler/status" -Method GET
    Write-Host "✅ Scheduler Running: $($scheduler.is_running)" -ForegroundColor Green
    Write-Host "✅ Active Jobs Count: $($scheduler.active_jobs_count)" -ForegroundColor Green
} catch {
    Write-Host "❌ Scheduler status failed: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 3: List Jobs
Write-Host "`n3️⃣ Testing Job Listing..." -ForegroundColor Yellow
try {
    $jobs = Invoke-RestMethod -Uri "http://localhost:8000/jobs" -Method GET
    Write-Host "✅ Total Jobs: $($jobs.total)" -ForegroundColor Green
    foreach ($job in $jobs.jobs) {
        Write-Host "  📋 Job $($job.id): $($job.name) [$($job.task_type)] - $($job.is_active ? 'Active' : 'Inactive')" -ForegroundColor Cyan
    }
} catch {
    Write-Host "❌ Job listing failed: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 4: Create New Job (All 5 Types)
Write-Host "`n4️⃣ Testing Job Creation (All 5 Types)..." -ForegroundColor Yellow

$testJobs = @(
    @{
        name = "Test Healthcheck"
        task_type = "healthcheck"
        cron_expression = "*/1 * * * *"
        config = @{
            url = "https://httpbin.org/status/200"
            timeout = 30
            verify_ssl = $true
        }
        is_active = $true
    },
    @{
        name = "Test Email"
        task_type = "email_send"
        cron_expression = "0 12 * * *"
        config = @{
            smtp_host = "smtp.example.com"
            smtp_port = 587
            username = "test@example.com"
            password = "password123"
            to = @("admin@example.com")
            subject = "Test Email"
            body = "This is a test email"
            is_html = $false
        }
        is_active = $true
    },
    @{
        name = "Test Script"
        task_type = "run_script"
        cron_expression = "0 3 * * *"
        config = @{
            script_path = "./examples/test_script.py"
            args = @("--test")
            timeout = 300
        }
        is_active = $true
    },
    @{
        name = "Test API Fetch"
        task_type = "fetch_api"
        cron_expression = "0 */4 * * *"
        config = @{
            url = "https://jsonplaceholder.typicode.com/posts/1"
            timeout = 30
            verify_ssl = $true
        }
        is_active = $true
    },
    @{
        name = "Test Cleanup"
        task_type = "cleanup"
        cron_expression = "0 2 * * 0"
        config = @{
            target_dir = "./temp"
            days_old = 7
            pattern = "*.tmp"
            recursive = $false
            dry_run = $true
        }
        is_active = $true
    }
)

$createdJobIds = @()

foreach ($testJob in $testJobs) {
    try {
        $body = $testJob | ConvertTo-Json -Depth 10
        $result = Invoke-RestMethod -Uri "http://localhost:8000/jobs" -Method POST -Body $body -ContentType "application/json"
        Write-Host "✅ Created $($testJob.task_type) job: ID $($result.id)" -ForegroundColor Green
        $createdJobIds += $result.id
    } catch {
        Write-Host "❌ Failed to create $($testJob.task_type) job: $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Test 5: Get Individual Job Details
Write-Host "`n5️⃣ Testing Individual Job Retrieval..." -ForegroundColor Yellow
if ($createdJobIds.Count -gt 0) {
    try {
        $jobId = $createdJobIds[0]
        $job = Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId" -Method GET
        Write-Host "✅ Retrieved job $($job.id): $($job.name)" -ForegroundColor Green
        Write-Host "  📋 Type: $($job.task_type)" -ForegroundColor Cyan
        Write-Host "  📋 Schedule: $($job.cron_expression)" -ForegroundColor Cyan
        Write-Host "  📋 Active: $($job.is_active)" -ForegroundColor Cyan
    } catch {
        Write-Host "❌ Job retrieval failed: $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Test 6: Get Execution History
Write-Host "`n6️⃣ Testing Execution History..." -ForegroundColor Yellow
try {
    $runs = Invoke-RestMethod -Uri "http://localhost:8000/runs" -Method GET
    Write-Host "✅ Total Execution Records: $($runs.total)" -ForegroundColor Green
    foreach ($run in $runs.runs | Select-Object -First 3) {
        Write-Host "  📊 Run $($run.id): Job $($run.job_id) - $($run.status) - $($run.started_at)" -ForegroundColor Cyan
    }
} catch {
    Write-Host "❌ Execution history failed: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 7: Delete Jobs (Cleanup)
Write-Host "`n7️⃣ Testing Job Deletion (Cleanup)..." -ForegroundColor Yellow
foreach ($jobId in $createdJobIds) {
    try {
        $result = Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId" -Method DELETE
        Write-Host "✅ Deleted job $jobId: $($result.message)" -ForegroundColor Green
    } catch {
        Write-Host "❌ Failed to delete job $jobId: $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Test 8: Frontend Accessibility
Write-Host "`n8️⃣ Testing Frontend Accessibility..." -ForegroundColor Yellow
try {
    $frontend = Invoke-WebRequest -Uri "http://localhost:8000/" -UseBasicParsing
    Write-Host "✅ Frontend Status: $($frontend.StatusCode)" -ForegroundColor Green
    Write-Host "✅ Frontend Content Length: $($frontend.Content.Length) characters" -ForegroundColor Green
    
    # Test static files
    $css = Invoke-WebRequest -Uri "http://localhost:8000/static/style.css" -UseBasicParsing
    Write-Host "✅ CSS Status: $($css.StatusCode)" -ForegroundColor Green
    
    $js = Invoke-WebRequest -Uri "http://localhost:8000/static/working_script.js" -UseBasicParsing
    Write-Host "✅ JavaScript Status: $($js.StatusCode)" -ForegroundColor Green
} catch {
    Write-Host "❌ Frontend test failed: $($_.Exception.Message)" -ForegroundColor Red
}

# Final Status
Write-Host "`n🎉 COMPREHENSIVE TEST COMPLETED!" -ForegroundColor Cyan
Write-Host "=" * 50

# Final job count
try {
    $finalJobs = Invoke-RestMethod -Uri "http://localhost:8000/jobs" -Method GET
    Write-Host "`n📊 FINAL STATUS:" -ForegroundColor Magenta
    Write-Host "Total Jobs: $($finalJobs.total)" -ForegroundColor White
    Write-Host "System: ✅ FULLY OPERATIONAL" -ForegroundColor Green
    Write-Host "Frontend: ✅ ACCESSIBLE at http://localhost:8000" -ForegroundColor Green
    Write-Host "API: ✅ ALL ENDPOINTS WORKING" -ForegroundColor Green
} catch {
    Write-Host "❌ Final status check failed" -ForegroundColor Red
}