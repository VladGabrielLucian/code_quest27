"""Runs on a PC, no hardware: checks the conventions the robot relies on. python robot/test_logic.py"""
import config
import line_sensor
from main import follow

# Line position from the 3 sensors (left, centre, right)
assert line_sensor.error((True, False, False)) == -1
assert line_sensor.error((True, True, False)) == -0.5
assert line_sensor.error((False, True, False)) == 0
assert line_sensor.error((False, True, True)) == 0.5
assert line_sensor.error((False, False, True)) == 1
assert line_sensor.error((False, False, False)) is None
# Fork / junction (left and right both on): take the preferred branch
assert line_sensor.error((True, True, True)) == 0
assert line_sensor.error((True, True, True), prefer=-1) == -1
assert line_sensor.error((True, False, True), prefer=1) == 1

# PD: centred = straight at base speed; line on the right = left side faster = turn right
assert follow(0.0, 0.0) == (config.BASE_SPEED, config.BASE_SPEED)
left, right = follow(1.0, 1.0)
assert left > right, "line on the right must speed up the left side"
left, right = follow(-1.0, -1.0)
assert left < right, "line on the left must speed up the right side"
print("logic OK")
