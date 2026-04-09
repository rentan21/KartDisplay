# ============================================
# KartDisplay – GPS Modul (NEO-6M)
# ============================================
import serial
import threading
import time
import math

class GPS:
    def __init__(self):
        self.latitude  = 0.0
        self.longitude = 0.0
        self.geschwindigkeit = 0.0  # km/h
        self.fix = False
        self.distanz = 0.0          # Meter seit Start
        self.letzter_punkt = None
        self.lock = threading.Lock()

        # Serielle Verbindung zum NEO-6M
        try:
            self.serial = serial.Serial(
                port='/dev/ttyS0',
                baudrate=9600,
                timeout=1
            )
            self.aktiv = True
            print("GPS Modul verbunden auf /dev/ttyS0")
        except Exception as e:
            self.aktiv = False
            print(f"GPS Fehler: {e}")
            return

        # Hintergrund-Thread
        self.thread = threading.Thread(
            target=self._lese_gps,
            daemon=True
        )
        self.thread.start()

    def _parse_nmea(self, satz):
        # GPRMC Satz auswerten (Position + Geschwindigkeit)
        if satz.startswith('$GPRMC'):
            teile = satz.split(',')
            if len(teile) < 8:
                return
            if teile[2] == 'A':  # A = aktiver Fix
                try:
                    # Latitude
                    lat_raw = float(teile[3])
                    lat_grad = int(lat_raw / 100)
                    lat_min  = lat_raw - lat_grad * 100
                    lat = lat_grad + lat_min / 60
                    if teile[4] == 'S':
                        lat = -lat

                    # Longitude
                    lon_raw = float(teile[5])
                    lon_grad = int(lon_raw / 100)
                    lon_min  = lon_raw - lon_grad * 100
                    lon = lon_grad + lon_min / 60
                    if teile[6] == 'W':
                        lon = -lon

                    # Geschwindigkeit (Knoten -> km/h)
                    speed = float(teile[7]) * 1.852

                    with self.lock:
                        alter_punkt = self.letzter_punkt
                        self.latitude  = lat
                        self.longitude = lon
                        self.geschwindigkeit = speed
                        self.fix = True
                        self.letzter_punkt = (lat, lon)

                        # Distanz berechnen
                        if alter_punkt:
                            self.distanz += self._haversine(
                                alter_punkt[0], alter_punkt[1],
                                lat, lon
                            )
                except:
                    pass
            else:
                with self.lock:
                    self.fix = False

    def _haversine(self, lat1, lon1, lat2, lon2):
        # Entfernung zwischen zwei GPS Punkten in Metern
        R = 6371000
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlam = math.radians(lon2 - lon1)
        a = math.sin(dphi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam/2)**2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

    def _lese_gps(self):
        while self.aktiv:
            try:
                zeile = self.serial.readline().decode('ascii', errors='ignore').strip()
                if zeile:
                    self._parse_nmea(zeile)
            except:
                time.sleep(0.1)

    def get_daten(self):
        with self.lock:
            return {
                'fix':              self.fix,
                'latitude':         self.latitude,
                'longitude':        self.longitude,
                'geschwindigkeit':  self.geschwindigkeit,
                'distanz':          self.distanz
            }

    def reset_distanz(self):
        with self.lock:
            self.distanz = 0.0
            self.letzter_punkt = None

if __name__ == "__main__":
    print("Teste GPS – Strg+C zum Beenden")
    gps = GPS()
    try:
        while True:
            d = gps.get_daten()
            print(f"Fix: {d['fix']} | "
                  f"Speed: {d['geschwindigkeit']:.1f} km/h | "
                  f"Distanz: {d['distanz']:.1f} m")
            time.sleep(1)
    except KeyboardInterrupt:
        print("Beendet")
