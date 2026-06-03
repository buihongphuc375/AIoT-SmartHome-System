import threading
import subprocess

# ====================================
# AI nhận diện khuôn mặt
# ====================================

def run_ai():

    subprocess.run([
        "python",
        "door_ai_system.py"
    ])

# ====================================
# Telegram Bot
# ====================================

def run_bot():

    subprocess.run([
        "python",
        "Telegram_BotEnd.py"
    ])

# ====================================
# AI phát hiện cháy
# ====================================

def run_fire():

    subprocess.run([
        "python",
        "Module_FireEnd.py"
    ])

# =====================================
# ENERGY MODULE
# =====================================

def run_energy():

    subprocess.run([
        "python",
        "Energy_Module.py"
    ])

# ====================================
# THREAD
# ====================================

t1 = threading.Thread(target=run_ai)

t2 = threading.Thread(target=run_bot)

t3 = threading.Thread(target=run_fire)

t4 = threading.Thread(target=run_energy)


# ====================================
# START
# ====================================

t1.start()

t2.start()

t3.start()

t4.start()

# ====================================
# JOIN
# ====================================

t1.join()

t2.join()

t3.join()

t4.join()