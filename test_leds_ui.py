# ============================================
# KartDisplay – LED Test waehrend UI laeuft
# Simuliert Drehzahl ueber sensor_manager
# ============================================
import sys
import time
sys.path.insert(0, '/home/kart/kartdisplay')

from sensors.tasten_leds import MCP23017, LEDSteuerung

mcp  = MCP23017()
leds = LEDSteuerung(mcp)

print("LED + UI Test – Strg+C zum Beenden")

try:
    while True:
        # Langsam hochfahren
        print("Fahre hoch...")
        for rpm in range(0, 11001, 150):
            leds.setze_rpm(rpm)
            time.sleep(0.04)

        # Redline – alle blinken
        print("Redline – blinken!")
        for _ in range(10):
            leds.alle_an()
            time.sleep(0.15)
            leds.alle_aus()
            time.sleep(0.15)

        # Runter
        print("Runter...")
        leds.alle_aus()
        time.sleep(1)

except KeyboardInterrupt:
    leds.alle_aus()
    print("Test beendet")
