import pycron
import time
import subprocess

while True:
    # Run script1.py every day at 23:00
    if pycron.is_now('0 23 * * *'):
        subprocess.run(["python", r"C:/Users\ION\Desktop\automation\Cambium Scrapper/main.py"])
        time.sleep(60)  # prevent re-triggering within the same minute

    # Run script2.py every day at 22:30
    if pycron.is_now('45 15 * * *'):
        subprocess.run(["python", r"C:/Users\ION\Desktop\automation\Ubiquiti Scrapper/main.py"])
        time.sleep(60)

    time.sleep(10)  # check every 10 seconds
