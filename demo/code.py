"""
LED test for custom RP2040 board - 8 LEDs via STP16CPC26 LED driver

Wiring:
  GP15 -> LE   (latch enable: high pulse copies shift register to outputs)
  GP16 -> OE   (output enable, ACTIVE LOW; PWM'd for global brightness)
  GP18 -> CLK  (SPI0 SCK)
  GP19 -> SDI  (SPI0 TX)
  GP17 <- Raspberry Pi GPIO, active high (demo runs once per rising edge)
  OUT0..OUT7 -> LEDs (assumed to be D4..D11 on the schematic)

The STP16 is a 16-bit shift register with constant-current sink outputs.
Data is clocked in MSB first on CLK rising edge; the first bit shifted in
ends up at OUT15, the last at OUT0. A '1' bit turns that output (LED) on.

Tests:
  1. Identify     - light each output alone, in order, name printed
  2. All on/off   - flash all 8 together
  3. Chase        - single LED runs back and forth
  4. Binary count - count 0-255 (OUT0 = LSB)
  5. Brightness   - fade all LEDs via PWM on OE
"""

import time
import board
import busio
import digitalio
import pwmio

NUM_LEDS = 8
LED_LABELS = ["OUT{} (D{})".format(i, i + 4) for i in range(NUM_LEDS)]

SPI_BAUD = 1_000_000     # STP16 handles up to 30 MHz; 1 MHz is plenty
OE_PWM_FREQ = 1000       # Hz
MAX_DUTY = 65535

# Trigger input, driven by a Raspberry Pi GPIO output (3.3 V push-pull).
# Active high: Pi drives the pin HIGH to start the demo. The pull-down keeps
# the input low while the Pi's pin is floating (e.g. during Pi boot).
# Pi GND must be connected to this board's GND.
TRIGGER_PIN = board.GP17
TRIGGER_ACTIVE = True
TRIGGER_PULL = digitalio.Pull.DOWN
DEBOUNCE = 0.005         # seconds; Pi output is clean, this just rejects glitches

# --- Hardware setup -------------------------------------------------------

spi = busio.SPI(clock=board.GP18, MOSI=board.GP19)
while not spi.try_lock():
    pass
spi.configure(baudrate=SPI_BAUD, polarity=0, phase=0, bits=8)

latch = digitalio.DigitalInOut(board.GP15)
latch.switch_to_output(value=False)

# OE is active low: duty 0 = always enabled (full bright), 65535 = off
oe = pwmio.PWMOut(board.GP16, frequency=OE_PWM_FREQ, duty_cycle=MAX_DUTY)

_buf = bytearray(2)


def write_leds(bits):
    """Send a 16-bit pattern to the STP16 and latch it. Bit n = OUTn."""
    _buf[0] = (bits >> 8) & 0xFF   # OUT15..OUT8 (shifted first)
    _buf[1] = bits & 0xFF          # OUT7..OUT0
    spi.write(_buf)
    latch.value = True             # data transparent while LE high
    latch.value = False            # latched on falling edge


def brightness(level):
    """Global brightness 0.0-1.0 via OE (active low)."""
    level = max(0.0, min(1.0, level))
    oe.duty_cycle = int(MAX_DUTY * (1.0 - level))


# --- Tests ----------------------------------------------------------------

ALL_ON = (1 << NUM_LEDS) - 1


def test_identify(hold=0.5):
    print("[1] Identify each LED")
    for i in range(NUM_LEDS):
        print("    " + LED_LABELS[i])
        write_leds(1 << i)
        time.sleep(hold)
    write_leds(0)


def test_all(count=3, delay=0.3):
    print("[2] All on/off x{}".format(count))
    for _ in range(count):
        write_leds(ALL_ON)
        time.sleep(delay)
        write_leds(0)
        time.sleep(delay)


def test_chase(passes=3, delay=0.06):
    print("[3] Chase")
    order = list(range(NUM_LEDS)) + list(range(NUM_LEDS - 2, 0, -1))
    for _ in range(passes):
        for i in order:
            write_leds(1 << i)
            time.sleep(delay)
    write_leds(0)


def test_binary(delay=0.02):
    print("[4] Binary count 0-255 (OUT0 = bit 0)")
    for n in range(256):
        write_leds(n)
        time.sleep(delay)
    write_leds(0)


def test_brightness(cycles=2, steps=60, step_time=0.01):
    print("[5] Brightness fade (PWM on OE)")
    write_leds(ALL_ON)
    for _ in range(cycles):
        for i in list(range(steps + 1)) + list(range(steps, -1, -1)):
            brightness((i / steps) ** 2)   # squared = perceptually smoother
            time.sleep(step_time)
    for pct in (25, 50, 75, 100):
        print("    {}%".format(pct))
        brightness(pct / 100)
        time.sleep(0.5)
    write_leds(0)
    brightness(1.0)


# --- Main -----------------------------------------------------------------

print("=== RP2040 + STP16CPC26 LED Test ===")
write_leds(0)        # clear random power-up state before enabling outputs
brightness(1.0)

trigger = digitalio.DigitalInOut(TRIGGER_PIN)
trigger.switch_to_input(pull=TRIGGER_PULL)


def is_triggered():
    return trigger.value == TRIGGER_ACTIVE


def wait_for_trigger():
    # Require release first so a held trigger doesn't auto-repeat
    while is_triggered():
        time.sleep(0.01)
    while True:
        if is_triggered():
            time.sleep(DEBOUNCE)
            if is_triggered():     # still active after debounce -> real
                return
        time.sleep(0.005)


round_num = 1
while True:
    print("\nWaiting for trigger on GP17...")
    wait_for_trigger()
    print("--- Triggered: round {} ---".format(round_num))
    try:
        test_identify()
        test_all()
        test_chase()
        test_binary()
        test_brightness()
        print("Round done - check that every LED lit in each test")
    except Exception as e:
        print("FAIL: {}".format(e))
        write_leds(0)
    round_num += 1
