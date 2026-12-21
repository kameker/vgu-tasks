from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def f(point):
    x, y = point
    return np.array([x**3 - 2*y**2, x**4 + y**4 - 8*x*y**2])


def broyden(x, y, eps=1e-10):
    point = np.array([x, y], dtype=float)
    value = f(point)

    # начальный якобиан
    b = np.array([
        [3*x**2, -4*y],
        [4*x**3 - 8*y**2, 4*y**3 - 16*x*y],
    ])

    for _ in range(100):
        step = np.linalg.solve(b, -value)
        point = point + step
        new_value = f(point)

        if max(abs(new_value)) < eps:
            return point

        correction = new_value - value - b @ step
        b = b + np.outer(correction, step) / (step @ step)
        value = new_value

    raise RuntimeError("метод не сошёлся за 100 итераций")


def plot(roots):
    x = np.linspace(-1, 5, 601)
    y = np.linspace(-6, 6, 601)
    x_grid, y_grid = np.meshgrid(x, y)
    f1, f2 = f((x_grid, y_grid))

    fig, ax = plt.subplots(figsize=(6, 7), layout="constrained")
    first = ax.contour(x, y, f1, levels=[0], colors="tab:blue")
    second = ax.contour(x, y, f2, levels=[0], colors="tab:orange")
    x_roots, y_roots = np.array(roots).T
    points = ax.scatter(x_roots, y_roots, color="black", zorder=3)
    ax.legend([first.legend_elements()[0][0], second.legend_elements()[0][0], points],
              [r"$x^3 - 2y^2 = 0$", r"$x^4 + y^4 - 8xy^2 = 0$", "корни системы"])
    ax.set(title="Метод Бройдена, вариант 24", xlabel="x", ylabel="y", aspect="equal")
    ax.grid(alpha=0.25)
    fig.savefig(Path(__file__).with_name("broyden.png"), dpi=150)
    plt.show()


if __name__ == "__main__":
    roots = [(0.0, 0.0), broyden(3.0, 4.0), broyden(3.0, -4.0)]

    for root in roots:
        x, y = root
        error = max(abs(f(root)))
        print(f"x = {x:.10f}, y = {y:.10f}, невязка = {error:.2e}")
    plot(roots)
