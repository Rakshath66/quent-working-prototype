#!/usr/bin/env python3
import sys
print("Python version:", sys.version)
print("Python path:", sys.path)

try:
    import os
    print("os module imported successfully")
except Exception as e:
    print("Error importing os:", e)

try:
    import json
    print("json module imported successfully")
except Exception as e:
    print("Error importing json:", e)

try:
    import base64
    print("base64 module imported successfully")
except Exception as e:
    print("Error importing base64:", e)

print("Current working directory:", os.getcwd())
print("Files in current directory:", os.listdir("."))

if os.path.exists("api"):
    print("api directory exists")
    if os.path.exists("api/main.py"):
        print("api/main.py exists")
    else:
        print("api/main.py does not exist")
else:
    print("api directory does not exist")