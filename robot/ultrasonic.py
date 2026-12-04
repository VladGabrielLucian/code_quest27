"""HC-SR04 front distance sensor.

A 10 us pulse on Trig makes it send 8 bursts of 40 kHz sound and hold Echo high until the echo
returns, so distance = Echo high time * speed of sound / 2 (there and back). Reliable ~3 cm..2 m.
"""
from time import sleep

import config

_front = None


def init():
    global _front
    from gpiozero import DistanceSensor  # imported here so the logic can be tested on a PC
    # gpiozero triggers the sensor in its own thread and times Echo from kernel edge timestamps.
    # queue_len=3: median of the last 3 readings drops single bad echoes with little lag.
    # partial=True: never block waiting for readings (a dead sensor reads 0 = "too close" = stop).
    _front = DistanceSensor(echo=config.US_ECHO, trigger=config.US_TRIG,
                            max_distance=2, queue_len=3, partial=True)


def front_cm():
    """cm to the nearest thing in front. 200 = nothing within 2 m, 0 = no readings (check wiring)."""
    return _front.distance * 100


def test():
    """Hold a flat object at 10, 20 and 50 cm (ruler) and compare. Ctrl+C to quit."""
    init()
    while True:
        print(f"front: {front_cm():5.1f} cm")
        sleep(0.2)


if __name__ == "__main__":
    test()
