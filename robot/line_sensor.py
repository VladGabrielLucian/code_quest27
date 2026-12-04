"""Funduino Tracker Sensor V1.0: 3 IR reflective sensors (left, centre, right), digital outputs.

Each channel = IR LED + phototransistor. The wooden floor reflects the IR back, black tape absorbs
it; a comparator on the board (threshold = that channel's blue pot) turns this into a 0/1.
"""
from time import sleep

import config

_sensors = []


def init():
    global _sensors
    from gpiozero import DigitalInputDevice  # imported here so error() can be tested on a PC
    _sensors = [DigitalInputDevice(pin) for pin in config.IR_PINS]


def read():
    """(left, centre, right): True where that sensor is over the line."""
    return tuple(s.value == config.IR_ON_LINE for s in _sensors)


def error(ir, prefer=0):
    """Line position from a read(): -1 = far left, 0 = centred, +1 = far right, None = lost.

    Average position (-1, 0, +1) of the sensors that see the line, so two at once give
    -0.5 / +0.5: only 5 steps. All three on (a crossing line) also gives 0.
    prefer: at a fork or junction (left AND right see a line) steer -1 = left branch, +1 = right.
    """
    if prefer and ir[0] and ir[2]:
        return float(prefer)
    seen = [pos for pos, on in zip((-1, 0, 1), ir) if on]
    return sum(seen) / len(seen) if seen else None


def test():
    """Slide black tape under each sensor: the matching L/C/R must flip. Ctrl+C to quit.
    If L and R are swapped (board mounted upside down), swap the first and last pin in config.IR_PINS."""
    init()
    while True:
        ir = read()
        print(f"L={ir[0]:d} C={ir[1]:d} R={ir[2]:d}  error={error(ir)}")
        sleep(0.2)


if __name__ == "__main__":
    test()
