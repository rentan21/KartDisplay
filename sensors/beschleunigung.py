# ============================================
# KartDisplay – Beschleunigungssensor MPU-6050
# G-Kräfte lateral und longitudinal
# ============================================
import time
import threading
import smbus2
from config.settings import I2C_MPU6050

# MPU-6050 Register
PWR_MGMT_1   = 0x6B
ACCEL_XOUT_H = 0x3B
ACCEL_YOUT_H = 0x3D
ACCEL_ZOUT_H = 0x3F
GYRO_XOUT_H  = 0x43

class MPU6050:
    def __init__(self):
        self.bus     = smbus2.SMBus(1)
        self.adresse = I2C_MPU6050
        self.lock    = threading.Lock()

        # Sensor aufwecken
        self.bus.write_byte_data(
            self.adresse, PWR_MGMT_1, 0
        )
        time.sleep(0.1)

        # Messwerte
        self.g_lateral      = 0.0   # Links/Rechts
        self.g_longitudinal = 0.0   # Vor/Zurück
        self.g_vertikal     = 0.0   # Hoch/Runter
        self.max_g_lateral  = 0.0
        self.max_g_longi    = 0.0

        # Nullpunkt-Kalibrierung
        self.offset_x = 0.0
        self.offset_y = 0.0
        self.offset_z = 0.0
        self._kalibriere_nullpunkt()

        # Hintergrund-Thread
        self.thread = threading.Thread(
            target=self._lese_loop,
            daemon=True
        )
        self.thread.start()
        print(f"MPU-6050 gestartet auf I2C 0x{self.adresse:02X}")

    def _lese_rohwert(self, register):
        high = self.bus.read_byte_data(self.adresse, register)
        low  = self.bus.read_byte_data(self.adresse, register + 1)
        wert = (high << 8) | low
        if wert > 32767:
            wert -= 65536
        return wert

    def _kalibriere_nullpunkt(self):
        # 100 Messungen mitteln wenn das Kart steht
        print("MPU-6050 Kalibrierung – Kart muss still stehen...")
        summe_x = summe_y = summe_z = 0
        for _ in range(100):
            summe_x += self._lese_rohwert(ACCEL_XOUT_H)
            summe_y += self._lese_rohwert(ACCEL_YOUT_H)
            summe_z += self._lese_rohwert(ACCEL_ZOUT_H)
            time.sleep(0.01)
        self.offset_x = summe_x / 100
        self.offset_y = summe_y / 100
        # Z-Achse: 1G abziehen (Schwerkraft)
        self.offset_z = summe_z / 100 - 16384
        print("Kalibrierung abgeschlossen")

    def _rohwert_zu_g(self, rohwert, offset):
        # Bei ±2G Bereich: 16384 LSB pro G
        return (rohwert - offset) / 16384.0

    def _lese_loop(self):
        while True:
            try:
                x = self._lese_rohwert(ACCEL_XOUT_H)
                y = self._lese_rohwert(ACCEL_YOUT_H)
                z = self._lese_rohwert(ACCEL_ZOUT_H)

                gx = self._rohwert_zu_g(x, self.offset_x)
                gy = self._rohwert_zu_g(y, self.offset_y)
                gz = self._rohwert_zu_g(z, self.offset_z)

                with self.lock:
                    self.g_lateral      = round(gx, 2)
                    self.g_longitudinal = round(gy, 2)
                    self.g_vertikal     = round(gz, 2)

                    # Maximalwerte tracken
                    if abs(gx) > abs(self.max_g_lateral):
                        self.max_g_lateral = gx
                    if abs(gy) > abs(self.max_g_longi):
                        self.max_g_longi = gy

            except Exception as e:
                print(f"MPU-6050 Fehler: {e}")
            time.sleep(0.02)  # 50Hz

    def get_daten(self):
        with self.lock:
            return {
                'g_lateral':      self.g_lateral,
                'g_longitudinal': self.g_longitudinal,
                'g_vertikal':     self.g_vertikal,
                'max_g_lateral':  round(self.max_g_lateral, 2),
                'max_g_longi':    round(self.max_g_longi, 2),
            }

    def reset_max(self):
        with self.lock:
            self.max_g_lateral = 0.0
            self.max_g_longi   = 0.0
        print("G-Kraft Maximum zurückgesetzt")


if __name__ == "__main__":
    print("Teste MPU-6050 – Strg+C zum Beenden")
    sensor = MPU6050()
    try:
        while True:
            d = sensor.get_daten()
            print(f"Lateral: {d['g_lateral']:+.2f}G | "
                  f"Longi: {d['g_longitudinal']:+.2f}G | "
                  f"Max: {d['max_g_lateral']:+.2f}G / "
                  f"{d['max_g_longi']:+.2f}G")
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("Beendet")
