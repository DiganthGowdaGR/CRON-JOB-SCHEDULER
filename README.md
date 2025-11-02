# 🕐 Cron Job Manager

A modern, full-stack backend service for managing and executing scheduled jobs using CRON expressions. Built with FastAPI, featuring a beautiful web UI and comprehensive job management capabilities.

![Cron Job Manager](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)
![Python](https://img.shields.io/badge/python-3670A0?style=for-the-badge&logo=python&logoColor=ffdd54)
![SQLite](https://img.shields.io/badge/sqlite-%2307405e.svg?style=for-the-badge&logo=sqlite&logoColor=white)

## ✨ Features

### 🎯 Core Functionality
- **5 Task Types**: healthcheck, email_send, run_script, fetch_api, cleanup
- **CRON Scheduling**: Full cron expression support with APScheduler
- **REST API**: Complete CRUD operations for job management
- **Web UI**: Modern, responsive interface with real-time status
- **Execution History**: Detailed logging and result tracking
- **SQLite Database**: Lightweight, file-based persistence

### 🚀 Task Types

| Task Type | Description | Use Cases |
|-----------|-------------|-----------|
| **Healthcheck** | HTTP GET requests with latency monitoring | Service monitoring, uptime checks |
| **Email Send** | SMTP email delivery with multiple recipients | Notifications, reports, alerts |
| **Run Script** | Python script execution with output capture | Automation, data processing, backups |
| **Fetch API** | JSON API data retrieval and storage | Data collection, integration, ETL |
| **Cleanup** | File deletion based on age and patterns | Log rotation, disk space management |

## 🚀 Quick Start

### Option 1: One-Click Start (Recommended)
```bash
python run.py
```
This will:
- Install all dependencies automatically
- Start the server on http://localhost:8000
- Open the web UI in your browser

### Option 2: Manual Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Start the server
cd src/backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## 🌐 Web Interface

Access the modern web UI at: **http://localhost:8000**

### Features:
- 📊 **Dashboard**: Real-time system and scheduler status
- 📝 **Job Management**: Create, edit, delete, and view jobs
- 📈 **Execution History**: Monitor job runs with detailed results
- 🎨 **Modern UI**: Beautiful, responsive design with dark gradients
- 📱 **Mobile Friendly**: Works perfectly on all devices

## 📡 API Endpoints

### Job Management
- `POST /jobs` - Create new job
- `GET /jobs` - List all jobs (with filtering & pagination)
- `GET /jobs/{job_id}` - Get specific job details
- `PUT /jobs/{job_id}` - Update existing job
- `DELETE /jobs/{job_id}` - Delete job and stop scheduling

### Execution History
- `GET /jobs/{job_id}/runs` - Get execution history for specific job
- `GET /runs` - Get all job runs (with filtering & pagination)
- `GET /runs/{run_id}` - Get specific job run details

### System Status
- `GET /health` - System health check
- `GET /scheduler/status` - Scheduler status and information
- `GET /docs` - Interactive API documentation

## 📋 Sample Job Configurations

### 1. Website Health Check
```json
{
  "name": "Website Health Check",
  "task_type": "healthcheck",
  "cron_expression": "*/5 * * * *",
  "config": {
    "url": "https://httpbin.org/status/200",
    "timeout": 30,
    "verify_ssl": true
  }
}
```

### 2. Daily Email Report
```json
{
  "name": "Daily Report Email",
  "task_type": "email_send",
  "cron_expression": "0 9 * * *",
  "config": {
    "smtp_host": "smtp.gmail.com",
    "smtp_port": 587,
    "username": "your-email@gmail.com",
    "password": "your-app-password",
    "to": ["admin@example.com"],
    "subject": "Daily System Report",
    "body": "This is your daily system report."
  }
}
```

### 3. Python Script Execution
```json
{
  "name": "Backup Script",
  "task_type": "run_script",
  "cron_expression": "0 2 * * *",
  "config": {
    "script_path": "./examples/test_script.py",
    "args": ["--backup", "--compress"],
    "timeout": 3600
  }
}
```

### 4. API Data Fetching
```json
{
  "name": "Weather Data Fetch",
  "task_type": "fetch_api",
  "cron_expression": "0 */6 * * *",
  "config": {
    "url": "https://api.openweathermap.org/data/2.5/weather",
    "params": {
      "q": "London",
      "appid": "your-api-key"
    }
  }
}
```

### 5. File Cleanup
```json
{
  "name": "Log Cleanup",
  "task_type": "cleanup",
  "cron_expression": "0 3 * * 0",
  "config": {
    "target_dir": "./logs",
    "days_old": 30,
    "pattern": "*.log",
    "recursive": true
  }
}
```

## 🏗️ Project Structure

```
cron-job-manager/
├── src/
│   ├── backend/           # FastAPI backend
│   │   ├── main.py       # Application entry point
│   │   ├── models.py     # Database models
│   │   ├── schemas.py    # Pydantic schemas
│   │   ├── db.py         # Database configuration
│   │   ├── scheduler.py  # APScheduler integration
│   │   ├── utils.py      # Utility functions
│   │   └── tasks/        # Task handlers
│   │       ├── base.py   # Base handler interface
│   │       ├── healthcheck.py
│   │       ├── email.py
│   │       ├── script.py
│   │       ├── fetch.py
│   │       └── cleanup.py
│   └── frontend/         # Web UI
│       ├── app.html      # Main HTML file
│       ├── style.css     # Styles
│       └── script.js     # JavaScript
├── storage/              # API response storage
├── logs/                 # Job execution logs
├── examples/             # Sample configurations
├── requirements.txt      # Python dependencies
├── run.py               # One-click startup script
└── README.md
```

## ⚙️ Configuration

### Environment Variables
```bash
DATABASE_URL=sqlite:///./cron_jobs.db
LOG_LEVEL=INFO
STORAGE_DIR=./storage
LOGS_DIR=./logs
SCHEDULER_TIMEZONE=UTC
MAX_CONCURRENT_JOBS=10
```

### CRON Expression Format
```
* * * * *
│ │ │ │ │
│ │ │ │ └─── Day of week (0-7, Sunday = 0 or 7)
│ │ │ └───── Month (1-12)
│ │ └─────── Day of month (1-31)
│ └───────── Hour (0-23)
└─────────── Minute (0-59)
```

**Examples:**
- `*/5 * * * *` - Every 5 minutes
- `0 9 * * *` - Daily at 9:00 AM
- `0 0 * * 0` - Weekly on Sunday at midnight
- `0 2 1 * *` - Monthly on the 1st at 2:00 AM

## 🔧 Development

### Running in Development Mode
```bash
cd src/backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Testing Task Handlers
Use the provided test script:
```bash
python examples/test_script.py arg1 arg2
```

## 📊 Monitoring & Logging

- **Application Logs**: `logs/application.log`
- **Job Execution Logs**: `logs/job_{id}_{timestamp}.log`
- **API Response Storage**: `storage/api_fetch_job_{id}_{timestamp}.json`
- **Database**: `cron_jobs.db` (SQLite)

## 🛡️ Security Notes

- This is designed for **localhost development only**
- No authentication/authorization implemented
- Use appropriate security measures for production deployment
- Validate all script paths and configurations in production

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is open source and available under the MIT License.

## 🎯 Perfect For

- **College Projects**: 3-day implementation timeline
- **Learning**: FastAPI, APScheduler, modern web development
- **Prototyping**: Quick job scheduling solutions
- **Automation**: Small to medium scale task automation
- **Development**: Local development environment automation

---

**Built with ❤️ using FastAPI, APScheduler, and modern web technologies**