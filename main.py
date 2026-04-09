# ============================================
# KartDisplay – Hauptprogramm
# Startet alle Komponenten und die UI
# ============================================
import sys
import os
import time

# Pfad setzen damit alle Module gefunden werden
sys.path.insert(0, '/home/kart/kartdisplay')
os.chdir('/home/kart/kartdisplay')

def main():
    print("=" * 40)
    print("  KartDisplay startet...")
    print("=" * 40)

    # Sensor Manager starten
    print("\n[1/3] Starte Sensor Manager...")
    from sensors.sensor_manager import SensorManager
    sm = SensorManager()
    time.sleep(2)  # Sensoren Zeit zum Initialisieren geben

    # Webserver starten
    print("\n[2/3] Starte Webserver...")
    from ui.webserver import starte_server
    starte_server(sm)
    time.sleep(1)

    # Display starten
    print("\n[3/3] Starte Display...")
    from ui.display import Display
    display = Display(sm)

    print("\n" + "=" * 40)
    print("  KartDisplay bereit!")
    print("  Webserver: http://192.168.0.237:5000")
    print("=" * 40 + "\n")

    # Hauptschleife
    display.run()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nKartDisplay beendet.")
    except Exception as e:
        print(f"\nFehler: {e}")
        import traceback
        traceback.print_exc()
        # Bei Fehler 10 Sekunden warten dann neu starten
        time.sleep(10)
        os.execv(sys.executable, ['python3'] + sys.argv)
