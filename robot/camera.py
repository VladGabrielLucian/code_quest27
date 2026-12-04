"""Pi Camera Module 3 + Matei's detectors (signs.py, traffic_light.py) in a background thread.

The control loop must not wait for vision (camera frames come at ~30 fps), so this thread grabs
frames, runs both detectors and leaves the newest results in `latest` for the loop to read.
"""
import os
import threading
import time
import traceback

import cv2

import config
import signs
import traffic_light

latest = {"sign": None, "light": None, "fps": 0.0}
_cam = None


def init(save_dir):
    """Start the camera and the vision thread. Photos (first frame, each new sign) go to save_dir."""
    global _cam
    from libcamera import Transform, controls
    from picamera2 import Picamera2
    _cam = Picamera2()
    flip = int(config.CAM_FLIP)
    # "RGB888" arrives as B,G,R bytes per pixel: the order OpenCV and Matei's code expect
    _cam.configure(_cam.create_video_configuration(
        main={"size": config.CAM_SIZE, "format": "RGB888"},
        transform=Transform(hflip=flip, vflip=flip)))
    _cam.start()
    if "AfMode" in _cam.camera_controls:  # Camera Module 3 has autofocus: signs from 20 cm to 1.2 m
        _cam.set_controls({"AfMode": controls.AfModeEnum.Continuous})
    threading.Thread(target=_run, args=(save_dir,), daemon=True).start()


def _run(save_dir):
    global latest
    try:
        cv2.imwrite(os.path.join(save_dir, "first.jpg"), _cam.capture_array())  # check colours, orientation
        frames, t0, fps, prev = 0, time.monotonic(), 0.0, None
        while True:
            frame = _cam.capture_array()
            sign = signs.detect_sign(frame)
            light = traffic_light.detect_traffic_light(frame)

            frames += 1
            now = time.monotonic()
            if now - t0 >= 1.0:
                fps, frames, t0 = frames / (now - t0), 0, now
            if sign and (prev is None or sign[0] != prev[0]):  # one photo each time a sign appears
                cv2.imwrite(os.path.join(save_dir, f"{time.strftime('%H%M%S')}_{sign[0]}.jpg"), frame)
            prev = sign
            latest = {"sign": sign, "light": light, "fps": fps}
    except Exception:
        traceback.print_exc()
        latest = {"sign": None, "light": None, "fps": 0.0}  # cam=0fps in the status line = vision died


def test():
    """Point it at the signs / the monitor. Prints what it sees; photos in ~/robot_logs/camtest."""
    save_dir = os.path.join(os.path.expanduser(config.LOG_DIR), "camtest")
    os.makedirs(save_dir, exist_ok=True)
    init(save_dir)
    while True:
        time.sleep(0.5)
        print(latest)


if __name__ == "__main__":
    test()
