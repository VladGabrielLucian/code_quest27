"""Robot main loop, NXP style: init every driver, then one fixed-rate loop.

python3 main.py          MONITOR: motors off, prints and logs what every sensor sees
python3 main.py --drive  the demo: line following + obstacle + signs + traffic light
  add --wait-green       don't move until the camera confirms GREEN (start at the traffic light)
  add --no-light         ignore the traffic light completely
Ctrl+C stops the motors. Log: ~/robot_logs/<date_time>/log.csv, plus the camera photos.

--drive behaviour (every number is in config.py):
  line      PD on the IR line position (the NXP loop); at forks keep LEFT until the obstacle is done
  obstacle  slow down from APPROACH_CM, stop at STOP_CM, reverse to REVERSE_CM, then keep RIGHT at forks
  signs     fuel = slow, lightning = fast, turn arrow = take that side at the next fork/junction,
            circle N = keep following for N * CIRCLE_LAP_S seconds (timed, not counted)
  light     RED = stop until GREEN (RED_MAX_S as a safety)
"""
import csv
import math
import os
import signal
import sys
import time

import config
import line_sensor
import motors
import ultrasonic


def follow(e, e_prev, base=config.BASE_SPEED):
    """One PD step, as in the NXP main loop. Steering = speed difference between the two sides."""
    u = config.KP * e + config.KD * (e - e_prev) / config.DT
    u = max(-100.0, min(100.0, u))
    speed = max(config.MIN_SPEED, base - config.BRAKE * abs(e))
    return speed + u, speed - u  # e > 0: line to the right -> left side faster -> turns right


