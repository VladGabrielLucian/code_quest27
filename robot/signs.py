import os
import time
import cv2
import numpy as np

# Praguri HSV calibrate pe indicatoarele reale (se verifica din nou pe camera Pi)
HSV_LOW = np.array([92, 161, 29])
HSV_HIGH = np.array([130, 255, 255])

TARGET_WIDTH = 640
MIN_AREA = 1000
MIN_ASPECT, MAX_ASPECT = 0.65, 1.45
MIN_FILL, MAX_FILL = 0.50, 0.86

CLASSES = ["fuel", "lightning", "turn_left", "turn_right", "circle_2", "circle_3", "circle_4"]
CIRCLE_CLASSES = ["circle_2", "circle_3", "circle_4"]

SIGN_SIZE = 64
TMPL_MARGIN = 4
DIGIT_SIZE = 32
DIGIT_MARGIN = 4
SCORE_THRESHOLD = 0.55
STABLE_FRAMES = 3        # confirmam eticheta doar dupa 3 cadre consecutive identice

CIRCLE_MASK = np.zeros((SIGN_SIZE, SIGN_SIZE), dtype=np.uint8)
cv2.circle(CIRCLE_MASK, (SIGN_SIZE // 2, SIGN_SIZE // 2), SIGN_SIZE // 2 - 5, 255, -1)

DIGIT_MASK = np.zeros((DIGIT_SIZE, DIGIT_SIZE), dtype=np.uint8)
cv2.circle(DIGIT_MASK, (DIGIT_SIZE // 2, DIGIT_SIZE // 2), DIGIT_SIZE // 2 - 2, 255, -1)

# Calea catre templates/ relativa la acest fisier, ca sa mearga si cand e importat din alt folder
# (build_and_test.py ruleaza din radacina repo-ului, deci templates/ e langa robot/, nu in el)
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_TMPL_DIR = os.path.join(_BASE_DIR, "..", "templates")

_FULL_TEMPLATES = {}
_DIGIT_TEMPLATES = {}
_last_label = None
_streak = 0


def _load_templates():
    if _FULL_TEMPLATES:
        return
    for cls in CLASSES:
        path = os.path.join(_TMPL_DIR, f"{cls}.png")
        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            raise FileNotFoundError(f"Lipseste sablonul {path}. Ruleaza mai intai build_and_test.py.")
        _FULL_TEMPLATES[cls] = img
        if cls in CIRCLE_CLASSES:
            dpath = os.path.join(_TMPL_DIR, f"digit_{cls}.png")
            dimg = cv2.imread(dpath, cv2.IMREAD_GRAYSCALE)
            if dimg is None:
                raise FileNotFoundError(f"Lipseste sablonul {dpath}.")
            _DIGIT_TEMPLATES[cls] = dimg


def _find_blue_candidates(frame_bgr, max_candidates=4):
    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, HSV_LOW, HSV_HIGH)
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < MIN_AREA:
            continue
        x, y, w, h = cv2.boundingRect(cnt)
        aspect = w / float(h)
        fill = area / float(w * h)
        if MIN_ASPECT <= aspect <= MAX_ASPECT and MIN_FILL <= fill <= MAX_FILL:
            candidates.append((area, (x, y, w, h)))

    candidates.sort(key=lambda item: item[0], reverse=True)
    return [box for _, box in candidates[:max_candidates]]


def _extract_symbol(frame_bgr, box):
    x, y, w, h = box
    crop = cv2.resize(frame_bgr[y:y + h, x:x + w], (SIGN_SIZE, SIGN_SIZE))
    _, binary = cv2.threshold(crop[:, :, 2], 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return cv2.bitwise_and(binary, CIRCLE_MASK)


def _extract_center_digit(frame_bgr, box):
    x, y, w, h = box
    x1, y1 = x + int(0.30 * w), y + int(0.30 * h)
    x2, y2 = x + int(0.70 * w), y + int(0.70 * h)
    crop = cv2.resize(frame_bgr[y1:y2, x1:x2], (DIGIT_SIZE, DIGIT_SIZE))
    _, binary = cv2.threshold(crop[:, :, 2], 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return cv2.bitwise_and(binary, DIGIT_MASK)


def _match_templates(img, templates, margin):
    best_label, best_score = None, -1.0
    for label, tmpl in templates.items():
        tmpl_inner = tmpl[margin:-margin, margin:-margin]
        score = float(cv2.matchTemplate(img, tmpl_inner, cv2.TM_CCOEFF_NORMED).max())
        if score > best_score:
            best_score = score
            best_label = label
    return best_label, best_score


def _detect_raw(frame_bgr):
    """Ruleaza detectia pe un singur cadru si intoarce (label, score, box) sau (None, 0.0, None)."""
    _load_templates()
    h, w = frame_bgr.shape[:2]
    if w != TARGET_WIDTH:
        scale = TARGET_WIDTH / float(w)
        frame_bgr = cv2.resize(frame_bgr, (TARGET_WIDTH, int(h * scale)))

    best_label, best_score, best_box = None, -1.0, None
    for box in _find_blue_candidates(frame_bgr):
        sym = _extract_symbol(frame_bgr, box)
        label, score = _match_templates(sym, _FULL_TEMPLATES, TMPL_MARGIN)
        if label in CIRCLE_CLASSES and score >= SCORE_THRESHOLD:
            dig = _extract_center_digit(frame_bgr, box)
            label, digit_score = _match_templates(dig, _DIGIT_TEMPLATES, DIGIT_MARGIN)
            score = min(score, digit_score)
        if score > best_score:
            best_label, best_score, best_box = label, score, box

    if best_score >= SCORE_THRESHOLD:
        return best_label, best_score, best_box
    return None, 0.0, None


def detect_sign(frame_bgr):
    """
    Interfata pentru bucla principala a robotului.
    Intoarce (label, confidence) doar dupa STABLE_FRAMES cadre consecutive identice, altfel None.
    """
    global _last_label, _streak
    label, score, _ = _detect_raw(frame_bgr)

    if label is not None and label == _last_label:
        _streak += 1
    elif label is not None:
        _last_label = label
        _streak = 1
    else:
        _last_label = None
        _streak = 0

    if _streak >= STABLE_FRAMES:
        return (label, round(score, 3))
    return None


if __name__ == "__main__":
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        print("Nu pot deschide webcam-ul.")
        raise SystemExit(1)

    print("Test live webcam pornit. Apasa [q] pentru iesire.")
    prev_t = time.time()
    fps = 0.0

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        _, _, box = _detect_raw(frame)
        result = detect_sign(frame)

        now = time.time()
        dt = now - prev_t
        prev_t = now
        if dt > 0:
            fps = 0.9 * fps + 0.1 * (1.0 / dt)

        if box is not None:
            x, y, bw, bh = box
            cv2.rectangle(frame, (x, y), (x + bw, y + bh), (0, 255, 0), 2)

        text = f"{result[0]} ({result[1]:.2f})" if result else "NONE"
        cv2.putText(frame, f"{text} | FPS: {fps:.1f}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.imshow("signs.py - Live Test (q = iesire)", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()