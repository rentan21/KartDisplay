# ============================================
# KartDisplay – Analoge Sensoren (MCP3008)
# Oeldruck (NPT) und Koso NTC (Wassertemp)
# ============================================
import time
import threading
import spidev
from config.settings import (
    MCP3008_OELDRUCK_KANAL,
    MCP3008_KOSO_KANAL,
    OELDRUCK_MIN_WARN,
    OELDRUCK_MAX
)

class MCP3008:
    def __init__(self):
        self.spi = spidev.SpiDev()
        self.spi.open(0, 1)  # Bus 0, CS1 (GPIO 8)
        self.spi.max_speed_hz = 1350000
        print("MCP3008 ADC gestartet")

    def lese_kanal(self, kanal):
        # MCP3008 Protokoll: 3 Bytes senden/empfangen
        if kanal < 0 or kanal > 7:
            return 0
        adc = self.spi.xfer2([
            1,
            (8 + kanal) << 4,
            0
        ])
        wert = ((adc[1] & 3) << 8) + adc[2]
        return wert  # 0-1023

    def lese_spannung(self, kanal, vref=3.3):
        raw = self.lese_kanal(kanal)
        return (raw / 1023.0) * vref


class Analogsensoren:
    def __init__(self):
        self.adc = MCP3008()

        self.oeldruck    = 0.0   # bar
        self.koso_temp   = 0.0   # Grad Celsius
        self.lock        = threading.Lock()

        # Kalibrierungswerte Oeldruck
        # Diese Werte muessen eingemessen werden!
        # Typisch fuer 0-10 bar Sensor an 3.3V:
        self.op_min_v  = 0.5   # Spannung bei 0 bar
        self.op_max_v  = 3.0   # Spannung bei max bar
        self.op_max_bar = OELDRUCK_MAX

        # Kalibrierungswerte Koso NTC
        # Wird spaeter per Kennlinie kalibriert
        self.koso_r_pullup = 10000  # 10k Pullup Widerstand

        # Hintergrund-Thread
        self.thread = threading.Thread(
            target=self._lese_loop,
            daemon=True
        )
        self.thread.start()

    def _spannung_zu_oeldruck(self, spannung):
        # Lineare Umrechnung Spannung -> bar
        if spannung <= self.op_min_v:
            return 0.0
        druck = (spannung - self.op_min_v) / \
                (self.op_max_v - self.op_min_v) * self.op_max_bar
        return round(max(0.0, min(druck, self.op_max_bar)), 2)

    def _spannung_zu_koso_temp(self, spannung, vref=3.3):
        # NTC Widerstand berechnen
        if spannung <= 0 or spannung >= vref:
            return 0.0
        r_ntc = self.koso_r_pullup * spannung / (vref - spannung)

        # Vereinfachte Kennlinie – wird spaeter kalibriert
        # Grobe Naeherung fuer typische Motorrad NTC Sensoren
        if r_ntc > 5000:
            temp = 20.0
        elif r_ntc > 2000:
            temp = 50.0
        elif r_ntc > 800:
            temp = 80.0
        elif r_ntc > 300:
            temp = 100.0
        else:
            temp = 120.0
        return temp

    def _lese_loop(self):
        while True:
            try:
                # Oeldruck lesen
                op_spannung = self.adc.lese_spannung(
                    MCP3008_OELDRUCK_KANAL
                )
                oeldruck = self._spannung_zu_oeldruck(op_spannung)

                # Koso NTC lesen
                koso_spannung = self.adc.lese_spannung(
                    MCP3008_KOSO_KANAL
                )
                koso_temp = self._spannung_zu_koso_temp(koso_spannung)

                with self.lock:
                    self.oeldruck  = oeldruck
                    self.koso_temp = koso_temp

            except Exception as e:
                print(f"Analogsensor Fehler: {e}")
            time.sleep(0.2)

    def get_daten(self):
        with self.lock:
            return {
                'oeldruck':      self.oeldruck,
                'oeldruck_warn': self.oeldruck < OELDRUCK_MIN_WARN,
                'koso_temp':     round(self.koso_temp, 1),
            }

    def kalibriere_oeldruck(self, min_v, max_v, max_bar):
        # Zum Einmessen des Drucksensors
        self.op_min_v   = min_v
        self.op_max_v   = max_v
        self.op_max_bar = max_bar
        print(f"Oeldruck kalibriert: {min_v}V-{max_v}V = 0-{max_bar} bar")


if __name__ == "__main__":
    print("Teste Analogsensoren – Strg+C zum Beenden")
    sensoren = Analogsensoren()
    try:
        while True:
            d = sensoren.get_daten()
            print(f"Oeldruck: {d['oeldruck']} bar | "
                  f"Koso Temp: {d['koso_temp']}°C")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("Beendet")
