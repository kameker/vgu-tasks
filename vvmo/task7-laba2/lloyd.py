from ast import literal_eval
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import silhouette_score


def load_points(path):
    text = path.read_text(encoding="utf-8-sig")
    block = text.split("# Вариант 3\n", 1)[1].split("# Вариант 4\n", 1)[0]
    return np.array(literal_eval(block.split("=", 1)[1].strip()), dtype=float)


def distances(points, centers, p):
    difference = abs(points[:, None] - centers)
    return np.sum(difference**p, axis=2)


def lloyd(points, centers, p):
    labels = np.full(len(points), -1)

    for step in range(1, 101):
        costs = distances(points, centers, p)
        new_labels = np.argmin(costs, axis=1)
        if np.array_equal(new_labels, labels):
            return labels, centers, costs.min(axis=1).sum(), step - 1

        labels = new_labels
        for i in range(len(centers)):
            group = points[labels == i]
            if len(group) == 0:
                return None
            if p == 1:
                centers[i] = np.median(group, axis=0)
            else:
                centers[i] = np.mean(group, axis=0)

    return None


def best_run(points, k, p):
    rng = np.random.default_rng(42)
    best = None
    for _ in range(30):
        indices = rng.choice(len(points), k, replace=False)
        result = lloyd(points, points[indices].copy(), p)
        if result is not None and (best is None or result[2] < best[2]):
            best = result

    if best is None:
        raise RuntimeError("не удалось получить разбиение")
    return best


def main():
    folder = Path(__file__).resolve().parent
    points = load_points(folder / "clasters.py")
    markers = ["o", "s", "^", "D"]
    fig, axes = plt.subplots(3, 2, figsize=(7.4, 8.5), sharex=True, sharey=True,
                             layout="constrained")

    for row, k in enumerate((2, 3, 4)):
        for col, p in enumerate((1, 2)):
            labels, centers, cost, steps = best_run(points, k, p)
            metric = "manhattan" if p == 1 else "euclidean"
            score = silhouette_score(points, labels, metric=metric)
            print(f"p={p}, k={k}: {np.bincount(labels)}, "
                  f"cost={cost:.2f}, silhouette={score:.3f}, steps={steps}")

            ax = axes[row, col]
            for i in range(k):
                group = points[labels == i]
                ax.scatter(group[:, 0], group[:, 1], marker=markers[i], s=21)
            ax.scatter(centers[:, 0], centers[:, 1], marker="X", c="black", s=42)
            ax.set_title(f"p = {p}, K = {k}")
            ax.set_aspect("equal")
            ax.grid(alpha=0.2)
            if row == 2:
                ax.set_xlabel("x")
            if col == 0:
                ax.set_ylabel("y")

    fig.savefig(folder / "clusters_variant3.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
