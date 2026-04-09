# ============================================
# KartDisplay – Temperatursensoren
# MAX6675 (Oel + Wasser) und DS18B20 (Aussen)
# ============================================
import time
import threading
import glob
import spidev
from config.settings import (
    MAX6675_OEL_CS, MAX6675_WASSER_CS,
    GPIO_DS18B20,
    OEL_WARN_TEMP, WASSER_WARN_TEMP
)

class MAX6675:
    def __init__(self, cs_pin, name):
        self.cs_pin = cs_pin
        self.name   = name
        self.temp   = 0.0
        self.spi    = spidev.SpiDev()
        self.spi.open(0, 0)
        self.spi.max_speed_hz = 500000
        print(f"MAX6675 {name} gestartet auf CS GPIO{cs_pin}")

    def lese_temp(self):
        try:
            # 2 Bytes lesen
            data = self.spi.readbytes(2)
            raw  = ((data[0] << 8) | data[1]) >> 3
            # Bit 2 = Fehlerbit (kein Sensor angeschlossen)
            if data[1] & 0x04:
                print(f"{self.name}: Kein Thermoelement angeschlossen!")
                return None
            self.temp = raw * 0.25
            return self.temp
        except Exception as e:
            print(f"{self.name} Lesefehler: {e}")
            return None


class DS18B20:
    def __init__(self):
        self.temp = 0.0
        self.aktiv = False
        # 1-Wire Geraet suchen
        try:
            base = '/sys/bus/w1/devices/'
            gerät = glob.glob(base + '28*')[0]
            self.datei = gerät + '/w1_slave'
            self.aktiv = True
            print(f"DS18B20 gefunden: {gerät}")
        except IndexError:
            print("DS18B20 nicht gefunden – 1-Wire aktiv?")

    def lese_temp(self):
        if not self.aktiv:
            return None
        try:
            with open(self.datei, 'r') as f:
                zeilen = f.readlines()
            if zeilen[0].strip().endswith('YES'):
                pos  = zeilen[1].find('t=')
                raw  = int(zeilen[1][pos+2:])
                self.temp = raw / 1000.0
                return self.temp
        except Exception as e:
            print(f"DS18B20 Fehler: {e}")
        return None


class Temperaturen:
    def __init__(self):
        self.oel_sensor    = MAX6675(MAX6675_OEL_CS, 'Oel')
        self.wasser_sensor = MAX6675(MAX6675_WASSER_CS, 'Wasser')
        self.aussen_sensor = DS18B20()

        self.oel_temp    = 0.0
        self.wasser_temp = 0.0
        self.aussen_temp = 0.0
        self.lock        = threading.Lock()

        # Hintergrund-Thread
        self.thread = threading.Thread(
            target=self._lese_loop,
            daemon=True
        )
        self.thread.start()

    def _lese_loop(self):
        while True:
            oel    = self.oel_sensor.lese_temp()
            wasser = self.wasser_sensor.lese_temp()
            aussen = self.aussen_sensor.lese_temp()
            with self.lock:
                if oel    is not None: self.oel_temp    = oel
                if wasser is not None: self.wasser_temp = wasser
                if aussen is not None: self.aussen_temp = aussen
            time.sleep(0.5)

    def get_daten(self):
        with self.lock:
            return {
                'oel':    round(self.oel_temp, 1),
                'wasser': round(self.wasser_temp, 1),
                'aussen': round(self.aussen_temp, 1),
                'oel_warn':    self.oel_temp    >= OEL_WARN_TEMP,
                'wasser_warn': self.wasser_temp >= WASSER_WARN_TEMP,
            }


if __name__ == "__main__":
    print("Teste Temperatursensoren – Strg+C zum Beenden")
    sensoren = Temperaturen()
    try:
        while True:
            d = sensoren.get_daten()
            print(f"Oel: {d['oel']}°C | "
                  f"Wasser: {d['wasser']}°C | "
                  f"Aussen: {d['aussen']}°C")
            time.sleep(1)
    except KeyboardInterrupt:
        print("Beendet")
