import argparse
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
from matplotlib import pyplot as plt


FOLDER = Path(__file__).resolve().parent
RESULTS = FOLDER / "results"


def load(path):
    image = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"не удалось открыть {path}")
    return image


def save(name, images, columns):
    rows = (len(images) + columns - 1) // columns
    fig, axes = plt.subplots(rows, columns, figsize=(3.3*columns, 2.8*rows),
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


def exercise_1(gray, lines):
    images = []
    gray = cv2.GaussianBlur(gray, (5, 5), 1.2)
    for high in (35, 75, 125, 175, 225):
        counts = []
        for ratio in (1.5, 2.75, 4):
            low = high / ratio
            edges = cv2.Canny(gray, low, high, L2gradient=True)
            counts.append(str(cv2.countNonZero(edges)))
            images.append((f"high={high}, low={low:.1f}", edges))
        lines.append(f"12.1 high={high}: {' / '.join(counts)}")
    save("exercise_1.png", images, 3)


def exercise_2(lines):
    gray = np.full((300, 450), 30, np.uint8)
    for center, radius in (((107, 135), 55), ((317, 150), 71)):
        cv2.circle(gray, center, radius, 225, 3, cv2.LINE_AA)
    for a, b in (((40, 250), (405, 250)), ((185, 30), (185, 220)), ((212, 65), (410, 30))):
        cv2.line(gray, a, b, 225, 3, cv2.LINE_AA)
    edges = cv2.Canny(gray, 60, 140)
    segments = cv2.HoughLinesP(edges, 1, np.pi/180, 52, minLineLength=100, maxLineGap=8)
    circles = cv2.HoughCircles(cv2.GaussianBlur(gray, (7, 7), 1.4), cv2.HOUGH_GRADIENT,
                               1, 100, param1=120, param2=30, minRadius=42, maxRadius=82)
    result = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    segments = segments.reshape(-1, 4)
    circles = circles.reshape(-1, 3)
    for x1, y1, x2, y2 in segments:
        cv2.line(result, (x1, y1), (x2, y2), (60, 220, 40), 2)
    for x, y, radius in np.rint(circles).astype(int):
        cv2.circle(result, (x, y), radius, (40, 100, 255), 2)
    lines.append(f"12.2 отрезков: {len(segments)}, окружностей: {len(circles)}")
    save("exercise_2.png", [("исходное", gray), ("результат Хафа", result)], 2)


def fft_blur(image, kernel):
    radius = len(kernel) // 2
    padded = np.pad(image, radius, mode="reflect")
    h, w = padded.shape
    size = (cv2.getOptimalDFTSize(h + len(kernel) - 1),
            cv2.getOptimalDFTSize(w + len(kernel) - 1))
    spectrum = np.fft.rfft2(padded, s=size, axes=(0, 1))
    mask = np.fft.rfft2(kernel, s=size, axes=(0, 1))
    result = np.fft.irfft2(spectrum * mask, s=size, axes=(0, 1))
    y, x = image.shape
    return result[2*radius:2*radius+y, 2*radius:2*radius+x]


def exercise_4(gray, lines):
    image = gray.astype(np.float64)
    for size in (9, 41, 101):
        g = cv2.getGaussianKernel(size, size/6)
        kernel = g @ g.T
        start = perf_counter()
        result = fft_blur(image, kernel)
        fft_time = perf_counter() - start
        start = perf_counter()
        spatial = cv2.sepFilter2D(image, -1, g, g, borderType=cv2.BORDER_REFLECT_101)
        spatial_time = perf_counter() - start
        error = np.max(np.abs(spatial - result))
        lines.append(f"12.4 {size}: fft={fft_time*1000:.2f} мс, sep={spatial_time*1000:.2f} мс, ошибка={error:.2e}")
    save("exercise_4.png", [("исходное", gray), ("дпф, гауссово ядро 101×101", result)], 2)


def rectangle_sums(integral, width, height):
    return (integral[height:, width:] - integral[:-height, width:]
            - integral[height:, :-width] + integral[:-height, :-width])


def line_response(gray):
    integral = cv2.integral(gray, sdepth=cv2.CV_64F)
    h, w = gray.shape
    length, thickness = 41, 3
    sums = rectangle_sums(integral, length, thickness)
    response = abs(2*sums[thickness:-thickness] - sums[:-2*thickness]
                   - sums[2*thickness:]) / (2*length*thickness)
    result = np.zeros_like(gray)
    dy, dx = 4, length//2
    result[dy:h-dy, dx:w-dx] = np.where(response >= 15, 255, 0)
    return result


def exercise_5(gray, lines):
    horizontal = line_response(gray)
    vertical = line_response(gray.T).T
    lines.append(f"12.5 отклик по горизонтали: {np.count_nonzero(horizontal)}, по вертикали: {np.count_nonzero(vertical)}")
    save("exercise_5.png", [("исходное", gray), ("горизонтали", horizontal),
                            ("вертикали", vertical)], 3)


def tilted_integral(gray):
    h, w = gray.shape
    y, x = np.indices(gray.shape)
    rotated = np.zeros((h+w-1, h+w-1), np.uint8)
    rotated[x+y, x-y+h-1] = gray
    return cv2.integral(rotated, sdepth=cv2.CV_64F)


def tilted_sum(integral, corners, height):
    x, y = np.asarray(corners).T
    u, v = x+y, x-y+height-1
    if len(set(u)) != 2 or len(set(v)) != 2 or len(set(zip(u, v))) != 4:
        raise ValueError("ожидаются четыре вершины прямоугольника под углом 45°")
    u0, u1, v0, v1 = u.min(), u.max()+1, v.min(), v.max()+1
    return integral[u1, v1] - integral[u0, v1] - integral[u1, v0] + integral[u0, v0]


def exercise_6(gray, lines):
    corners = np.array([(180, 65), (260, 145), (220, 185), (140, 105)])
    integral = tilted_integral(gray)
    total = tilted_sum(integral, corners, len(gray))
    mask = np.zeros_like(gray)
    cv2.fillConvexPoly(mask, corners, 255)
    direct = int(gray[mask != 0].sum())
    if total != direct:
        raise ValueError("суммы по повернутому прямоугольнику различаются")
    lines.append(f"12.6 интегральная сумма: {total:.0f}, прямая сумма: {direct}")
    preview = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    cv2.polylines(preview, [corners.astype(np.int32)], True, (60, 220, 255), 2)
    save("exercise_6.png", [("повёрнутый прямоугольник", preview)], 1)


def remove_person(image, rect, strokes=()):
    mask = np.zeros(image.shape[:2], np.uint8)
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.setRNGSeed(42)
    if strokes:
        x, y, w, h = rect
        mask[y:y+h, x:x+w] = cv2.GC_PR_BGD
        for start, end, size in strokes:
            cv2.line(mask, start, end, cv2.GC_FGD, size)
        cv2.grabCut(image, mask, None, bg, fg, 5, cv2.GC_INIT_WITH_MASK)
    else:
        cv2.grabCut(image, mask, rect, bg, fg, 5, cv2.GC_INIT_WITH_RECT)
    mask = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    mask = cv2.dilate(mask, np.ones((9, 9), np.uint8))
    return mask, cv2.inpaint(image, mask, 4, cv2.INPAINT_TELEA)


def exercise_9(image, rect, lines, strokes=(), name="exercise_9.png"):
    marked = image.copy()
    x, y, w, h = rect
    cv2.rectangle(marked, (x, y), (x+w-1, y+h-1), (30, 240, 50), 2)
    mask, result = remove_person(image, rect, strokes)
    lines.append(f"12.9 пикселей в маске: {cv2.countNonZero(mask)}")
    save(name, [("выделение человека", marked), ("маска grabcut", mask), ("inpaint", result)], 3)


def exercise_10(image, lines):
    segmented = cv2.pyrMeanShiftFiltering(image, 20, 32, maxLevel=1)
    h, w = image.shape[:2]
    mask = np.zeros((h+2, w+2), np.uint8)
    for x, y in ((int(w*0.55), int(h*0.27)), (int(w*0.43), int(h*0.72))):
        area, _, _, _ = cv2.floodFill(segmented, mask, (x, y), (0, 0, 0), (12,)*3,
                                      (12,)*3, 4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY
                                      | cv2.FLOODFILL_FIXED_RANGE)
        lines.append(f"12.10 сегмент ({x}, {y}): {area} пикселей")
    keep = mask[1:-1, 1:-1]
    result = cv2.GaussianBlur(image, (35, 35), 9)
    result[keep != 0] = image[keep != 0]
    save("exercise_10.png", [("mean shift", segmented), ("два сегмента", keep),
                             ("размытие вне маски", result)], 3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--remove", type=Path, help="фото для интерактивного упражнения 9")
    args = parser.parse_args()
    RESULTS.mkdir(exist_ok=True)
    if args.remove:
        image = load(args.remove)
        scale = min(1, 900/max(image.shape[:2]))
        preview = image
        if scale < 1:
            preview = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        selected = cv2.selectROI("select person and press Enter", preview)
        cv2.destroyAllWindows()
        rect = tuple(round(value/scale) for value in selected)
        if rect[2] and rect[3]:
            exercise_9(image, rect, [], name="exercise_9_interactive.png")
        return

    plt.switch_backend("Agg")
    scene = load(FOLDER.parent / "task3" / "scene.jpg")
    scene = cv2.resize(scene, (480, 640), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(scene, cv2.COLOR_BGR2GRAY)
    lines = []
    exercise_1(gray, lines)
    exercise_2(lines)
    exercise_4(gray, lines)
    exercise_5(gray, lines)
    exercise_6(gray, lines)
    strokes = [((72, 96), (84, 125), 22), ((63, 155), (88, 277), 27),
               ((71, 277), (64, 464), 15), ((100, 277), (120, 454), 14),
               ((115, 446), (142, 466), 14), ((75, 210), (151, 152), 16),
               ((139, 112), (161, 130), 28)]
    exercise_9(load(FOLDER / "person.png"), (25, 71, 159, 408), lines, strokes)
    exercise_10(scene, lines)
    (RESULTS / "measurements.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
