#!/usr/bin/env python3
"""
Simple Cron Job Manager - Minimal Working Version
"""
import os
import json
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Cron Job Manager",
    description="A simple backend service for managing scheduled jobs",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="../frontend"), name="static")

# In-memory storage (for demo purposes)
jobs_db = []
runs_db = []
job_counter = 1
run_counter = 1

# Pydantic models
class JobCreate(BaseModel):
    name: str
    task_type: str
    cron_expression: str
    config: Dict[str, Any]
    is_active: bool = True

class JobResponse(BaseModel):
    id: int
    name: str
    task_type: str
    cron_expression: str
    config: Dict[str, Any]
    is_active: bool
    created_at: str
    updated_at: str

class JobRunResponse(BaseModel):
    id: int
    job_id: int
    status: str
    started_at: str
    completed_at: Optional[str] = None
    duration_seconds: Optional[float] = None
    result_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    database_connected: bool
    scheduler_running: bool

class SchedulerStatus(BaseModel):
    is_running: bool
    active_jobs_count: int
    next_run_time: Optional[str] = None

# Routes
@app.get("/")
async def serve_frontend():
    """Serve the enhanced frontend application"""
    return FileResponse("../frontend/enhanced_app.html")

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """System health check"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        database_connected=True,
        scheduler_running=True
    )

@app.get("/scheduler/status", response_model=SchedulerStatus)
async def get_scheduler_status():
    """Get scheduler status"""
    return SchedulerStatus(
        is_running=True,
        active_jobs_count=len([j for j in jobs_db if j["is_active"]]),
        next_run_time=None
    )

@app.post("/jobs", response_model=JobResponse)
async def create_job(job_data: JobCreate):
    """Create a new job"""
    global job_counter
    
    # Validate task type
    valid_types = ["healthcheck", "email_send", "run_script", "fetch_api", "cleanup"]
    if job_data.task_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Invalid task type. Must be one of: {valid_types}")
    
    # Create job
    job = {
        "id": job_counter,
        "name": job_data.name,
        "task_type": job_data.task_type,
        "cron_expression": job_data.cron_expression,
        "config": job_data.config,
        "is_active": job_data.is_active,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat()
    }
    
    jobs_db.append(job)
    job_counter += 1
    
    logger.info(f"Created job {job['id']}: {job['name']}")
    return JobResponse(**job)

@app.get("/jobs")
async def list_jobs(task_type: Optional[str] = None, is_active: Optional[bool] = None):
    """List all jobs"""
    filtered_jobs = jobs_db
    
    if task_type:
        filtered_jobs = [j for j in filtered_jobs if j["task_type"] == task_type]
    
    if is_active is not None:
        filtered_jobs = [j for j in filtered_jobs if j["is_active"] == is_active]
    
    return {
        "jobs": [JobResponse(**job) for job in filtered_jobs],
        "total": len(filtered_jobs),
        "page": 1,
        "size": len(filtered_jobs)
    }

@app.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job(job_id: int):
    """Get a specific job"""
    job = next((j for j in jobs_db if j["id"] == job_id), None)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobResponse(**job)

@app.put("/jobs/{job_id}", response_model=JobResponse)
async def update_job(job_id: int, job_data: JobCreate):
    """Update an existing job"""
    global jobs_db
    
    # Find the job
    job_index = None
    for i, job in enumerate(jobs_db):
        if job["id"] == job_id:
            job_index = i
            break
    
    if job_index is None:
        raise HTTPException(status_code=404, detail="Job not found")
    
    try:
        # Update job
        updated_job = {
            "id": job_id,
            "name": job_data.name,
            "task_type": job_data.task_type,
            "cron_expression": job_data.cron_expression,
            "config": job_data.config,
            "is_active": job_data.is_active,
            "created_at": jobs_db[job_index]["created_at"],  # Keep original creation time
            "updated_at": datetime.now().isoformat()
        }
        
        jobs_db[job_index] = updated_job
        
        logger.info(f"Updated job {job_id}: {updated_job['name']}")
        return JobResponse(**updated_job)
        
    except Exception as e:
        logger.error(f"Failed to update job {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update job")

@app.delete("/jobs/{job_id}")
async def delete_job(job_id: int):
    """Delete a job"""
    global jobs_db
    job = next((j for j in jobs_db if j["id"] == job_id), None)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    jobs_db = [j for j in jobs_db if j["id"] != job_id]
    logger.info(f"Deleted job {job_id}: {job['name']}")
    
    return {"message": "Job deleted successfully"}

@app.get("/runs")
async def get_all_runs():
    """Get all job runs"""
    return {
        "runs": [JobRunResponse(**run) for run in runs_db],
        "total": len(runs_db),
        "page": 1,
        "size": len(runs_db)
    }

@app.get("/jobs/{job_id}/runs")
async def get_job_runs(job_id: int):
    """Get runs for a specific job"""
    job_runs = [r for r in runs_db if r["job_id"] == job_id]
    return {
        "runs": [JobRunResponse(**run) for run in job_runs],
        "total": len(job_runs),
        "page": 1,
        "size": len(job_runs)
    }

@app.post("/jobs/{job_id}/run")
async def run_job_now(job_id: int):
    """Manually execute a job immediately"""
    global run_counter
    
    # Find the job
    job = next((j for j in jobs_db if j["id"] == job_id), None)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Execute based on task type
    start_time = datetime.now()
    
    try:
        if job["task_type"] == "healthcheck":
            result = await execute_healthcheck(job)
        elif job["task_type"] == "email_send":
            result = await execute_email_send(job)
        elif job["task_type"] == "run_script":
            result = {"status": "success", "message": "Script would be executed (demo mode)"}
        elif job["task_type"] == "fetch_api":
            result = await execute_api_fetch(job)
        elif job["task_type"] == "cleanup":
            result = {"status": "success", "message": "Cleanup would be performed (demo mode)"}
        else:
            result = {"status": "error", "message": "Unknown task type"}
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Create job run record
        job_run = {
            "id": run_counter,
            "job_id": job_id,
            "status": result["status"],
            "started_at": start_time.isoformat(),
            "completed_at": end_time.isoformat(),
            "duration_seconds": duration,
            "result_data": result,
            "error_message": result.get("error_message")
        }
        
        runs_db.append(job_run)
        run_counter += 1
        
        logger.info(f"Manually executed job {job_id}: {job['name']}")
        return JobRunResponse(**job_run)
        
    except Exception as e:
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        job_run = {
            "id": run_counter,
            "job_id": job_id,
            "status": "failed",
            "started_at": start_time.isoformat(),
            "completed_at": end_time.isoformat(),
            "duration_seconds": duration,
            "result_data": None,
            "error_message": str(e)
        }
        
        runs_db.append(job_run)
        run_counter += 1
        
        logger.error(f"Failed to execute job {job_id}: {e}")
        return JobRunResponse(**job_run)

# Health check execution function
async def execute_healthcheck(job):
    """Execute healthcheck task with system monitoring"""
    import requests
    import time
    import psutil
    import platform
    import socket
    
    config = job["config"]
    
    try:
        start_time = time.time()
        
        # Check if this is a system health check or URL health check
        if config["url"].startswith("system://"):
            # System health monitoring
            logger.info("🖥️  Executing SYSTEM health check...")
            print("🖥️  SYSTEM HEALTH CHECK STARTING...")
            
            # Get system information
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            boot_time = psutil.boot_time()
            
            # Network information
            hostname = socket.gethostname()
            
            # System uptime
            uptime_seconds = time.time() - boot_time
            uptime_hours = uptime_seconds / 3600
            
            system_info = {
                "hostname": hostname,
                "platform": platform.system(),
                "platform_version": platform.version(),
                "architecture": platform.architecture()[0],
                "processor": platform.processor(),
                "cpu_count": psutil.cpu_count(),
                "cpu_usage_percent": round(cpu_percent, 2),
                "memory_total_gb": round(memory.total / (1024**3), 2),
                "memory_used_gb": round(memory.used / (1024**3), 2),
                "memory_usage_percent": round(memory.percent, 2),
                "disk_total_gb": round(disk.total / (1024**3), 2),
                "disk_used_gb": round(disk.used / (1024**3), 2),
                "disk_usage_percent": round((disk.used / disk.total) * 100, 2),
                "uptime_hours": round(uptime_hours, 2),
                "status": "healthy" if cpu_percent < 80 and memory.percent < 85 else "warning"
            }
            
            # Print detailed system info to terminal
            print("=" * 60)
            print("🖥️  LAPTOP SYSTEM HEALTH REPORT")
            print("=" * 60)
            print(f"🏷️  Hostname: {system_info['hostname']}")
            print(f"💻 Platform: {system_info['platform']} {system_info['platform_version']}")
            print(f"🏗️  Architecture: {system_info['architecture']}")
            print(f"⚡ CPU Cores: {system_info['cpu_count']}")
            print(f"📊 CPU Usage: {system_info['cpu_usage_percent']}%")
            print(f"🧠 Memory: {system_info['memory_used_gb']:.2f}GB / {system_info['memory_total_gb']:.2f}GB ({system_info['memory_usage_percent']}%)")
            print(f"💾 Disk: {system_info['disk_used_gb']:.2f}GB / {system_info['disk_total_gb']:.2f}GB ({system_info['disk_usage_percent']}%)")
            print(f"⏰ Uptime: {system_info['uptime_hours']:.1f} hours")
            print(f"🏥 Status: {system_info['status'].upper()}")
            print("=" * 60)
            
            # Log to application
            logger.info(f"System Health: CPU {cpu_percent}%, Memory {memory.percent}%, Disk {system_info['disk_usage_percent']}%")
            
            end_time = time.time()
            duration = (end_time - start_time) * 1000
            
            return {
                "status": "success",
                "check_type": "system_health",
                "system_info": system_info,
                "latency_ms": round(duration, 2),
                "message": f"System health check completed - {system_info['status']} in {duration:.2f}ms"
            }
            
        else:
            # URL health monitoring
            logger.info(f"🌐 Executing URL health check for: {config['url']}")
            print(f"🌐 URL HEALTH CHECK: {config['url']}")
            
            response = requests.get(
                config["url"],
                timeout=config.get("timeout", 30),
                verify=config.get("verify_ssl", True),
                allow_redirects=True
            )
            
            latency_ms = (time.time() - start_time) * 1000
            
            # Print URL health info to terminal
            print("=" * 60)
            print("🌐 URL HEALTH CHECK REPORT")
            print("=" * 60)
            print(f"🔗 URL: {config['url']}")
            print(f"📊 Status Code: {response.status_code}")
            print(f"⚡ Response Time: {latency_ms:.2f}ms")
            print(f"📦 Response Size: {len(response.content)} bytes")
            print(f"🏥 Status: {'HEALTHY' if response.status_code == 200 else 'UNHEALTHY'}")
            print("=" * 60)
            
            logger.info(f"URL Health check completed: {response.status_code} in {latency_ms:.2f}ms")
            
            return {
                "status": "success",
                "check_type": "url_health",
                "url": config["url"],
                "status_code": response.status_code,
                "latency_ms": round(latency_ms, 2),
                "response_size": len(response.content),
                "headers": dict(list(response.headers.items())[:5]),
                "message": f"URL health check successful - {response.status_code} in {latency_ms:.2f}ms"
            }
            
    except requests.exceptions.Timeout as e:
        error_msg = f"Request timed out after {config.get('timeout', 30)} seconds"
        print(f"❌ ERROR: {error_msg}")
        logger.error(f"Health check timeout: {e}")
        return {
            "status": "failed",
            "error_message": error_msg
        }
    except requests.exceptions.ConnectionError as e:
        error_msg = f"Connection error: {str(e)}"
        print(f"❌ ERROR: {error_msg}")
        logger.error(f"Health check connection error: {e}")
        return {
            "status": "failed",
            "error_message": error_msg
        }
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        print(f"❌ ERROR: {error_msg}")
        logger.error(f"Health check unexpected error: {e}")
        return {
            "status": "failed",
            "error_message": error_msg
        }

# Email send execution function
async def execute_email_send(job):
    """Execute email sending task"""
    import smtplib
    import time
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    
    config = job["config"]
    
    try:
        start_time = time.time()
        
        logger.info("📧 Executing EMAIL SEND task...")
        print("📧 EMAIL SEND STARTING...")
        print("=" * 60)
        print("📧 EMAIL DELIVERY REPORT")
        print("=" * 60)
        
        # Email configuration
        smtp_server = config.get("smtp_host", "smtp.gmail.com")
        smtp_port = config.get("smtp_port", 587)
        sender_email = config["username"]
        sender_password = config["password"]
        
        print(f"📤 From: {sender_email}")
        print(f"🏢 SMTP Server: {smtp_server}:{smtp_port}")
        
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = config["subject"]
        msg['From'] = sender_email
        
        # Handle recipients
        recipients = []
        if isinstance(config["to"], list):
            recipients.extend(config["to"])
            msg['To'] = ', '.join(config["to"])
        else:
            recipients.append(config["to"])
            msg['To'] = config["to"]
        
        print(f"📨 To: {', '.join(recipients)}")
        print(f"📋 Subject: {config['subject']}")
        
        # Add CC and BCC if provided
        if config.get("cc"):
            cc_list = config["cc"] if isinstance(config["cc"], list) else [config["cc"]]
            recipients.extend(cc_list)
            msg['Cc'] = ', '.join(cc_list)
            print(f"📄 CC: {', '.join(cc_list)}")
        
        if config.get("bcc"):
            bcc_list = config["bcc"] if isinstance(config["bcc"], list) else [config["bcc"]]
            recipients.extend(bcc_list)
            print(f"🔒 BCC: {', '.join(bcc_list)}")
        
        # Create email body
        body_text = config["body"]
        if config.get("is_html", False):
            body_part = MIMEText(body_text, 'html')
            print("📝 Format: HTML")
        else:
            body_part = MIMEText(body_text, 'plain')
            print("📝 Format: Plain Text")
        
        msg.attach(body_part)
        
        print(f"📏 Message Length: {len(body_text)} characters")
        print("-" * 60)
        
        # Connect to SMTP server
        print("🔌 Connecting to SMTP server...")
        server = smtplib.SMTP(smtp_server, smtp_port)
        
        print("🔐 Starting TLS encryption...")
        server.starttls()
        
        print("🔑 Authenticating...")
        server.login(sender_email, sender_password)
        print("✅ Authentication successful!")
        
        # Send email
        print("📤 Sending email...")
        send_start = time.time()
        
        server.send_message(msg, to_addrs=recipients)
        
        send_duration = time.time() - send_start
        total_duration = time.time() - start_time
        
        server.quit()
        
        print("✅ EMAIL SENT SUCCESSFULLY!")
        print(f"⚡ Send Time: {send_duration:.2f} seconds")
        print(f"⏱️  Total Time: {total_duration:.2f} seconds")
        print(f"👥 Recipients: {len(recipients)}")
        print("=" * 60)
        
        # Log success
        logger.info(f"Email sent successfully to {len(recipients)} recipients in {total_duration:.2f}s")
        
        return {
            "status": "success",
            "check_type": "email_send",
            "email_info": {
                "from": sender_email,
                "to": recipients,
                "subject": config["subject"],
                "recipients_count": len(recipients),
                "body_length": len(body_text),
                "is_html": config.get("is_html", False),
                "smtp_server": f"{smtp_server}:{smtp_port}",
                "send_duration_seconds": round(send_duration, 2),
                "total_duration_seconds": round(total_duration, 2)
            },
            "message": f"Email sent successfully to {len(recipients)} recipients in {total_duration:.2f}s"
        }
        
    except smtplib.SMTPAuthenticationError as e:
        error_msg = f"SMTP Authentication failed: {str(e)}"
        print(f"❌ ERROR: {error_msg}")
        logger.error(f"Email authentication error: {e}")
        return {
            "status": "failed",
            "error_message": error_msg
        }
        
    except smtplib.SMTPConnectError as e:
        error_msg = f"SMTP Connection failed: {str(e)}"
        print(f"❌ ERROR: {error_msg}")
        logger.error(f"Email connection error: {e}")
        return {
            "status": "failed",
            "error_message": error_msg
        }
        
    except smtplib.SMTPException as e:
        error_msg = f"SMTP Error: {str(e)}"
        print(f"❌ ERROR: {error_msg}")
        logger.error(f"Email SMTP error: {e}")
        return {
            "status": "failed",
            "error_message": error_msg
        }
        
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        print(f"❌ ERROR: {error_msg}")
        logger.error(f"Email unexpected error: {e}")
        return {
            "status": "failed",
            "error_message": error_msg
        }

# API fetch execution function
async def execute_api_fetch(job):
    """Execute API fetch task"""
    import requests
    
    config = job["config"]
    
    try:
        response = requests.get(
            config["url"],
            timeout=config.get("timeout", 30),
            verify=config.get("verify_ssl", True),
            headers=config.get("headers", {}),
            params=config.get("params", {})
        )
        
        # Try to parse as JSON
        try:
            json_data = response.json()
            data_type = "JSON"
            data_preview = str(json_data)[:200] + "..." if len(str(json_data)) > 200 else str(json_data)
        except:
            data_type = "Text"
            data_preview = response.text[:200] + "..." if len(response.text) > 200 else response.text
        
        return {
            "status": "success",
            "url": config["url"],
            "status_code": response.status_code,
            "data_type": data_type,
            "content_length": len(response.content),
            "data_preview": data_preview,
            "message": f"API fetch successful - {response.status_code}, {len(response.content)} bytes"
        }
    except Exception as e:
        return {
            "status": "failed",
            "error_message": f"API fetch failed: {str(e)}"
        }

# Add some sample data
def add_sample_data():
    """Add sample jobs for demonstration"""
    global job_counter, run_counter
    
    # Sample healthcheck job
    sample_job = {
        "id": job_counter,
        "name": "Website Health Check",
        "task_type": "healthcheck",
        "cron_expression": "*/5 * * * *",
        "config": {
            "url": "https://httpbin.org/status/200",
            "timeout": 30,
            "verify_ssl": True
        },
        "is_active": True,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat()
    }
    jobs_db.append(sample_job)
    job_counter += 1
    
    # Sample job run
    sample_run = {
        "id": run_counter,
        "job_id": sample_job["id"],
        "status": "success",
        "started_at": datetime.now().isoformat(),
        "completed_at": datetime.now().isoformat(),
        "duration_seconds": 1.23,
        "result_data": {
            "status_code": 200,
            "latency_ms": 145.67,
            "url": "https://httpbin.org/status/200"
        },
        "error_message": None
    }
    runs_db.append(sample_run)
    run_counter += 1
    
    logger.info("Added sample data")

# Initialize sample data
add_sample_data()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)