# ============================================
# KartDisplay – LED RPM Test
# Simuliert steigende Drehzahl
# ============================================
import sys
import time
sys.path.insert(0, '/home/kart/kartdisplay')

from sensors.tasten_leds import MCP23017, LEDSteuerung

mcp  = MCP23017()
leds = LEDSteuerung(mcp)

print("RPM LED Test – Strg+C zum Beenden")
print("LEDs sollten von unten nach oben aufleuchten")

try:
    while True:
        # Langsam hochfahren
        for rpm in range(0, 11001, 200):
            leds.setze_rpm(rpm)
            aktiv = int(min(rpm / 11000, 1.0) * 9)
            print(f"RPM: {rpm:5d} – {aktiv} LEDs an")
            time.sleep(0.05)
        time.sleep(0.5)
        # Schnell runter
        leds.alle_aus()
        time.sleep(0.5)

except KeyboardInterrupt:
    leds.alle_aus()
    print("Test beendet")
