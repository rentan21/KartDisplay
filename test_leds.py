# ============================================
# KartDisplay – LED Test manuell
# Enter druecken fuer naechste LED
# ============================================
import smbus2
import time

ADRESSE = 0x27
IODIRA  = 0x00
IODIRB  = 0x01
GPIOA   = 0x12
GPIOB   = 0x13

bus = smbus2.SMBus(1)
bus.write_byte_data(ADRESSE, IODIRA, 0x00)
bus.write_byte_data(ADRESSE, IODIRB, 0x00)
bus.write_byte_data(ADRESSE, GPIOA, 0x00)
bus.write_byte_data(ADRESSE, GPIOB, 0x00)

print("LED Test – druecke ENTER fuer naechste LED")
print("Schreib auf welche LED bei welchem Pin leuchtet!")
print("")

try:
    # Port A
    for pin in range(8):
        bus.write_byte_data(ADRESSE, GPIOA, 0x00)
        bus.write_byte_data(ADRESSE, GPIOB, 0x00)
        muster = 1 << pin
        bus.write_byte_data(ADRESSE, GPIOA, muster)
        input(f"Port A – Pin A{pin} leuchtet – Enter fuer naechste")

    # Port B
    for pin in range(8):
        bus.write_byte_data(ADRESSE, GPIOA, 0x00)
        bus.write_byte_data(ADRESSE, GPIOB, 0x00)
        muster = 1 << pin
        bus.write_byte_data(ADRESSE, GPIOB, muster)
        input(f"Port B – Pin B{pin} leuchtet – Enter fuer naechste")

    print("Alle Pins getestet!")

except KeyboardInterrupt:
    pass
finally:
    bus.write_byte_data(ADRESSE, GPIOA, 0x00)
    bus.write_byte_data(ADRESSE, GPIOB, 0x00)
    print("Alle LEDs aus")
