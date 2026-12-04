import glob
import os
import cv2
import numpy as np

TARGET_WIDTH = 640
MIN_AREA = 1000          # cerc de ~36 px diametru (prinde si indicatoarele mai indepartate)
MIN_ASPECT = 0.65
MAX_ASPECT = 1.45
MIN_FILL = 0.50          # elimina benzile subtiri/oblice de pe parchet
MAX_FILL = 0.86          # elimina dreptunghiurile pline (ex. geamul usii care umple >0.90)


def load_images(dataset_dir="signs_dataset"):
    paths = set()
    for ext in ("*.jpg", "*.jpeg", "*.png"):
        paths.update(glob.glob(os.path.join(dataset_dir, "*", ext)))
    return sorted(paths)


def find_blue_candidates(frame_bgr, hsv_low, hsv_high, max_candidates=4):
    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, hsv_low, hsv_high)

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

    # Returnam cei mai mari max_candidates candidati; Pasul 3 va decide care are simbol alb valid
    candidates.sort(key=lambda item: item[0], reverse=True)
    return [box for _, box in candidates[:max_candidates]], mask


def nothing(_):
    pass


def main():
    paths = load_images()
    if not paths:
        print("Nu am gasit poze in signs_dataset/.")
        return

    cv2.namedWindow("Controls")
    # Praguri permisive ca sa prinda si circle_3 in umbra (V mic) si turn_right in lumina
    cv2.createTrackbar("H_min", "Controls", 92, 179, nothing)
    cv2.createTrackbar("H_max", "Controls", 130, 179, nothing)
    cv2.createTrackbar("S_min", "Controls", 75, 255, nothing)
    cv2.createTrackbar("S_max", "Controls", 255, 255, nothing)
    cv2.createTrackbar("V_min", "Controls", 25, 255, nothing)
    cv2.createTrackbar("V_max", "Controls", 255, 255, nothing)

    idx = 0
    print("Taste: [d] urmatoarea | [a] anterioara | [s] afiseaza HSV | [q] iesire")

    while True:
        img = cv2.imread(paths[idx])
        h, w = img.shape[:2]
        scale = TARGET_WIDTH / float(w)
        img = cv2.resize(img, (TARGET_WIDTH, int(h * scale)))

        hsv_low = np.array([
            cv2.getTrackbarPos("H_min", "Controls"),
            cv2.getTrackbarPos("S_min", "Controls"),
            cv2.getTrackbarPos("V_min", "Controls"),
        ])
        hsv_high = np.array([
            cv2.getTrackbarPos("H_max", "Controls"),
            cv2.getTrackbarPos("S_max", "Controls"),
            cv2.getTrackbarPos("V_max", "Controls"),
        ])

        boxes, mask = find_blue_candidates(img, hsv_low, hsv_high)
        vis = img.copy()

        for (x, y, bw, bh) in boxes:
            cv2.rectangle(vis, (x, y), (x + bw, y + bh), (0, 255, 0), 2)

        label = os.path.basename(os.path.dirname(paths[idx]))
        info = f"[{idx+1}/{len(paths)}] {label} | candidati={len(boxes)}"
        cv2.putText(vis, info, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 0), 2)

        mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        cv2.imshow("Sign Detector (stanga: candidati | dreapta: masca)", np.hstack([vis, mask_bgr]))

        key = cv2.waitKey(30) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("d"):
            idx = (idx + 1) % len(paths)
        elif key == ord("a"):
            idx = (idx - 1) % len(paths)
        elif key == ord("s"):
            print(f"HSV_LOW = {hsv_low.tolist()}  HSV_HIGH = {hsv_high.tolist()}")

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()