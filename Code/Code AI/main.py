import threading
import subprocess

def run_door_system():
    subprocess.run(["python", "door_system.py"])

def run_bot():
    subprocess.run(["python", "bot.py"])

# Tạo 2 thread chạy song song
t1 = threading.Thread(target=run_door_system)
t2 = threading.Thread(target=run_bot)

t1.start()
t2.start()

t1.join()
t2.join()
