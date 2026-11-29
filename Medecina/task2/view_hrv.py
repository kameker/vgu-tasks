import csv
import sys

import matplotlib.pyplot as plt

if len(sys.argv) != 2:
    sys.exit("Использование: python view_hrv.py result.csv")

with open(sys.argv[1], encoding="utf-8", newline="") as file:
    rows = list(csv.DictReader(file))

time = [float(row["time_s"]) for row in rows]
original = [float(row["original_rr_ms"]) for row in rows]
corrected = [float(row["corrected_rr_ms"]) if row["corrected_rr_ms"] else float("nan") for row in rows]
flagged = [row["artifact"] == "1" for row in rows]

plt.plot(time, original, color="gray", alpha=0.7, label="Исходная кривая")
plt.plot(time, corrected, color="blue", label="После исправления")
plt.scatter([t for t, mark in zip(time, flagged) if mark],
            [rr for rr, mark in zip(original, flagged) if mark],
            color="red", label="Подозрительные точки", zorder=3)
plt.xlabel("Время, с")
plt.ylabel("RR-интервал, мс")
plt.title("Поиск артефактов на кривой ВСР")
plt.grid(True)
plt.legend()
plt.show()
