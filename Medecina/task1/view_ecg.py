import argparse
import csv

import matplotlib.pyplot as plt
import numpy as np
import wfdb

parser = argparse.ArgumentParser(description="Показать запись ЭКГ WFDB и сохранить отведение в CSV")
parser.add_argument("record", help="Путь к записи без расширения .hea или .dat")
parser.add_argument("--lead", default="V2", help="Отведение, по умолчанию V2")
parser.add_argument("--csv", default="ecg.csv", help="Файл для C-программы")
args = parser.parse_args()

record = wfdb.rdrecord(args.record)
if args.lead not in record.sig_name:
    parser.error("Нет такого отведения. Доступны: " + ", ".join(record.sig_name))
index = record.sig_name.index(args.lead)
signal = record.p_signal[:, index]
time = np.arange(len(signal)) / record.fs

with open(args.csv, "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["time_seconds", "amplitude_mV"])
    writer.writerows(zip(time, signal))

print(f"Сохранено {len(signal)} отсчётов отведения {args.lead} в {args.csv}")
plt.plot(time, signal, linewidth=0.8)
plt.xlabel("Время, с")
plt.ylabel("Напряжение, мВ")
plt.title("ЭКГ — " + args.lead)
plt.grid(True)
plt.show()
