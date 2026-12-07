# Run this on the main Raspberry Pi to trigger the ring light demo on the RP2040 board.
# The RP2040 board must be running demo/code.py (see README) for this to work.

from gpiozero import DigitalOutputDevice
from time import sleep

# Wire GPIO 26 (physical pin 37) on the Pi to GP17 on the RP2040 board.
# The Pi and the RP2040 board must share a GND.
trigger = DigitalOutputDevice(26)   # BCM GPIO 26 (physical pin 37) -> RP2040 GP17

def run_led_demo():
    trigger.on()
    sleep(0.05)      # 50 ms pulse (must be > 5 ms)
    trigger.off()

run_led_demo()
