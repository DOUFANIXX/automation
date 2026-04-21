import subprocess
import time
import os
import sys

apps = [
    r"C:\Users\ION\Desktop\automation\Cambium Scrapper\app.py",
    r"C:\Users\ION\Desktop\automation\Ubiquiti Scrapper\app.py",
    r"C:\Users\ION\Desktop\automation\switches Ports\app.py",
    r"C:\Users\ION\Desktop\automation\switches Ports\app_HT.py",
    r"C:\Users\ION\Desktop\automation\switches Ports\add_switch.py",
    r"C:\Users\ION\Desktop\automation\switches Ports\Description&Enabling.py",
    r"C:\Users\ION\Desktop\automation\Dashboard\app.py"
]

def run_app(path):
    """Run a Python script in background, silently."""
    if not os.path.exists(path):
        print(f"[ERROR] File not found: {path}")
        return None

    try:
        # Construct full path to python executable
        python_exe = sys.executable  # Use same Python version as running this script

        # Launch script silently
        return subprocess.Popen(
            [python_exe, path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
    except Exception as e:
        print(f"[ERROR] Failed to start {path}: {e}")
        return None

# Launch each script with delay
for path in apps:
    proc = run_app(path)
    if proc:
        print(f"[INFO] Launched: {path}")
    time.sleep(1)
