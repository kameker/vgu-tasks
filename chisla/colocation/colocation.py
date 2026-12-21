import numpy as np


k = 3
a = np.sin(k)
b = np.cos(k)


def phi(x, i):
    return x**i * (1 - x**2)


def operator(x, i):
    second = -(i + 2) * (i + 1) * x**i
    if i >= 2:
        second += i * (i - 1) * x**(i - 2)
    return a * second + (1 + b*x**2) * phi(x, i)


def collocation(n, first_power):
    powers = range(first_power, first_power + n)
    matrix = np.zeros((n, n))

    # узлы чебышёва внутри отрезка
    for row in range(n):
        x = np.cos(np.pi * (row + 0.5) / n)
        for col, i in enumerate(powers):
            matrix[row, col] = operator(x, i)

    return np.linalg.solve(matrix, -np.ones(n))


def show_solution(n, first_power):
    coefficients = collocation(n, first_power)
    grid = np.linspace(-1, 1, 1001)
    values = np.zeros(len(grid))
    residual = np.ones(len(grid))

    for col, c in enumerate(coefficients):
        i = first_power + col
        values += c * phi(grid, i)
        residual += c * operator(grid, i)
        print(f"c (i = {i:2}) = {c: .10f}")

    print("\n     x           y")
    for j in range(0, len(grid), 125):
        print(f"{grid[j]: 6.2f}  {values[j]: .10f}")
    print(f"максимальная невязка на сетке = {max(abs(residual)):.2e}")


if __name__ == "__main__":
    print("заданный базис")
    show_solution(12, 1)

    print("\nбазис с добавленной функцией 1 - x**2")
    show_solution(16, 0)
