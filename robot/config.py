"""Every pin and tuning value in one place. Pins are BCM GPIO numbers, (header pin) in the comment.

If the wiring differs, change it here only. Each driver has a self-test:
python3 line_sensor.py / ultrasonic.py / motors.py / camera.py
"""

# L298N, ENA/ENB jumpers ON (speed = PWM on the IN pins). Directions: docs/LN298 motor connections.png
IN1 = 19  # (35) right side backward
IN2 = 16  # (36) right side forward
IN3 = 26  # (37) left side backward
IN4 = 20  # (38) left side forward

# IR tracker, powered from 3.3 V
IR_PINS = (17, 27, 22)  # (11, 13, 15) left, centre, right
IR_ON_LINE = 0          # your board outputs 0 over the black tape (measured on the track)

# HC-SR04 front. On 5 V its Echo goes through the 1k/2k divider
US_TRIG = 23  # (16)
US_ECHO = 24  # (18)

# Camera Module 3, any CAM/DISP port
CAM_SIZE = (640, 480)  # Matei's thresholds and areas are tuned at 640 px width
CAM_FLIP = False       # True if first.jpg in the run folder is upside down (left/right arrows would swap)

# Main loop and line following: the PD from NXP 2026 "COD PERFECT", rescaled for 3 digital sensors
DT = 0.02         # s per loop = 50 Hz
KP = 30.0         # % speed difference per unit of error (error -1..+1; 40 zig-zagged: inner wheel reversed)
KD = 0.3          # damps the overshoot when the error jumps (NXP: 4.5 per loop, no dt)
BASE_SPEED = 48   # %
MIN_SPEED = 35    # % where the wheels still turn on the floor: measure with `python3 motors.py`
BRAKE = 13.0      # % slower per unit of |error| (NXP BRAKE_COEFF): 48 -> 35 in a full turn
LOST_ERROR = 3.0  # error used while no sensor sees the line, signed towards where it was last seen (strong: zig-zag)

# --drive demo behaviour (main.py)
STOP_CM = 10           # stop this close to the obstacle (HC-SR04 is unreliable under ~3 cm)
APPROACH_CM = 35       # start slowing down from here
REVERSE_SPEED = 40     # % backwards, straight (IR can't steer in reverse: it is at the front)
REVERSE_CM = 45        # reverse until the obstacle is this far: box-to-fork distance + margin, measure it
REVERSE_MAX_S = 4.0    # never reverse longer than this
SLOW_SCALE = 0.6       # fuel sign: base speed factor
FAST_SCALE = 1.4       # lightning sign: base speed factor
TURN_WINDOW_S = 5.0    # after a turn arrow, the next fork/junction within this time goes that way
CIRCLE_LAP_S = 6.0     # one lap around the circle sign: time it on the track (laps are timed, not counted)
SIGN_COOLDOWN_S = 8.0  # act on a sign once, not on every frame it stays in view
OBEY_LIGHT = True      # set False if the light detector stops the car for no reason
RED_MAX_S = 65         # safety: drive on after this long at red even without seeing GREEN

LOG_DIR = "~/robot_logs"  # on the Pi's SD card, one folder per run
