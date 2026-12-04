"""Robot main loop, NXP style: init every driver, then one fixed-rate loop.

python3 main.py          MONITOR: motors off, prints and logs what every sensor sees
python3 main.py --drive  line following (PD from NXP) + stop in front of obstacles
Ctrl+C stops the motors. Log: ~/robot_logs/<date_time>/log.csv, plus the camera photos.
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


def follow(e, e_prev):
    """One PD step, as in the NXP main loop. Steering = speed difference between the two sides."""
    u = config.KP * e + config.KD * (e - e_prev) / config.DT
    u = max(-100.0, min(100.0, u))
    speed = max(config.MIN_SPEED, config.BASE_SPEED - config.BRAKE * abs(e))
    return speed + u, speed - u  # e > 0: line to the right -> left side faster -> turns right


def main():
    drive = "--drive" in sys.argv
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
    out.writerow(["t", "state", "ir_l", "ir_c", "ir_r", "error", "front_cm",
                  "sign", "sign_conf", "light", "cam_fps", "left", "right", "loop_ms"])
    print(f"{'DRIVE' if drive else 'MONITOR'} mode, logging to {run_dir}")

    state, e_prev, i = "MONITOR", 0.0, 0
    t0 = next_t = time.monotonic()
    try:
        while True:
            t = time.monotonic()
            ir = line_sensor.read()
            e = line_sensor.error(ir)
            lost = e is None
            if lost:  # keep turning towards the side the line was last seen (NXP decayed it to 0)
                e = math.copysign(config.LOST_ERROR, e_prev) if e_prev else 0.0
            front = ultrasonic.front_cm()

            left = right = 0.0
            if not drive:
                state = "MONITOR"
            elif front < config.STOP_CM or (state == "OBSTACLE" and front < config.STOP_CM + 10):
                state = "OBSTACLE"  # needs +10 cm before driving on, so it doesn't stutter at the limit
            else:
                state = "LOST" if lost else "FOLLOW"
                left, right = follow(e, e_prev)
            motors.set_speed(left, right)
            e_prev = e
            loop_ms = (time.monotonic() - t) * 1000

            cam = camera.latest if camera else {}
            sign, light, fps = cam.get("sign"), cam.get("light"), cam.get("fps", 0.0)
            out.writerow([f"{t - t0:.3f}", state, *(int(b) for b in ir), f"{e:.2f}", f"{front:.1f}",
                          sign[0] if sign else "", sign[1] if sign else "", light or "",
                          f"{fps:.1f}", round(left), round(right), f"{loop_ms:.1f}"])
            if i % 10 == 0:  # 5 lines per second on screen, every loop in the log
                e_txt = "LOST" if lost else f"{e:+.1f}"
                sign_txt = f"{sign[0]}({sign[1]:.2f})" if sign else "-"
                print(f"{state:8} IR {ir[0]:d}{ir[1]:d}{ir[2]:d} e={e_txt:>5} front={front:5.1f}cm "
                      f"sign={sign_txt:16} light={light or '-':5} cam={fps:4.1f}fps "
                      f"L={left:4.0f} R={right:4.0f} loop={loop_ms:.1f}ms")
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
