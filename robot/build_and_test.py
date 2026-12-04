import glob
import os
import cv2
import numpy as np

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

CIRCLE_MASK = np.zeros((SIGN_SIZE, SIGN_SIZE), dtype=np.uint8)
cv2.circle(CIRCLE_MASK, (SIGN_SIZE // 2, SIGN_SIZE // 2), SIGN_SIZE // 2 - 5, 255, -1)

# Masca circulara pentru zona cifrei: taie colturile in caz ca intra o bucata din inelul exterior
DIGIT_MASK = np.zeros((DIGIT_SIZE, DIGIT_SIZE), dtype=np.uint8)
cv2.circle(DIGIT_MASK, (DIGIT_SIZE // 2, DIGIT_SIZE // 2), DIGIT_SIZE // 2 - 2, 255, -1)


def resize_to_pi(img):
    h, w = img.shape[:2]
    scale = TARGET_WIDTH / float(w)
    return cv2.resize(img, (TARGET_WIDTH, int(h * scale)))


def find_blue_candidates(frame_bgr, max_candidates=4):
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


def extract_symbol(frame_bgr, box):
    x, y, w, h = box
    crop = cv2.resize(frame_bgr[y:y + h, x:x + w], (SIGN_SIZE, SIGN_SIZE))
    red_ch = crop[:, :, 2]
    _, binary = cv2.threshold(red_ch, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return cv2.bitwise_and(binary, CIRCLE_MASK)


def extract_center_digit(frame_bgr, box):
    # Decupam doar centrul 40% (de la 30% la 70%) unde sta cifra 2/3/4, fara sageata exterioara
    x, y, w, h = box
    x1, y1 = x + int(0.30 * w), y + int(0.30 * h)
    x2, y2 = x + int(0.70 * w), y + int(0.70 * h)
    crop = cv2.resize(frame_bgr[y1:y2, x1:x2], (DIGIT_SIZE, DIGIT_SIZE))
    red_ch = crop[:, :, 2]
    _, binary = cv2.threshold(red_ch, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return cv2.bitwise_and(binary, DIGIT_MASK)


def make_template(images):
    avg = np.mean(images, axis=0).astype(np.uint8)
    _, tmpl = cv2.threshold(avg, 127, 255, cv2.THRESH_BINARY)
    return tmpl


def match_templates(img, templates, margin):
    best_label = None
    best_score = -1.0
    for label, tmpl in templates.items():
        tmpl_inner = tmpl[margin:-margin, margin:-margin]
        res = cv2.matchTemplate(img, tmpl_inner, cv2.TM_CCOEFF_NORMED)
        score = float(res.max())
        if score > best_score:
            best_score = score
            best_label = label
    return best_label, best_score


def classify(sym, digit, full_templates, digit_templates):
    label, score = match_templates(sym, full_templates, TMPL_MARGIN)
    if label in CIRCLE_CLASSES and score >= SCORE_THRESHOLD:
        # Etapa 2: decidem intre circle_2 / circle_3 / circle_4 doar pe baza cifrei din centru
        label, digit_score = match_templates(digit, digit_templates, DIGIT_MARGIN)
        return label, min(score, digit_score)
    return label, score


def main():
    data = {c: [] for c in CLASSES}
    for cls in CLASSES:
        paths = sorted(set(
            glob.glob(os.path.join("signs_dataset", cls, "*.jpg"))
            + glob.glob(os.path.join("signs_dataset", cls, "*.jpeg"))
            + glob.glob(os.path.join("signs_dataset", cls, "*.png"))
        ))
        for p in paths:
            img = resize_to_pi(cv2.imread(p))
            boxes = find_blue_candidates(img)
            if boxes:
                sym = extract_symbol(img, boxes[0])
                dig = extract_center_digit(img, boxes[0])
                data[cls].append((os.path.basename(p), sym, dig))
            else:
                print(f"[ATENTIE] Nu am gasit indicator in {cls}/{os.path.basename(p)}")

    os.makedirs("templates", exist_ok=True)
    full_templates = {}
    digit_templates = {}
    for cls in CLASSES:
        tmpl = make_template([sym for _, sym, _ in data[cls]])
        full_templates[cls] = tmpl
        cv2.imwrite(os.path.join("templates", f"{cls}.png"), tmpl)
        if cls in CIRCLE_CLASSES:
            dtmpl = make_template([dig for _, _, dig in data[cls]])
            digit_templates[cls] = dtmpl
            cv2.imwrite(os.path.join("templates", f"digit_{cls}.png"), dtmpl)

    print("\n--- REZULTATE TEST 2-ETAPE (leave-one-out) ---")
    total_ok, total_n = 0, 0
    for cls in CLASSES:
        ok = 0
        for i, (fname, sym, dig) in enumerate(data[cls]):
            test_full = dict(full_templates)
            test_full[cls] = make_template([s for j, (_, s, _) in enumerate(data[cls]) if j != i])

            test_dig = dict(digit_templates)
            if cls in CIRCLE_CLASSES:
                test_dig[cls] = make_template([d for j, (_, _, d) in enumerate(data[cls]) if j != i])

            pred, score = classify(sym, dig, test_full, test_dig)
            if pred == cls and score >= SCORE_THRESHOLD:
                ok += 1
            else:
                print(f"  GRESIT: {cls}/{fname} -> prezis '{pred}' (scor={score:.2f})")
        total_ok += ok
        total_n += len(data[cls])
        print(f"{cls:12s}: {ok}/{len(data[cls])}")

    none_paths = sorted(set(
        glob.glob(os.path.join("signs_dataset", "none", "*.jpg"))
        + glob.glob(os.path.join("signs_dataset", "none", "*.jpeg"))
        + glob.glob(os.path.join("signs_dataset", "none", "*.png"))
    ))
    none_ok = 0
    for p in none_paths:
        img = resize_to_pi(cv2.imread(p))
        boxes = find_blue_candidates(img)
        best_pred, best_score = None, -1.0
        for b in boxes:
            pred, score = classify(
                extract_symbol(img, b),
                extract_center_digit(img, b),
                full_templates,
                digit_templates,
            )
            if score > best_score:
                best_pred, best_score = pred, score
        if best_score < SCORE_THRESHOLD:
            none_ok += 1
        else:
            print(f"  ALARMA FALSA: none/{os.path.basename(p)} -> '{best_pred}' (scor={best_score:.2f})")

    print(f"{'none':12s}: {none_ok}/{len(none_paths)}")
    print(f"TOTAL INDICATOARE: {total_ok}/{total_n} ({100.0 * total_ok / max(1, total_n):.1f}%)")

    # Afisam sabloanele de cifre marite ca sa vedem clar 2, 3, 4
    dtiles = []
    for cls in CIRCLE_CLASSES:
        tile = cv2.resize(digit_templates[cls], (128, 128), interpolation=cv2.INTER_NEAREST)
        tile = cv2.cvtColor(tile, cv2.COLOR_GRAY2BGR)
        cv2.putText(tile, cls, (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        dtiles.append(tile)
    cv2.imshow("Sabloane cifre centru 32x32 (apasa orice tasta)", np.hstack(dtiles))
    cv2.waitKey(0)
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()