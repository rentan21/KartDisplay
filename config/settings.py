# ============================================
# KartDisplay – Zentrale Konfiguration
# ============================================

# GPIO Pins
GPIO_DREHZAHL = 27
GPIO_TASTE_1  = 5
GPIO_TASTE_2  = 6
GPIO_DS18B20  = 4

# Gangerkennung
GPIO_SCHALT_HOCH   = 16
GPIO_SCHALT_RUNTER = 20
GPIO_NEUTRAL       = 21

# SPI – MAX6675 Temperatursensoren
MAX6675_OEL_CS    = 24
MAX6675_WASSER_CS = 25

# I2C Adressen
I2C_MPU6050  = 0x68
I2C_MCP23017 = 0x27  # wird später ausgelesen

# MCP3008 Kanaele (Analogsensoren)
MCP3008_KOSO_KANAL    = 0
MCP3008_OELDRUCK_KANAL = 1

# Motor – Drehzahl
MAX_RPM       = 11000
WARN_RPM      = 9200
REDLINE_RPM   = 9200
# Impulse pro Umdrehung (Doppelfunken 4-Zylinder = 4)
IMPULSE_PRO_U = 4

# Temperatur Grenzwerte
WASSER_WARN_TEMP  = 105  # Grad Celsius
WASSER_MAX_TEMP   = 140
OEL_WARN_TEMP     = 130
OEL_MAX_TEMP      = 160
AUSSEN_MIN_TEMP   = -20
AUSSEN_MAX_TEMP   = 60

# Oeldruck Grenzwerte
OELDRUCK_MIN_WARN = 1.5  # bar
OELDRUCK_MAX      = 8.0

# Display
DISPLAY_BREITE  = 1024
DISPLAY_HOEHE   = 600
FPS             = 30

# WLAN Datenserver
SERVER_PORT = 5000

# Rundenzeiten
RUNDEN_DATEI = '/home/kart/kartdisplay/data/rundenzeiten.json'
