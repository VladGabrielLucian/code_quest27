"""L298N driver: one channel per side of the car (differential steering, no servo). Like Hbridge* at NXP.

ENA/ENB jumpers stay ON, so EN is always high and the speed is PWM on the IN pins. gpiozero makes
that PWM in software, so any GPIO works. In the low part of each PWM period both IN pins are low
with EN high = the L298N's "fast motor stop" (brake), so speed follows the duty cycle fairly linearly.
"""
from time import sleep

import config

_left = _right = None


def init():
    global _left, _right
    from gpiozero import Motor  # imported here so the logic can be tested on a PC without gpiozero
    _right = Motor(forward=config.IN2, backward=config.IN1)
    _left = Motor(forward=config.IN4, backward=config.IN3)


def set_speed(left, right):
    """-100..100 % per side, negative = backwards (like HbridgeSetSpeed)."""
    _left.value = max(-100, min(100, left)) / 100
    _right.value = max(-100, min(100, right)) / 100


def stop():
    set_speed(0, 0)


def test():
    """Car on a box, wheels in the air. Check that each step does what it prints."""
    init()
    steps = [("RIGHT side forward", 0, 60), ("LEFT side forward", 60, 0),
             ("both backward", -60, -60), ("pivot LEFT (left back, right forward)", -60, 60)]
    try:
        for name, left, right in steps:
            print(name)
            set_speed(left, right)
            sleep(2)
            stop()
            sleep(1)
        # Dead zone: at low duty the motors only hum. Note where they start turning, then repeat
        # on the floor (more load) and press Ctrl+C when it moves: that is config.MIN_SPEED.
        for duty in range(0, 101, 10):
            print(f"both forward {duty}%")
            set_speed(duty, duty)
            sleep(1.5)
    finally:
        stop()  # also runs on Ctrl+C, so the car never keeps driving


if __name__ == "__main__":
    test()
