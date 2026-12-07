# CLCE Ring Light

Provision new board [as Pico](https://circuitpython.org/board/raspberry_pi_pico/)
- The GPIO25 LED matches the Pico's, and should show status

Deploy code:
```sh
./deploy.sh
```

Main components
STP16CPC26P

## LED demo

[`demo/code.py`](demo/code.py) is a standalone LED test/demo for the 8 LEDs on
STP16 outputs OUT0–OUT7. It waits for a trigger, then runs once: identify each
LED, all on/off, chase, binary count, and a brightness fade.

Pins: GP15 = LE, GP16 = OE (PWM for brightness), GP18 = CLK, GP19 = SDI,
GP17 = trigger input.

Trigger: drive GP17 high from a Raspberry Pi GPIO (3.3 V) for at least 5 ms.
The Pi and the board must share a GND.

`deploy.sh` does not copy the demo. To load it onto the board:
```sh
cp demo/code.py /Volumes/CIRCUITPY/code.py
```
