#!/usr/bin/env python3
"""
Cron Job Manager - Startup Script
"""
import os
import sys
import subprocess
import webbrowser
import time
from pathlib import Path

def install_dependencies():
    """Install required dependencies"""
    print("Installing dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependencies installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def start_server():
    """Start the FastAPI server"""
    print("Starting Cron Job Manager server...")
    
    # Change to backend directory
    backend_dir = Path("src/backend")
    if not backend_dir.exists():
        print("❌ Backend directory not found!")
        return False
    
    try:
        # Start the server
        os.chdir(backend_dir)
        print("🚀 Server starting at http://localhost:8000")
        print("📱 Web UI will open automatically...")
        
        # Open browser after a short delay
        def open_browser():
            time.sleep(3)
            webbrowser.open("http://localhost:8000")
        
        import threading
        browser_thread = threading.Thread(target=open_browser)
        browser_thread.daemon = True
        browser_thread.start()
        
        # Start the server
        subprocess.run([sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"])
        
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        return False
    
    return True

def main():
    """Main function"""
    print("=" * 50)
    print("🕐 CRON JOB MANAGER")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not Path("requirements.txt").exists():
        print("❌ Please run this script from the project root directory")
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        sys.exit(1)
    
    print("\n" + "=" * 50)
    print("🌟 FEATURES:")
    print("• 5 Task Types: healthcheck, email_send, run_script, fetch_api, cleanup")
    print("• REST API with full CRUD operations")
    print("• Modern web UI with real-time status")
    print("• Job execution history and logging")
    print("• Automatic scheduling with APScheduler")
    print("=" * 50)
    
    # Start server
    start_server()

if __name__ == "__main__":
    main()