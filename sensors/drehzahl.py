# ============================================
# KartDisplay – Drehzahlmessung (PWM)
# ============================================
import time
import threading
from gpiozero import DigitalInputDevice
from config.settings import GPIO_DREHZAHL, IMPULSE_PRO_U, MAX_RPM

class Drehzahlsensor:
    def __init__(self):
        self.rpm = 0
        self.impulse = 0
        self.letzter_reset = time.time()
        self.lock = threading.Lock()
        
        # GPIO Pin konfigurieren
        self.sensor = DigitalInputDevice(
            GPIO_DREHZAHL,
            pull_up=False
        )
        self.sensor.when_activated = self._impuls

        # Hintergrund-Thread fuer RPM Berechnung
        self.thread = threading.Thread(
            target=self._berechne_rpm,
            daemon=True
        )
        self.thread.start()
        print("Drehzahlsensor gestartet auf GPIO", GPIO_DREHZAHL)

    def _impuls(self):
        # Wird bei jedem Signal der Zuendspule aufgerufen
        with self.lock:
            self.impulse += 1

    def _berechne_rpm(self):
        # Alle 0.1 Sekunden RPM berechnen
        while True:
            time.sleep(0.1)
            jetzt = time.time()
            vergangen = jetzt - self.letzter_reset

            with self.lock:
                impulse = self.impulse
                self.impulse = 0
                self.letzter_reset = jetzt

            # RPM = (Impulse / Impulse_pro_Umdrehung) / Zeit * 60
            rpm = (impulse / IMPULSE_PRO_U) / vergangen * 60
            
            # Plausibilitaetspruefung
            if rpm > MAX_RPM * 1.1:
                rpm = self.rpm  # unplausibler Wert, letzten behalten
            
            self.rpm = int(rpm)

    def get_rpm(self):
        return self.rpm

    def kalibrieren(self, impulse_pro_umdrehung):
        # Kann spaeter zum Einmessen benutzt werden
        global IMPULSE_PRO_U
        IMPULSE_PRO_U = impulse_pro_umdrehung
        print(f"Kalibriert: {impulse_pro_umdrehung} Impulse pro Umdrehung")


if __name__ == "__main__":
    # Testmodus – direkt ausfuehren zum Testen
    print("Teste Drehzahlsensor – Strg+C zum Beenden")
    sensor = Drehzahlsensor()
    try:
        while True:
            print(f"RPM: {sensor.get_rpm()}")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("Beendet")
