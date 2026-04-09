# ============================================
# KartDisplay – Sensor Manager
# Fasst alle Sensoren zusammen
# ============================================
import time
import threading
import json
from config.settings import (
    WARN_RPM, REDLINE_RPM,
    WASSER_WARN_TEMP, OEL_WARN_TEMP,
    OELDRUCK_MIN_WARN,
    RUNDEN_DATEI
)

class SensorManager:
    def __init__(self):
        print("Starte Sensor Manager...")

        # Gemeinsamer Blink-Takt fuer Display und LEDs
        self.blink_an = False
        self._blink_thread = threading.Thread(
            target=self._blink_loop, daemon=True)
        self._blink_thread.start()

        self.sensordaten = {
            'rpm':             0,
            'geschwindigkeit': 0.0,
            'gang':            0,
            'g_lateral':       0.0,
            'g_longitudinal':  0.0,
            'max_g_lateral':   0.0,
            'max_g_longi':     0.0,
            'oel_temp':        0.0,
            'wasser_temp':     0.0,
            'aussen_temp':     0.0,
            'oeldruck':        0.0,
            'koso_temp':       0.0,
            'gps_fix':         False,
            'distanz':         0.0,
            'warnungen':       [],
        }
        self.lock = threading.Lock()

        self.rundenzeiten   = []
        self.beste_zeit     = None
        self.runden_start   = time.time()
        self.session_start  = time.time()
        self.aktuelle_runde = 1

        self._lade_sensoren()

        self.thread = threading.Thread(
            target=self._update_loop,
            daemon=True
        )
        self.thread.start()
        print("Sensor Manager gestartet!")

    def _blink_loop(self):
        while True:
            self.blink_an = not self.blink_an
            time.sleep(0.1)  # 5Hz

    def _lade_sensoren(self):
        # Drehzahl
        try:
            from sensors.drehzahl import Drehzahlsensor
            self.drehzahl = Drehzahlsensor()
        except Exception as e:
            print(f"Drehzahl nicht verfuegbar: {e}")
            self.drehzahl = None

        # GPS
        try:
            from sensors.gps_modul import GPS
            self.gps = GPS()
        except Exception as e:
            print(f"GPS nicht verfuegbar: {e}")
            self.gps = None

        # Temperaturen
        try:
            from sensors.temperaturen import Temperaturen
            self.temps = Temperaturen()
        except Exception as e:
            print(f"Temperaturen nicht verfuegbar: {e}")
            self.temps = None

        # Analogsensoren
        try:
            from sensors.analogsensoren import Analogsensoren
            self.analog = Analogsensoren()
        except Exception as e:
            print(f"Analogsensoren nicht verfuegbar: {e}")
            self.analog = None

        # Beschleunigung
        try:
            from sensors.beschleunigung import MPU6050
            self.mpu = MPU6050()
        except Exception as e:
            print(f"MPU6050 nicht verfuegbar: {e}")
            self.mpu = None

        # Gangerkennung
        try:
            from sensors.gang import Gangerkennung
            self.gang_sensor = Gangerkennung()
        except Exception as e:
            print(f"Gangerkennung nicht verfuegbar: {e}")
            self.gang_sensor = None

        # Tasten und LEDs
        try:
            from sensors.tasten_leds import Tasten, MCP23017, LEDSteuerung
            self.mcp    = MCP23017()
            self.leds   = LEDSteuerung(self.mcp)
            self.tasten = Tasten()
        except Exception as e:
            print(f"Tasten/LEDs nicht verfuegbar: {e}")
            self.tasten = None
            self.leds   = None
            self.mcp    = None

    def _update_loop(self):
        while True:
            daten     = {}
            warnungen = []

            # Drehzahl
            if self.drehzahl:
                daten['rpm'] = self.drehzahl.get_rpm()
            else:
                daten['rpm'] = 0

            # Gang
            if self.gang_sensor:
                daten['gang'] = self.gang_sensor.get_gang()
            else:
                daten['gang'] = 0

            # GPS
            if self.gps:
                gps = self.gps.get_daten()
                daten['geschwindigkeit'] = gps['geschwindigkeit']
                daten['gps_fix']         = gps['fix']
                daten['distanz']         = gps['distanz']
            else:
                daten['geschwindigkeit'] = 0.0
                daten['gps_fix']         = False
                daten['distanz']         = 0.0

            # Temperaturen
            if self.temps:
                temps = self.temps.get_daten()
                daten['oel_temp']    = temps['oel']
                daten['wasser_temp'] = temps['wasser']
                daten['aussen_temp'] = temps['aussen']
                if temps['oel_warn']:
                    warnungen.append(
                        f"Oeltemp kritisch: {temps['oel']}°C")
                if temps['wasser_warn']:
                    warnungen.append(
                        f"Wassertemp kritisch: {temps['wasser']}°C")
            else:
                daten['oel_temp']    = 0.0
                daten['wasser_temp'] = 0.0
                daten['aussen_temp'] = 0.0

            # Analogsensoren
            if self.analog:
                analog = self.analog.get_daten()
                daten['oeldruck']  = analog['oeldruck']
                daten['koso_temp'] = analog['koso_temp']
                if analog['oeldruck_warn'] and analog['oeldruck'] > 0.1:
                    warnungen.append(
                        f"Oeldruck niedrig: {analog['oeldruck']} bar")
            else:
                daten['oeldruck']  = 0.0
                daten['koso_temp'] = 0.0

            # Beschleunigung
            if self.mpu:
                mpu = self.mpu.get_daten()
                daten['g_lateral']      = mpu['g_lateral']
                daten['g_longitudinal'] = mpu['g_longitudinal']
                daten['max_g_lateral']  = mpu['max_g_lateral']
                daten['max_g_longi']    = mpu['max_g_longi']
            else:
                daten['g_lateral']      = 0.0
                daten['g_longitudinal'] = 0.0
                daten['max_g_lateral']  = 0.0
                daten['max_g_longi']    = 0.0

            # LEDs – synchron mit Display Blink
            if self.leds:
                rpm = daten['rpm']
                if rpm >= WARN_RPM:
                    if self.blink_an:
                        self.leds.alle_an()
                    else:
                        self.leds.alle_aus()
                else:
                    self.leds.setze_rpm(rpm)

            daten['warnungen'] = warnungen

            with self.lock:
                self.sensordaten.update(daten)

            time.sleep(0.05)

    def get_daten(self):
        with self.lock:
            daten = self.sensordaten.copy()
            daten['rundenzeit']     = time.time() - self.runden_start
            daten['session_zeit']   = time.time() - self.session_start
            daten['aktuelle_runde'] = self.aktuelle_runde
            daten['beste_zeit']     = self.beste_zeit
            daten['rundenzeiten']   = self.rundenzeiten.copy()
            return daten

    def neue_runde(self):
        jetzt      = time.time()
        rundenzeit = jetzt - self.runden_start
        if self.beste_zeit is None or rundenzeit < self.beste_zeit:
            self.beste_zeit = rundenzeit
        self.rundenzeiten.append(rundenzeit)
        self.aktuelle_runde += 1
        self.runden_start    = jetzt
        if self.gps:
            self.gps.reset_distanz()
        self._speichere_rundenzeiten()
        print(f"Neue Runde! Zeit: {self._fmt_zeit(rundenzeit)}")
        return rundenzeit

    def reset_g_max(self):
        if self.mpu:
            self.mpu.reset_max()

    def _fmt_zeit(self, sekunden):
        m  = int(sekunden / 60)
        s  = int(sekunden % 60)
        ms = int((sekunden % 1) * 1000)
        return f"{m}:{s:02d}.{ms:03d}"

    def _speichere_rundenzeiten(self):
        try:
            with open(RUNDEN_DATEI, 'w') as f:
                json.dump({
                    'rundenzeiten': self.rundenzeiten,
                    'beste_zeit':   self.beste_zeit
                }, f)
        except Exception as e:
            print(f"Speicherfehler: {e}")


if __name__ == "__main__":
    print("Teste Sensor Manager – Strg+C zum Beenden")
    manager = SensorManager()
    try:
        while True:
            d = manager.get_daten()
            print(f"RPM: {d['rpm']} | "
                  f"Gang: {d['gang']} | "
                  f"Speed: {d['geschwindigkeit']:.1f} km/h")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("Beendet")
