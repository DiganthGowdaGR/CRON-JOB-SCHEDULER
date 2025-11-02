#!/usr/bin/env python3
"""
Sample Python script for testing the run_script task type
"""
import sys
import time
from datetime import datetime

def main():
    print(f"Script started at: {datetime.now()}")
    print(f"Arguments received: {sys.argv[1:]}")
    
    # Simulate some work
    print("Processing...")
    time.sleep(2)
    
    # Print some output
    print("Task completed successfully!")
    print(f"Script finished at: {datetime.now()}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())