# ============================================
# KartDisplay – Komplett Test mit RPM Simulation
# ============================================
import sys
import os
import time
import threading

sys.path.insert(0, '/home/kart/kartdisplay')
os.chdir('/home/kart/kartdisplay')

from sensors.sensor_manager import SensorManager
from ui.webserver import starte_server
from ui.display import Display

sm = SensorManager()

# Drehzahlsensor durch Simulation ersetzen
class RPMSimulator:
    def __init__(self):
        self.rpm = 0
    def get_rpm(self):
        return self.rpm

sim = RPMSimulator()
sm.drehzahl = sim

time.sleep(2)
starte_server(sm)

def simuliere_rpm():
    time.sleep(3)
    while True:
        print("RPM steigt...")
        for rpm in range(0, 11001, 80):
            sim.rpm = rpm
            time.sleep(0.05)
        print("Redline!")
        time.sleep(2)
        print("RPM faellt...")
        for rpm in range(11000, -1, -200):
            sim.rpm = rpm
            time.sleep(0.03)
        time.sleep(1)

thread = threading.Thread(target=simuliere_rpm, daemon=True)
thread.start()

display = Display(sm)
display.run()
