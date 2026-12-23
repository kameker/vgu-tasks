import csv
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageTk

DATA = Path(__file__).parent / "examples"
CASES = ("MCUCXR_0001_0.png", "MCUCXR_0104_1.png")
SIDES = ("Слева на снимке", "Справа на снимке")
LEVELS = ("Верхняя", "Средняя", "Нижняя")
HEIGHT = 290


def read_image(path):
    with Image.open(path) as image:
        if image.mode not in ("L", "RGB", "P"):
            raise ValueError("Нужен 8-битный снимок в оттенках серого или RGB.")
        return image.convert("L")


def read_mask(paths, size):
    mask = Image.new("1", size)
    for path in paths:
        with Image.open(path) as image:
            if image.size != size:
                raise ValueError("Размер маски должен совпадать с размером снимка.")
            gray = image.convert("L")
            if not set(np.unique(np.asarray(gray)).tolist()) <= {0, 1, 255}:
                raise ValueError("Нужна бинарная маска с чёрным фоном.")
            mask = ImageChops.logical_or(mask, gray.point(lambda v: 255 if v else 0, "1"))
    if not mask.getbbox():
        raise ValueError("Маска пуста.")
    return mask


def measure(image, mask):
    pixels = np.asarray(image)[np.asarray(mask, dtype=bool)]
    if not pixels.size:
        raise ValueError("Выделите область лёгких.")
    return pixels.size, float(pixels.mean()), float(pixels.var(ddof=0))


