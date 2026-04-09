# ============================================
# KartDisplay – Gangerkennung
# 2 Mikroschalter + Neutralschalter
# Schaltfolge: 1 - N - 2 - 3 - 4 - 5 - 6
# ============================================
import time
import threading
from gpiozero import Button, DigitalInputDevice
from config.settings import (
    GPIO_SCHALT_HOCH,
    GPIO_SCHALT_RUNTER,
    GPIO_NEUTRAL
)

class Gangerkennung:
    def __init__(self):
        self.gang            = 0
        self._unbekannt      = False
        self.lock            = threading.Lock()
        self._letzter_schalt = 0

        self.schalter_hoch   = Button(
            GPIO_SCHALT_HOCH,
            pull_up=True,
            bounce_time=0.05
        )
        self.schalter_runter = Button(
            GPIO_SCHALT_RUNTER,
            pull_up=True,
            bounce_time=0.05
        )
        self.neutral_sensor  = DigitalInputDevice(
            GPIO_NEUTRAL,
            pull_up=False
        )

        self.schalter_hoch.when_pressed   = self._schalt_hoch
        self.schalter_runter.when_pressed = self._schalt_runter

        self.thread = threading.Thread(
            target=self._neutral_loop,
            daemon=True
        )
        self.thread.start()

        self._pruefe_neutral()
        print(f"Gangerkennung gestartet – Gang: {self._gang_label()}")

    def _entprellung_ok(self):
        jetzt = time.time()
        if jetzt - self._letzter_schalt < 0.1:
            return False
        self._letzter_schalt = jetzt
        return True

    def _schalt_hoch(self):
        if not self._entprellung_ok():
            return
        with self.lock:
            if self.gang == 0:
                # Von N nach 2
                self.gang       = 2
                self._unbekannt = False
            elif self._unbekannt:
                # Unbekannt + hochschalten = 2
                self.gang       = 2
                self._unbekannt = False
            elif self.gang == 1:
                # Von 1 nach N
                self.gang       = 0
                self._unbekannt = False
            elif self.gang < 6:
                self.gang      += 1
                self._unbekannt = False
        print(f"Hochgeschaltet -> Gang {self._gang_label()}")

    def _schalt_runter(self):
        if not self._entprellung_ok():
            return
        with self.lock:
            if self.gang == 0:
                # Von N nach 1
                self.gang       = 1
                self._unbekannt = False
            elif self._unbekannt:
                # Unbekannt + runterschalten = 1
                self.gang       = 1
                self._unbekannt = False
            elif self.gang == 2:
                # Von 2 nach N
                self.gang       = 0
                self._unbekannt = False
            elif self.gang > 1:
                self.gang      -= 1
                self._unbekannt = False
        print(f"Runtergeschaltet -> Gang {self._gang_label()}")

    def _pruefe_neutral(self):
        if self.neutral_sensor.is_active:
            with self.lock:
                self.gang       = 0
                self._unbekannt = False
            print("Neutral erkannt beim Start")

    def _neutral_loop(self):
        war_neutral = False
        while True:
            ist_neutral = self.neutral_sensor.is_active
            if ist_neutral:
                # Neutral aktiv – sofort überschreiben egal was Zähler sagt
                with self.lock:
                    if self.gang != 0 or self._unbekannt:
                        print(f"Neutral überschreibt Gang {self._gang_label()}!")
                        self.gang       = 0
                        self._unbekannt = False
            elif war_neutral and not ist_neutral:
                # Neutral verlassen – Gang unbekannt bis Schaltsignal kommt
                with self.lock:
                    self._unbekannt = True
                print("Neutral verlassen – warte auf Schaltsignal...")
            war_neutral = ist_neutral
            time.sleep(0.02)

    def get_gang(self):
        with self.lock:
            if self._unbekannt:
                return -1  # -1 = unbekannt = Fragezeichen auf Display
            return self.gang

    def _gang_label(self):
        with self.lock:
            if self._unbekannt:
                return '?'
            return 'N' if self.gang == 0 else str(self.gang)

    def set_gang(self, gang):
        with self.lock:
            self.gang       = max(0, min(6, gang))
            self._unbekannt = False


if __name__ == "__main__":
    print("Teste Gangerkennung – Strg+C zum Beenden")
    g = Gangerkennung()
    try:
        while True:
            print(f"Gang: {g._gang_label()}")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("Beendet")
