"""Интерактивная карта решений для набора Iris."""
import tkinter as tk
from tkinter import messagebox

from tree import SPECIES, build, classify, load_data

INK, MUTED, LINE = "#1c3435", "#576d70", "#dce5e4"
COLORS = ("#12806b", "#bb5b27", "#6a57b9")
PALE = ("#e0f3eb", "#fff0df", "#eeeafd")
PLOT = (83, 91, 679, 450)
WIDTH, HEIGHT = 1024, 584


def number(value):
    return str(value).replace(".", ",")


class App:
    def __init__(self, root):
        self.train, self.test = load_data()
        self.index = 20
        self.point = self.test[self.index]
        self.dragging = False
        self.canvas = tk.Canvas(root, bg="white", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.choose_depth(2)
        self.canvas.bind("<Configure>", self.draw)
        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<Motion>", self.hover)
        root.bind("<Left>", lambda e: self.step(-1))
        root.bind("<Right>", lambda e: self.step(1))
        root.bind("<Home>", lambda e: self.reset())
        for d in range(1, 6):
            root.bind(str(d), lambda e, level=d: self.choose_depth(level))

    def choose_depth(self, depth):
        self.depth = depth
        self.tree = build(self.train, depth)
        self.fit = self.correct(self.train)
        self.score = self.correct(self.test)
        self.draw()

    def correct(self, rows):
        return sum(classify(self.tree, p)[0].prediction == p[2] for p in rows)

    def step(self, delta):
        self.index = (self.index + delta) % len(self.test)
        self.point = self.test[self.index]
        self.draw()

    def reset(self):
        self.index = 20
        self.step(0)

    def xy(self, event):
        return (event.x - self.dx) / self.scale, (event.y - self.dy) / self.scale

    def click(self, event):
        x, y = self.xy(event)
        a, b, c, d = PLOT
        if 738 <= x <= 998 and 72 <= y <= 120:
            self.dragging = True
            self.drag(event)
        elif a <= x <= c and b <= y <= d:
            # Точка пользователя не входит ни в обучение, ни в тест.
            self.point = (round(0.5 + 7*(x-a)/(c-a), 2), round(2.8*(d-y)/(d-b), 2))
            self.draw()
        elif 24 <= x <= 62 and 524 <= y <= 575:
            self.step(-1)
        elif 204 <= x <= 248 and 524 <= y <= 575:
            self.step(1)

    def drag(self, event):
        if self.dragging:
            x, _ = self.xy(event)
            depth = max(1, min(5, 1 + round((x-752)/58)))
            if depth != self.depth:
                self.choose_depth(depth)

    def release(self, event):
        self.dragging = False

    def hover(self, event):
        x, y = self.xy(event)
        a, b, c, d = PLOT
        cursor = "crosshair" if a <= x <= c and b <= y <= d else ""
        if (738 <= x <= 998 and 72 <= y <= 120) or (
                524 <= y <= 575 and (24 <= x <= 62 or 204 <= x <= 248)):
            cursor = "hand2"
        self.canvas.config(cursor=cursor)

    def text(self, x, y, value, size=15, color=INK, bold=False, anchor="w"):
        font = ("Segoe UI", -round(size*self.scale), "bold" if bold else "normal")
        self.canvas.create_text(x, y, text=value, anchor=anchor, font=font, fill=color)

    def dot(self, x, y, r, color, edge="", width=1):
        self.canvas.create_oval(x-r, y-r, x+r, y+r, fill=color, outline=edge, width=width)

    def rect(self, x, y, w, h, color):
        self.canvas.create_rectangle(x, y, x+w, y+h, fill=color, outline="")

    def draw(self, event=None):
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if w < 10:
            return
        self.scale = min(w/WIDTH, h/HEIGHT)
        self.dx, self.dy = (w-WIDTH*self.scale)/2, (h-HEIGHT*self.scale)/2
        self.canvas.delete("all")
        self.chart()
        self.details()
        self.footer()
        self.canvas.scale("all", 0, 0, self.scale, self.scale)
        self.canvas.move("all", self.dx, self.dy)

    def chart(self):
        self.text(33, 45, "Ирисы", 28, INK, True)
        for i, x in enumerate([368, 463, 589]):
            self.dot(x, 47, 5, COLORS[i])
            self.text(x+12, 46, SPECIES[i], 14, MUTED)
        a, b, c, d = PLOT

        def px(length):
            return a + (length-0.5)*(c-a)/7

        def py(width):
            return d - width*(d-b)/2.8

        # Каждый узел разрезает свою область вертикально или горизонтально.
        def region(node, x1, y1, x2, y2):
            if node.feature == -1:
                self.rect(x1, y1, x2-x1, y2-y1, PALE[node.prediction])
            elif node.feature == 0:
                x = px(node.threshold)
                region(node.left, x1, y1, x, y2)
                region(node.right, x, y1, x2, y2)
            else:
                y = py(node.threshold)
                region(node.left, x1, y, x2, y2)
                region(node.right, x1, y1, x2, y)

        region(self.tree, a, b, c, d)
        for k in range(1, 8):
            self.rect(px(k), b, 1, d-b, "white")
            self.text(px(k), d+17, k, 13, MUTED, anchor="center")
        for k in range(6):
            y = py(k/2)
            self.rect(a, y, c-a, 1, "white")
            self.text(a-11, y, number(k/2), 13, MUTED, anchor="e")
        self.canvas.create_text(26, 270, text="Ширина лепестка, см", angle=90,
                                font=("Segoe UI", -round(14*self.scale)), fill=MUTED)
        self.text(381, 493, "Длина лепестка, см", 14, MUTED, anchor="center")
        for length, width, label in self.train:
            self.dot(px(length), py(width), 5, COLORS[label], "white")
        x, y = px(self.point[0]), py(self.point[1])
        self.dot(x, y, 10, "white", INK, 2)
        self.dot(x, y, 5, INK)

    def details(self):
        self.rect(713, 31, 1, 462, LINE)
        self.text(748, 46, "Глубина дерева", 16, INK, True)
        self.text(990, 46, self.depth, 19, INK, True, "e")
        self.rect(752, 89, 232, 3, LINE)
        self.rect(752, 89, 58*(self.depth-1), 3, INK)
        for n in range(1, 6):
            x = 752 + 58*(n-1)
            self.dot(x, 90, 8 if n == self.depth else 3, INK if n <= self.depth else "#a5b7b5")
        leaf, path = classify(self.tree, self.point)
        k = leaf.prediction
        self.text(748, 153, "Прогноз", 14, MUTED)
        self.text(748, 186, "Iris "+SPECIES[k], 25, COLORS[k], True)
        if len(self.point) == 3:
            label = self.point[2]
            status = "Верно" if k == label else "Ошибка"
            self.text(748, 223, status+"  ·  Факт: "+SPECIES[label], 15,
                      MUTED if k == label else "#ad392b")
        else:
            self.text(748, 223, "Своя точка  ·  Вид неизвестен", 14, MUTED)
        self.text(748, 254, f"{number(self.point[0])} × {number(self.point[1])} см", 15)
        self.rect(748, 287, 242, 1, LINE)
        self.text(748, 320, "Путь по дереву", 16, INK, True)
        for i, (feature, value, sign, threshold) in enumerate(path):
            y = 357 + i*25
            self.text(748, y, ("Длина", "Ширина")[feature], 15, MUTED)
            self.text(990, y, f"{number(value)} {sign} {number(threshold)}", 15, INK, False, "e")
        self.text(748, 491, f"В листе {leaf.counts[k]} из {sum(leaf.counts)} — {SPECIES[k]}",
                  14, MUTED)

    def footer(self):
        self.rect(32, 516, 960, 1, LINE)
        self.text(41, 548, "‹", 26, INK, anchor="center")
        self.text(226, 548, "›", 26, INK, anchor="center")
        label = f"Образец {self.index+1} из {len(self.test)}" if len(self.point) == 3 else "Своя точка"
        self.text(133, 549, label, 15, INK, True, "center")
        for x, name, count, total in [(746, "Обучение", self.fit, len(self.train)),
                                       (992, "Тест", self.score, len(self.test))]:
            value = f"{count/total:.1%}".replace(".", ",")
            self.text(x, 549, f"{name}   {count}/{total}   ·   {value}", 15, MUTED, False, "e")


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Ирисы • Дерево решений")
    root.geometry(f"{min(WIDTH, root.winfo_screenwidth()-40)}x{min(HEIGHT, root.winfo_screenheight()-90)}")
    root.minsize(768, 438)
    try:
        app = App(root)
    except (OSError, ValueError, KeyError) as error:
        messagebox.showerror("Не удалось прочитать iris.csv", str(error))
        root.destroy()
    else:
        root.mainloop()
