import time
import cv2
import numpy as np

# Praguri HSV pentru verde si rosu pe monitor (H: 0-179, S: 0-255, V: 0-255)
# S,V >= 150: lumina monitorului e saturata si luminoasa; cu 100 parchetul/mobila dadeau ROSU fals (38/61 poze)
GREEN_LOW = np.array([40, 150, 150])
GREEN_HIGH = np.array([85, 255, 255])

RED_LOW_1 = np.array([0, 150, 150])
RED_HIGH_1 = np.array([10, 255, 255])
RED_LOW_2 = np.array([170, 150, 150])
RED_HIGH_2 = np.array([179, 255, 255])

# Zona din cadru in care ne uitam (0.0 = sus, 0.7 = pana la 70% din inaltime)
ROI_TOP = 0.0
ROI_BOTTOM = 0.75

MIN_PIXELS = 400      # numar minim de pixeli colorati ca sa consideram lumina aprinsa
STABLE_FRAMES = 3     # cadre consecutive necesare pentru confirmare

_last_state = None
_streak = 0


def _detect_raw_color(frame_bgr):
    """Intoarce ('GREEN', nr_pixeli, roi_box), ('RED', ...) sau (None, 0, roi_box)."""
    h, w = frame_bgr.shape[:2]
    y1 = int(h * ROI_TOP)
    y2 = int(h * ROI_BOTTOM)
    roi = frame_bgr[y1:y2, :]

    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)

    green_mask = cv2.inRange(hsv, GREEN_LOW, GREEN_HIGH)
    red_mask = cv2.bitwise_or(
        cv2.inRange(hsv, RED_LOW_1, RED_HIGH_1),
        cv2.inRange(hsv, RED_LOW_2, RED_HIGH_2),
    )

    kernel = np.ones((5, 5), np.uint8)
    green_mask = cv2.morphologyEx(green_mask, cv2.MORPH_OPEN, kernel)
    red_mask = cv2.morphologyEx(red_mask, cv2.MORPH_OPEN, kernel)

    green_px = int(cv2.countNonZero(green_mask))
    red_px = int(cv2.countNonZero(red_mask))

    if green_px >= MIN_PIXELS and green_px > red_px:
        return "GREEN", green_px, (0, y1, w, y2)
    if red_px >= MIN_PIXELS and red_px > green_px:
        return "RED", red_px, (0, y1, w, y2)
    return None, 0, (0, y1, w, y2)


def detect_traffic_light(frame_bgr):
    """
    Interfata pentru bucla de start a robotului.
    Intoarce 'GREEN', 'RED' sau None (doar dupa STABLE_FRAMES cadre consecutive).
    """
    global _last_state, _streak
    state, _, _ = _detect_raw_color(frame_bgr)

    if state is not None and state == _last_state:
        _streak += 1
    elif state is not None:
        _last_state = state
        _streak = 1
    else:
        _last_state = None
        _streak = 0

    if _streak >= STABLE_FRAMES:
        return state
    return None


def is_green_light(frame_bgr):
    """Returneaza True abia cand verdele este confirmat stabil."""
    return detect_traffic_light(frame_bgr) == "GREEN"


if __name__ == "__main__":
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        print("Nu pot deschide webcam-ul.")
        raise SystemExit(1)

    print("Test semafor pornit. Pune un ecran rosu/verde in fata camerei. [q] = iesire")
    while True:
        ok, frame = cap.read()
        if not ok:
            break

        _, px, (x1, y1, x2, y2) = _detect_raw_color(frame)
        state = detect_traffic_light(frame)

        # Desenam zona analizata (ROI)
        cv2.rectangle(frame, (x1, y1), (x2 - 1, y2 - 1), (255, 255, 0), 1)

        if state == "GREEN":
            color, label = (0, 255, 0), f"GREEN - GO! ({px} px)"
        elif state == "RED":
            color, label = (0, 0, 255), f"RED - WAIT ({px} px)"
        else:
            color, label = (200, 200, 200), "WAITING..."

        cv2.putText(frame, label, (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)
        cv2.imshow("traffic_light.py - Live Test", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()