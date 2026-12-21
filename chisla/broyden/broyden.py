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


if __name__ == "__main__":
    roots = [(0.0, 0.0), broyden(3.0, 4.0), broyden(3.0, -4.0)]

    for root in roots:
        x, y = root
        error = max(abs(f(root)))
        print(f"x = {x:.10f}, y = {y:.10f}, невязка = {error:.2e}")