def main():
    drive = "--drive" in sys.argv
    obey_light = config.OBEY_LIGHT and "--no-light" not in sys.argv
    wait_green = obey_light and "--wait-green" in sys.argv
    run_dir = os.path.join(os.path.expanduser(config.LOG_DIR), time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(run_dir)
    for sig in (signal.SIGTERM, signal.SIGHUP):  # killed / SSH window closed: still stop the motors
        signal.signal(sig, lambda *_: sys.exit(0))

    motors.init()
    line_sensor.init()
    ultrasonic.init()
    try:
        import camera
        camera.init(run_dir)
    except Exception as exc:  # no camera or OpenCV: keep testing the other sensors
        print(f"camera off: {exc}")
        camera = None

    log = open(os.path.join(run_dir, "log.csv"), "w", newline="", buffering=1)
    out = csv.writer(log)
    out.writerow(["t", "state", "ir_l", "ir_c", "ir_r", "error", "front_cm", "sign", "sign_conf",
                  "light", "cam_fps", "left", "right", "loop_ms", "scale", "fork"])
    light_txt = "wait for GREEN, stop on RED" if wait_green else "stop on RED" if obey_light else "light ignored"
    print(f"{'DRIVE (' + light_txt + ')' if drive else 'MONITOR'} mode, logging to {run_dir}")

    state, e_prev, i = "MONITOR", 0.0, 0
    scale, prefer = 1.0, -1                  # speed factor from signs; fork side: -1 left, +1 right
    turn_side, turn_until, circle_until = 0, 0.0, 0.0
    acted = {}                               # sign label -> time it was last acted on
    obstacle, t_obs, red_since = "NONE", 0.0, None   # obstacle: NONE -> STOP -> REVERSE -> NONE
    t0 = next_t = time.monotonic()
    try:
        while True:
            t = time.monotonic()
            front = ultrasonic.front_cm()
            cam = camera.latest if camera else {}
            sign, light, fps = cam.get("sign"), cam.get("light"), cam.get("fps", 0.0)

            if drive:
                # Signs: act once per appearance (it stays in view for many frames)
                if sign and t >= circle_until and t - acted.get(sign[0], -1e9) > config.SIGN_COOLDOWN_S:
                    acted[sign[0]] = t
                    if sign[0] == "fuel":
                        scale = config.SLOW_SCALE
                    elif sign[0] == "lightning":
                        scale = config.FAST_SCALE
                    elif sign[0] in ("turn_left", "turn_right"):
                        turn_side = -1 if sign[0] == "turn_left" else 1
                        turn_until = t + config.TURN_WINDOW_S
                    else:  # circle_2 / circle_3 / circle_4
                        circle_until = t + int(sign[0][-1]) * config.CIRCLE_LAP_S
                        acted[sign[0]] = circle_until  # cooldown counts from the end of the laps
                    print(f">>> sign: {sign[0]}")
                # Traffic light
                if wait_green and light == "GREEN":
                    wait_green = False
                    print(">>> GREEN: go")
                if obey_light and light == "RED" and red_since is None:
                    red_since = t
                if red_since is not None and (light == "GREEN" or t - red_since > config.RED_MAX_S):
                    red_since = None
                # Obstacle at the Y: stop close, reverse back before the fork, then take the right branch
                if obstacle == "NONE" and 0 < front < config.STOP_CM:
                    obstacle, t_obs = "STOP", t
                elif obstacle == "STOP" and t - t_obs > 1.0:
                    obstacle, t_obs = "REVERSE", t
                elif obstacle == "REVERSE" and (front > config.REVERSE_CM or t - t_obs > config.REVERSE_MAX_S):
                    obstacle, prefer = "NONE", 1

            side = (turn_side if t < turn_until else prefer) if drive else 0
            ir = line_sensor.read()
            e = line_sensor.error(ir, side)
            lost = e is None
            if lost:  # keep turning towards the side the line was last seen (NXP decayed it to 0)
                e = math.copysign(config.LOST_ERROR, e_prev) if e_prev else 0.0

            left = right = 0.0
            if not drive:
                state = "MONITOR"
            elif wait_green:
                state = "WAIT_GRN"
            elif front <= 0:
                state = "NO_SONAR"  # no echo readings at all: don't drive blind
            elif red_since is not None:
                state = "RED_LIGHT"
            elif obstacle == "STOP":
                state = "OBSTACLE"
            elif obstacle == "REVERSE":
                state = "REVERSE"
                left = right = -config.REVERSE_SPEED
            else:
                base = config.BASE_SPEED * scale
                if front < config.APPROACH_CM:  # closer = slower, so it stops close without hitting
                    base *= (front - config.STOP_CM) / (config.APPROACH_CM - config.STOP_CM)
                state = "CIRCLE" if t < circle_until else "LOST" if lost else "FOLLOW"
                left, right = follow(e, e_prev, base)
            motors.set_speed(left, right)
            e_prev = e
            loop_ms = (time.monotonic() - t) * 1000

            fork = {-1: "L", 0: "-", 1: "R"}[side]
            out.writerow([f"{t - t0:.3f}", state, *(int(b) for b in ir), f"{e:.2f}", f"{front:.1f}",
                          sign[0] if sign else "", sign[1] if sign else "", light or "",
                          f"{fps:.1f}", round(left), round(right), f"{loop_ms:.1f}", scale, fork])
            if i % 10 == 0:  # 5 lines per second on screen, every loop in the log
                e_txt = "LOST" if lost else f"{e:+.1f}"
                sign_txt = f"{sign[0]}({sign[1]:.2f})" if sign else "-"
                print(f"{state:9} x{scale:.1f} fork={fork} IR {ir[0]:d}{ir[1]:d}{ir[2]:d} e={e_txt:>5} "
                      f"front={front:5.1f}cm sign={sign_txt:16} light={light or '-':5} cam={fps:4.1f}fps "
                      f"L={left:4.0f} R={right:4.0f}")
            i += 1

            next_t += config.DT
            delay = next_t - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            else:
                next_t = time.monotonic()  # overran: don't try to catch up
    except KeyboardInterrupt:
        pass
    finally:
        motors.stop()
        log.close()


if __name__ == "__main__":
    main()