def thirds(image, mask):
    # A blank vertical gap separates the two lung fields.
    columns, _ = mask.getprojection()
    edges = np.flatnonzero(np.diff([0, *columns, 0])).tolist()
    if len(edges) != 4:
        return []
    rows = []
    for left, right in zip(edges[::2], edges[1::2]):
        _, top, _, bottom = mask.crop((left, 0, right, mask.height)).getbbox()
        cuts = [top + (bottom - top) * i // 3 for i in range(4)]
        for y1, y2 in zip(cuts, cuts[1:]):
            box = (left, y1, right, y2)
            region = mask.crop(box)
            if not region.getbbox():
                return []
            rows.append((box, measure(image.crop(box), region)))
    return rows


class Panel(ttk.Frame):
    def __init__(self, app, title, color, filename):
        super().__init__(app, padding=8)
        self.app, self.title, self.color = app, title, color
        self.image = self.mask = self.stats = None
        self.points = []
        ttk.Label(self, text=title, font=("Segoe UI", 15, "bold")).pack()
        self.name = ttk.Label(self)
        self.name.pack()
        self.canvas = tk.Canvas(self, width=430, height=HEIGHT, bg="#101a26",
                                highlightthickness=0, cursor="crosshair")
        self.canvas.pack(pady=8)
        self.canvas.bind("<Button-1>", self.add_point)
        toolbar = ttk.Frame(self)
        toolbar.pack()
        for label, action in [("Снимок", self.open_image), ("Маска", self.open_mask),
                              ("Замкнуть контур", self.close), ("Сбросить", self.reset)]:
            ttk.Button(toolbar, text=label, command=action).pack(side="left", padx=2)
        self.result = ttk.Label(self, font=("Segoe UI", 13, "bold"))
        self.result.pack(pady=(10, 2))
        self.detail = ttk.Label(self)
        self.detail.pack()
        self.table = ttk.Treeview(self, columns=("level", "left", "right"),
                                  show="headings", height=3, selectmode="none")
        for key, label in zip(self.table["columns"], ("Треть", *SIDES)):
            self.table.heading(key, text=label)
            self.table.column(key, width=137, anchor="center")
        self.table.pack(pady=(6, 0))
        path = DATA / "CXR_png" / filename
        if path.exists():
            try:
                self.load(path)
                self.set_mask([DATA / "ManualMask" / side / filename
                               for side in ("leftMask", "rightMask")])
            except (OSError, ValueError) as error:
                messagebox.showerror(title, str(error))

    def load(self, path):
        self.image = read_image(path)
        self.path = Path(path)
        self.name.config(text=self.path.name)
        self.preview = self.image.copy()
        self.preview.thumbnail((430, HEIGHT))
        self.x = (430 - self.preview.width) // 2
        self.y = (HEIGHT - self.preview.height) // 2
        self.reset()

    def open_image(self):
        path = filedialog.askopenfilename(filetypes=[("Снимки", "*.png *.jpg *.jpeg *.bmp")])
        if path:
            try:
                self.load(path)
            except (OSError, ValueError) as error:
                messagebox.showerror(self.title, str(error))

    def open_mask(self):
        if self.image is None:
            return messagebox.showinfo(self.title, "Сначала откройте снимок.")
        paths = filedialog.askopenfilenames(title="Выберите одну или обе маски",
                                            filetypes=[("Маски", "*.png *.bmp")])
        if paths:
            try:
                self.set_mask(paths)
            except (OSError, ValueError) as error:
                messagebox.showerror(self.title, str(error))

    def set_mask(self, paths):
        self.mask = read_mask(paths, self.image.size)
        self.refresh()

    def reset(self):
        if self.image is not None:
            self.mask = Image.new("1", self.image.size)
            self.refresh()

    def add_point(self, event):
        if self.image is None:
            return
        x, y = event.x - self.x, event.y - self.y
        if 0 <= x < self.preview.width and 0 <= y < self.preview.height:
            if self.points:
                self.canvas.create_line(*self.points[-1], event.x, event.y, fill=self.color, width=2)
            self.points.append((event.x, event.y))
            self.clear_levels()
            self.canvas.create_oval(event.x-2, event.y-2, event.x+2, event.y+2, fill=self.color)
            self.stats = None
            self.result.config(text="Контур не замкнут")
            self.detail.config(text="")
            self.app.compare()

    def close(self):
        if len(set(self.points)) < 3:
            return messagebox.showinfo(self.title, "Отметьте хотя бы три разные точки.")
        polygon = [((x-self.x)*self.image.width/self.preview.width,
                    (y-self.y)*self.image.height/self.preview.height) for x, y in self.points]
        ImageDraw.Draw(self.mask).polygon(polygon, fill=1)
        self.refresh()

    def clear_levels(self):
        self.regions = []
        self.table.delete(*self.table.get_children())
        self.canvas.delete("boundary")

    def refresh(self):
        self.clear_levels()
        self.points.clear()
        self.stats = None
        view = self.preview.convert("RGB")
        if self.mask.getbbox():
            self.stats = measure(self.image, self.mask)
            n, mean, var = self.stats
            self.result.config(text=f"Дисперсия   {var:.2f}")
            self.detail.config(text=f"Среднее   {mean:.2f}     •     Пикселей   {n:,}".replace(",", " "))
            tint = Image.blend(view, Image.new("RGB", view.size, self.color), 0.3)
            view.paste(tint, mask=self.mask.resize(view.size))
            self.regions = thirds(self.image, self.mask)
            if self.regions:
                for i, label in enumerate(LEVELS):
                    values = [f"{self.regions[k][1][2]:.2f}" for k in (i, i+3)]
                    self.table.insert("", "end", values=(label, *values))
            else:
                self.detail.config(text="Для третей нужны две области с зазором по горизонтали")
        else:
            self.result.config(text="Выделите лёгкие")
            self.detail.config(text="")
        self.photo = ImageTk.PhotoImage(view)
        self.canvas.delete("all")
        self.canvas.create_image(self.x, self.y, image=self.photo, anchor="nw")
        for i, ((x1, _, x2, y2), _) in enumerate(self.regions):
            if i % 3 != 2:
                y = self.y + y2 * view.height / self.image.height
                scale = view.width / self.image.width
                self.canvas.create_line(self.x+x1*scale, y, self.x+x2*scale, y,
                                        fill="white", dash=(5, 3), tags="boundary")
        self.app.compare()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Дисперсия яркости в лёгочных полях")
        self.panels = []
        for i, (name, color) in enumerate([("Норма", "#21e5cd"), ("Патология", "#ffb54d")]):
            panel = Panel(self, name, color, CASES[i])
            panel.grid(row=0, column=i)
            self.panels.append(panel)
        self.diff = ttk.Label(self, font=("Segoe UI", 12, "bold"))
        self.diff.grid(row=1, columnspan=2, pady=6)
        ttk.Label(self, text="Загрузите маски или обведите каждое лёгкое кликами и замкните контур. "
                  "Сброс очищает выделение.").grid(row=2, columnspan=2)
        self.save = ttk.Button(self, text="Сохранить CSV", command=self.export)
        self.save.grid(row=3, columnspan=2, pady=10)
        self.compare()

    def compare(self):
        if len(self.panels) < 2:
            return
        a, b = [panel.stats for panel in self.panels]
        self.save.config(state="normal" if a and b else "disabled")
        self.diff.config(text=f"Патология − норма     {b[2]-a[2]:+.2f} ед. яркости²"
                         if a and b else "Для сравнения выделите лёгкие на обоих снимках")

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if path:
            try:
                with open(path, "w", newline="", encoding="utf-8-sig") as file:
                    write_results(file, self.panels)
            except OSError as error:
                messagebox.showerror("Сохранение", str(error))


def write_results(file, panels):
    writer = csv.writer(file, delimiter=";")
    writer.writerow(["Состояние", "Снимок", "Область", "Треть", "Пикселей", "Средняя яркость", "Дисперсия"])
    for panel in panels:
        rows = [("Вся маска", "Все", panel.stats)]
        rows.extend((SIDES[i//3], LEVELS[i%3], stats)
                    for i, (_, stats) in enumerate(panel.regions))
        for side, level, (n, mean, var) in rows:
            writer.writerow([panel.title, panel.path.name, side, level, n,
                             f"{mean:.6f}".replace(".", ","), f"{var:.6f}".replace(".", ",")])


if __name__ == "__main__":
    App().mainloop()
