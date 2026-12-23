import argparse
import csv
from pathlib import Path

import cv2
import numpy as np
from matplotlib import font_manager, pyplot as plt
from PIL import Image, ImageDraw, ImageFont


FOLDER = Path(__file__).resolve().parent
RESULTS = FOLDER / "results"


def contour(mask):
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours or max(map(cv2.contourArea, contours)) == 0:
        raise ValueError("не найден контур с ненулевой площадью")
    return max(contours, key=cv2.contourArea)


def save_image(path, image):
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise ValueError(f"не удалось сохранить {path}")
    path.write_bytes(encoded.tobytes())


def save_grid(name, images, columns):
    rows = (len(images) + columns - 1) // columns
    fig, axes = plt.subplots(rows, columns, figsize=(2.7*columns, 2.8*rows),
                             squeeze=False, layout="constrained")
    for ax in axes.flat:
        ax.axis("off")
    for ax, (title, image) in zip(axes.flat, images):
        if image.ndim == 3:
            ax.imshow(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        else:
            ax.imshow(image, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title)
    fig.savefig(RESULTS / name, dpi=120)
    plt.close(fig)


def save_csv(name, header, rows):
    with (RESULTS / name).open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def exercise_5():
    picture = Image.new("RGB", (100, 100), "black")
    ImageDraw.Draw(picture).ellipse((30, 30, 70, 70), fill="white")
    path = RESULTS / "circle_r20.png"
    picture.save(path)
    gray = cv2.cvtColor(cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), 1), cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
    circle = contour(mask)
    measured = cv2.arcLength(circle, True)
    values = []
    images = []
    for percent in (90, 66, 33, 10):
        polygon = cv2.approxPolyDP(circle, 125.7*percent/100, True)
        length = cv2.arcLength(polygon, True)
        values.append((percent, len(polygon), length))
        preview = cv2.cvtColor(mask//3, cv2.COLOR_GRAY2BGR)
        cv2.polylines(preview, [polygon], True, (60, 220, 250), 1)
        for x, y in polygon.reshape(-1, 2):
            cv2.circle(preview, (x, y), 2, (50, 80, 255), -1)
        images.append((f"{percent}%, длина {length:.2f}", preview))

    save_grid("exercise_5_shapes.png", images, 4)
    save_csv("exercise_5_lengths.csv", ("epsilon_percent", "vertices", "length"), values)
    fig, ax = plt.subplots(figsize=(6, 3.8), layout="constrained")
    ax.plot([row[0] for row in values], [row[2] for row in values], "o-", label="approxPolyDP")
    ax.axhline(measured, color="tab:orange", ls="--", label=f"arcLength = {measured:.2f}")
    ax.axhline(2*np.pi*20, color="tab:green", ls=":", label="2πr ≈ 125.66")
    ax.set(xlabel="epsilon, % от 125.7", ylabel="длина, пиксели", xticks=[10, 33, 66, 90])
    ax.legend()
    ax.grid(alpha=0.25)
    fig.savefig(RESULTS / "exercise_5.png", dpi=140)
    plt.close(fig)
    print(f"14.5 исходный контур: {measured:.5f}; аппроксимации: {values}")


def transform(mask, angle, scale):
    h, w = mask.shape
    matrix = cv2.getRotationMatrix2D((w/2, h/2), angle, scale)
    warped = cv2.warpAffine(mask, matrix, (w, h), flags=cv2.INTER_LINEAR)
    return cv2.threshold(warped, 127, 255, cv2.THRESH_BINARY)[1]


def exercise_8():
    path = font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold"))
    font = ImageFont.truetype(path, 122)
    variants = [(0, 1), (25, 1), (70, 1), (0, 0.65), (0, 1.45),
                (25, 0.65), (70, 1.45)]
    rows, images = [], []
    for letter in "AIOMF":
        canvas = Image.new("L", (288, 288))
        draw = ImageDraw.Draw(canvas)
        x0, y0, x1, y1 = font.getbbox(letter)
        draw.text((144-(x0+x1)/2, 144-(y0+y1)/2), letter, font=font, fill=255)
        original = cv2.threshold(np.array(canvas), 127, 255, cv2.THRESH_BINARY)[1]
        for angle, scale in variants:
            mask = transform(original, angle, scale)
            hu = cv2.HuMoments(cv2.moments(mask, binaryImage=True)).ravel()
            rows.append([letter, angle, scale, *hu])
            images.append((f"{letter}  {angle}°  ×{scale}", mask))
    save_csv("exercise_8_hu.csv", ("letter", "angle", "scale", "h1", "h2", "h3", "h4", "h5", "h6", "h7"), rows)
    save_grid("exercise_8.png", images, len(variants))


def exercise_10():
    original = np.zeros((320, 320), np.uint8)
    points = np.array([(108, 126), (164, 126), (164, 105), (217, 153),
                       (174, 211), (170, 179), (103, 189), (125, 162)])
    cv2.fillPoly(original, [points], 255)
    reference = contour(original)
    variants = [("original", 0, 1), ("scaled", 0, 1.4),
                ("rotated", 37, 1), ("scaled_rotated", 37, 0.66)]
    images, rows = [], []
    for name, angle, scale in variants:
        mask = transform(original, angle, scale)
        save_image(RESULTS / f"exercise_10_{name}.png", mask)
        score = cv2.matchShapes(reference, contour(mask), cv2.CONTOURS_MATCH_I1, 0)
        images.append((f"{name}\n{score:.5f}", mask))
        rows.append((name, angle, scale, score))
    save_csv("exercise_10_match.csv", ("variant", "angle", "scale", "matchShapes_I1"), rows)
    save_grid("exercise_10.png", images, 4)


def gesture_path(folder, number):
    png = folder / f"{number}.png"
    if png.is_file():
        return png
    return folder / f"{number}.jpg"


def gesture_mask(path):
    photo = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
    if photo is None:
        raise ValueError(f"не удалось открыть {path}")
    scale = min(1, 640/max(photo.shape[:2]))
    if scale < 1:
        photo = cv2.resize(photo, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    smooth = cv2.GaussianBlur(photo, (5, 5), 0)
    hsv = cv2.cvtColor(smooth, cv2.COLOR_BGR2HSV)
    binary = cv2.inRange(hsv, (0, 22, 143), (28, 130, 255))
    if cv2.countNonZero(binary) < 0.05 * binary.size:
        border = np.concatenate((smooth[0], smooth[-1], smooth[:, 0], smooth[:, -1]))
        background = np.median(border, axis=0)
        difference = abs(smooth.astype(np.float32) - background).max(axis=2).astype(np.uint8)
        _, binary = cv2.threshold(difference, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    else:
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    hand = contour(binary)
    mask = np.zeros_like(binary)
    cv2.drawContours(mask, [hand], 0, 255, cv2.FILLED)
    x, y, w, h = cv2.boundingRect(hand)
    crop = mask[y:y+h, x:x+w]
    crop = cv2.resize(crop, (max(1, round(152*w/max(w, h))), max(1, round(152*h/max(w, h)))),
                      interpolation=cv2.INTER_NEAREST)
    normalized = np.zeros((240, 240), np.uint8)
    top, left = (240-crop.shape[0])//2, (240-crop.shape[1])//2
    normalized[top:top+crop.shape[0], left:left+crop.shape[1]] = crop
    return photo, normalized


def sample_boundary(hand, count=96):
    points = hand.reshape(-1, 2).astype(np.float32)
    points = np.vstack((points, points[0]))
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    steps = np.linspace(0, length[-1], count, endpoint=False)
    x = np.interp(steps, length, points[:, 0])
    y = np.interp(steps, length, points[:, 1])
    return np.column_stack((x, y)).astype(np.float32).reshape(-1, 1, 2)


def compare_gesture_photos(photos, refs, samples, extractor):
    hu = np.zeros((len(photos), len(photos)))
    shape = np.zeros_like(hu)
    cv2.setRNGSeed(42)
    for i in range(len(photos)):
        for j in range(i + 1, len(photos)):
            hu[i, j] = hu[j, i] = cv2.matchShapes(refs[i], refs[j], cv2.CONTOURS_MATCH_I1, 0)
            forward = extractor.computeDistance(samples[i], samples[j])
            backward = extractor.computeDistance(samples[j], samples[i])
            shape[i, j] = shape[j, i] = (forward + backward) / 2

    header = ["photo", *photos]
    save_csv("exercise_12_pairwise_hu.csv", header,
             [[photo, *row] for photo, row in zip(photos, hu)])
    save_csv("exercise_12_pairwise_shape_context.csv", header,
             [[photo, *row] for photo, row in zip(photos, shape)])


def exercise_12(templates, tests):
    if not hasattr(cv2, "createShapeContextDistanceExtractor"):
        raise RuntimeError("для упражнения 14.12 требуется opencv-contrib-python")
    ids = range(1, 6)
    paths = [gesture_path(templates, i) for i in ids]
    data = [gesture_mask(path) for path in paths]
    refs = [contour(mask) for _, mask in data]
    samples = [sample_boundary(ref) for ref in refs]
    cv2.setRNGSeed(42)
    extractor = cv2.createShapeContextDistanceExtractor()
    queries, images = [], []
    for i, (photo, mask) in enumerate(data, 1):
        images.extend([(f"жест {i}", photo), (f"маска {i}", mask)])
        if tests:
            _, query = gesture_mask(gesture_path(tests, i))
            queries.append((i, "test_photo", query))
        else:
            queries.append((i, "rotation", transform(mask, 14, 1)))
            queries.append((i, "rotation_scale", transform(mask, -12, 0.78)))

    rows = []
    for expected, name, mask in queries:
        query = contour(mask)
        sampled = sample_boundary(query)
        hu = [cv2.matchShapes(ref, query, cv2.CONTOURS_MATCH_I1, 0) for ref in refs]
        shape = [extractor.computeDistance(ref, sampled) for ref in samples]
        rows.append((expected, name, np.argmin(hu)+1, np.argmin(shape)+1, *hu, *shape))

    save_csv("exercise_12_gestures.csv", ["expected", "input", "matchShapes", "shape_context"]
             + [f"hu_{i}" for i in ids] + [f"shape_{i}" for i in ids], rows)
    compare_gesture_photos([path.name for path in paths], refs, samples, extractor)
    save_grid("exercise_12.png", images, 2)
    save_grid("exercise_12_queries.png", [(f"{i}: {name}", mask) for i, name, mask in queries], 5)
    print(f"14.12 matchShapes: {sum(row[0] == row[2] for row in rows)}/{len(rows)}")
    print(f"14.12 computeDistance: {sum(row[0] == row[3] for row in rows)}/{len(rows)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gestures", type=Path, default=FOLDER, help="папка с эталонами 1–5 в png или jpg")
    parser.add_argument("--tests", type=Path, help="папка со вторыми фотографиями 1–5 в png или jpg")
    parser.add_argument("--gestures-only", action="store_true", help="запустить только 14.12")
    args = parser.parse_args()
    plt.switch_backend("Agg")
    RESULTS.mkdir(exist_ok=True)
    if not args.gestures_only:
        exercise_5()
        exercise_8()
        exercise_10()
    if args.gestures_only or args.tests or all(gesture_path(args.gestures, i).is_file() for i in range(1, 6)):
        exercise_12(args.gestures, args.tests)
    else:
        print("14.12: нужны фотографии 1–5 в png или jpg")


if __name__ == "__main__":
    main()
