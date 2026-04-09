# ============================================
# KartDisplay – Lenkradtasten und LED Steuerung
# Tasten: GPIO 5/6
# LEDs: MCP23017 ueber I2C (Adresse 0x27)
# ============================================
import time
import threading
import smbus2
from config.settings import GPIO_TASTE_1, GPIO_TASTE_2, I2C_MCP23017

IODIRA = 0x00
IODIRB = 0x01
GPIOA  = 0x12
GPIOB  = 0x13

class MCP23017:
    def __init__(self, adresse=I2C_MCP23017):
        self.bus     = smbus2.SMBus(1)
        self.adresse = adresse
        self.aktiv   = False
        try:
            self.bus.write_byte_data(self.adresse, IODIRA, 0x00)
            self.bus.write_byte_data(self.adresse, IODIRB, 0x00)
            self.bus.write_byte_data(self.adresse, GPIOA,  0x00)
            self.bus.write_byte_data(self.adresse, GPIOB,  0x00)
            self.aktiv = True
            print(f"MCP23017 gestartet auf I2C 0x{self.adresse:02X}")
        except Exception as e:
            print(f"MCP23017 Fehler: {e}")

    def setze_leds(self, port_a, port_b):
        if not self.aktiv:
            return
        try:
            self.bus.write_byte_data(self.adresse, GPIOA, port_a)
            self.bus.write_byte_data(self.adresse, GPIOB, port_b)
        except Exception as e:
            print(f"MCP23017 Schreibfehler: {e}")

    def alle_aus(self):
        self.setze_leds(0x00, 0x00)

    def alle_an(self):
        self.setze_leds(0xFF, 0xFF)


class LEDSteuerung:
    def __init__(self, mcp):
        self.mcp = mcp

        # Zuordnung LED Nummer -> (Port, Pin)
        self.LED_PINS = {
            1: ('A', 0),
            2: ('B', 2),
            3: ('A', 2),
            4: ('A', 5),
            5: ('A', 7),
            6: ('A', 3),
            7: ('B', 4),
            8: ('B', 6),
            9: ('B', 0),
        }

        self.port_a = 0x00
        self.port_b = 0x00

    def _setze_led(self, led_nr, an):
        if led_nr not in self.LED_PINS:
            return
        port, pin = self.LED_PINS[led_nr]
        bit = 1 << pin
        if port == 'A':
            if an:
                self.port_a |= bit
            else:
                self.port_a &= ~bit
        else:
            if an:
                self.port_b |= bit
            else:
                self.port_b &= ~bit

    def _schreibe(self):
        self.mcp.setze_leds(self.port_a, self.port_b)

    def alle_aus(self):
        self.port_a = 0x00
        self.port_b = 0x00
        self._schreibe()

    def alle_an(self):
        self.port_a = 0x00
        self.port_b = 0x00
        for led_nr in self.LED_PINS:
            self._setze_led(led_nr, True)
        self._schreibe()

    def setze_rpm(self, rpm, max_rpm=11000):
        if not self.mcp.aktiv:
            return
        pct   = min(rpm / max_rpm, 1.0)
        aktiv = int(pct * 9)
        self.port_a = 0x00
        self.port_b = 0x00
        for led_nr in range(1, aktiv + 1):
            self._setze_led(led_nr, True)
        self._schreibe()


class Tasten:
    def __init__(self):
        self.taste1 = None
        self.taste2 = None
        self._t1_start = None
        self._t2_start = None
        self._lang_schwelle = 0.8

        self.taste1_kurz_callback = None
        self.taste1_lang_callback = None
        self.taste2_kurz_callback = None
        self.taste2_lang_callback = None
        self.beide_callback       = None

        try:
            from gpiozero import Button
            self.taste1 = Button(
                GPIO_TASTE_1, pull_up=True, bounce_time=0.05)
            self.taste2 = Button(
                GPIO_TASTE_2, pull_up=True, bounce_time=0.05)
            self.taste1.when_pressed  = self._t1_gedrueckt
            self.taste1.when_released = self._t1_losgelassen
            self.taste2.when_pressed  = self._t2_gedrueckt
            self.taste2.when_released = self._t2_losgelassen
            print(f"Tasten gestartet: GPIO{GPIO_TASTE_1} und GPIO{GPIO_TASTE_2}")
        except Exception as e:
            print(f"Tasten nicht verfuegbar: {e}")

    def _t1_gedrueckt(self):
        self._t1_start = time.time()
        if self.taste2 and self.taste2.is_pressed:
            if self.beide_callback:
                self.beide_callback()

    def _t1_losgelassen(self):
        if self._t1_start is None:
            return
        dauer = time.time() - self._t1_start
        self._t1_start = None
        if dauer >= self._lang_schwelle:
            if self.taste1_lang_callback:
                self.taste1_lang_callback()
        else:
            if self.taste1_kurz_callback:
                self.taste1_kurz_callback()

    def _t2_gedrueckt(self):
        self._t2_start = time.time()

    def _t2_losgelassen(self):
        if self._t2_start is None:
            return
        dauer = time.time() - self._t2_start
        self._t2_start = None
        if dauer >= self._lang_schwelle:
            if self.taste2_lang_callback:
                self.taste2_lang_callback()
        else:
            if self.taste2_kurz_callback:
                self.taste2_kurz_callback()

    def registriere_callbacks(self,
                               t1_kurz=None, t1_lang=None,
                               t2_kurz=None, t2_lang=None,
                               beide=None):
        self.taste1_kurz_callback = t1_kurz
        self.taste1_lang_callback = t1_lang
        self.taste2_kurz_callback = t2_kurz
        self.taste2_lang_callback = t2_lang
        self.beide_callback       = beide


if __name__ == "__main__":
    print("Teste LEDs – Strg+C zum Beenden")
    mcp  = MCP23017()
    leds = LEDSteuerung(mcp)
    try:
        while True:
            for rpm in range(0, 11001, 200):
                leds.setze_rpm(rpm)
                time.sleep(0.05)
            leds.alle_aus()
            time.sleep(0.5)
    except KeyboardInterrupt:
        leds.alle_aus()
        print("Beendet")
