# 🔧 TROUBLESHOOTING GUIDE

## Quick Fixes for Common Issues

### 1. **Frontend Not Loading Properly**
If the web UI at http://localhost:8000 shows errors:

```bash
# Stop current server
# Press Ctrl+C in the terminal

# Restart with simple version
cd src/backend
python simple_main.py
```

### 2. **API Not Responding**
```bash
# Test if server is running
curl http://localhost:8000/health

# If not working, restart:
cd src/backend
python simple_main.py
```

### 3. **JavaScript Errors in Browser**
- Open browser console (F12)
- Check for CORS errors
- Refresh the page (Ctrl+F5)

### 4. **Job Creation Not Working**
Use direct API calls:
```bash
# PowerShell
$body = '{"name":"Test Job","task_type":"healthcheck","cron_expression":"*/5 * * * *","config":{"url":"https://httpbin.org/status/200","timeout":30,"verify_ssl":true},"is_active":true}'
Invoke-RestMethod -Uri "http://localhost:8000/jobs" -Method POST -Body $body -ContentType "application/json"
```

### 5. **Complete Reset**
```bash
# Kill all Python processes
taskkill /f /im python.exe

# Restart fresh
cd src/backend
python simple_main.py
```

## Working URLs
- **Main App**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Contact
If issues persist, the simple_main.py version should work with basic functionality.