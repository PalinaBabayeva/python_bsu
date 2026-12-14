"""Лабораторная работа № 3. Анализ German Credit Data."""

import sqlite3
from pathlib import Path

import matplotlib
import pandas as pd
import seaborn as sns

matplotlib.use("Agg")  # Сохранение графиков без открытия отдельных окон.
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"

# Порядок полей соответствует спецификации german.doc из архива UCI.
COLUMNS = [
    "checking", "duration", "history", "purpose", "amount", "savings",
    "employment", "installment", "personal", "guarantor", "residence",
    "property", "age", "plans", "housing", "credits", "job", "dependents",
    "telephone", "foreign_worker", "status",
]
NUM = ["duration", "amount", "installment", "residence", "age", "credits", "dependents"]
CAT = [c for c in COLUMNS if c not in NUM and c != "status"]
PURPOSE = {
    "A40": "Новый автомобиль", "A41": "Подержанный автомобиль",
    "A42": "Мебель и оборудование", "A43": "Радио и ТВ",
    "A44": "Бытовая техника", "A45": "Ремонт", "A46": "Образование",
    "A47": "Отпуск", "A48": "Переподготовка", "A49": "Бизнес", "A410": "Прочее",
}
TERMS = ["До 12", "13–24", "25–36", "Свыше 36"]
BLUE, ORANGE = "#136580", "#c45127"


def load_data(path):
    """Проверить структуру и обработать явные пропуски."""
    df = pd.read_csv(path, sep=r"\s+", header=None, na_values=["?"])
    if df.shape[1] != len(COLUMNS):
        raise ValueError("Ожидался 21 столбец.")
    df.columns = COLUMNS
    print("Размер:", df.shape, "Пропуски:", df.isna().sum().sum(),
          "Полные повторы:", df.duplicated().sum())
    if not df["status"].isin([1, 2]).all():
        raise ValueError("Класс должен быть равен 1 или 2.")
    # Коды A65 и A124 имеют собственный смысл и остаются категориями.
    for col in NUM:
        values = pd.to_numeric(df[col], errors="raise")
        if values.isna().all():
            raise ValueError(f"Нет данных в столбце {col}")
        df[col] = values.fillna(values.median())
    df[CAT] = df[CAT].fillna("Unknown")
    return df


def describe(df):
    """Статистики, частоты и число наблюдений за границами Тьюки."""
    x = df[NUM]
    stats = x.describe().T
    q1, q3 = stats["25%"], stats["75%"]
    delta = 1.5 * (q3 - q1)
    stats["outside"] = ((x < q1 - delta) | (x > q3 + delta)).sum()
    stats["skew"] = x.skew()
    print("\nЧисловые признаки\n", stats.round(3).to_string())
    for col in CAT:
        freq = df[col].value_counts()
        print(f"\n{col}")
        print(pd.DataFrame({"n": freq, "%": 100 * freq / len(df)}).round(2).to_string())
    print("\nКорреляции Пирсона\n", x.corr().round(3).to_string())
    print("Корреляция Спирмена для срока и суммы:",
          round(x.duration.rank().corr(x.amount.rank()), 3))


def compare(df):
    """Сравнить суммы до и после разделения выборки по сроку."""
    term = pd.cut(df.duration, [0, 12, 24, 36, float("inf")], labels=TERMS)
    by_term = df.groupby([term, "status"], observed=True).amount
    summary = by_term.agg(["size", "mean", "median"])
    print("\nСуммы по классам\n", df.groupby("status").amount.agg(
        ["size", "mean", "median"]).round(2))
    print("\nСрок и класс\n", summary.round(2))
    counts = summary["size"].unstack()
    print("Доля класса 2, %\n", (100 * counts[2] / counts.sum(axis=1)).round(2))
    # При одинаковых весах сроков различие средних не зависит от долей групп.
    weights = counts.sum(axis=1) / len(df)
    adjusted = summary["mean"].unstack().mul(weights, axis=0).sum(min_count=4)
    print("Средние при общей структуре сроков\n", adjusted.round(2))
    print("\nСостояние счёта и класс\n", pd.crosstab(df.checking, df.status))
    return summary["median"].unstack()


def database(df, encoded):
    """Записать обе формы данных и выполнить запросы к SQLite."""
    queries = {
        "Три крупнейших кредита сроком до года": """
            SELECT id, duration, amount, purpose, status FROM credits
            WHERE duration <= 12 ORDER BY amount DESC, id LIMIT 3""",
        "Суммы по классам": """
            SELECT status, COUNT(*) AS n, ROUND(AVG(amount), 2) AS mean_amount,
                   SUM(amount) AS total FROM credits GROUP BY status ORDER BY status""",
        "Цели кредита": """
            SELECT purpose, COUNT(*) AS n, ROUND(AVG(amount), 2) AS mean_amount,
                   ROUND(100.0 * AVG(status = 2), 2) AS pct_2
            FROM credits GROUP BY purpose ORDER BY n DESC, purpose""",
        "Возрастные группы": """
            SELECT CASE WHEN age < 25 THEN 'До 25' WHEN age < 35 THEN '25–34'
                        WHEN age < 45 THEN '35–44' WHEN age < 55 THEN '45–54'
                        ELSE '55 и старше' END AS age_group,
                   COUNT(*) AS n, ROUND(AVG(amount), 2) AS mean_amount
            FROM credits GROUP BY age_group ORDER BY MIN(age)""",
    }
    conn = sqlite3.connect(OUT / "credit.db")
    try:
        # id — номер строки исходного файла. Повторный запуск заменяет таблицы.
        for name, frame in [("credits", df), ("encoded", encoded)]:
            data = frame.copy()
            data.insert(0, "id", range(1, len(data) + 1))
            data.to_sql(name, conn, if_exists="replace", index=False)
        for title, sql in queries.items():
            result = pd.read_sql_query(sql, conn)
            if title == "Цели кредита":
                result["purpose"] = result.purpose.replace(PURPOSE)
            print("\n" + title + "\n" + result.to_string(index=False))
    finally:
        conn.close()


def save(fig, name):
    """Сохранить рисунок в разрешении для печати."""
    fig.savefig(OUT / f"{name}.png", dpi=210, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)


def plots(df, medians):
    """Построить распределения и сравнить группы на общих шкалах."""
    sns.set_theme(style="whitegrid", font="DejaVu Sans", rc={
        "axes.spines.left": False, "axes.spines.top": False, "axes.spines.right": False,
        "axes.titleweight": "bold", "axes.edgecolor": "#cfdce1",
        "grid.color": "#e2e8eb", "text.color": "#193441", "axes.labelcolor": "#223844",
    })
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), layout="constrained")
    for ax, col, step, unit in zip(axes, ["amount", "duration", "age"],
                                   [1000, 6, 5], ["Сумма, тыс. марок", "Срок, мес.", "Возраст, лет"]):
        values = df[col]
        bins = list(range(0 if col != "age" else 15, int(values.max()) + step + 1, step))
        if col == "amount":
            values = values / 1000
            bins = [x / 1000 for x in bins]
        ax.hist(values, bins=bins, color=BLUE, edgecolor="white")
        ax.axvline(values.median(), color=ORANGE, lw=2, ls="--")
        ax.set_xlabel(unit)
        label = f"{values.median():g}".replace(".", ",")
        ax.set_title(f"Медиана  {label}", loc="left", color=ORANGE, fontsize=12)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Число записей")
    save(fig, "histograms")

    fig, ax = plt.subplots(figsize=(8, 2.8), layout="constrained")
    sns.boxplot(data=df, x="amount", y="status", orient="h", order=[1, 2],
                color="#9bcfd8", width=0.5, fliersize=3, ax=ax,
                medianprops={"color": "#14384a", "linewidth": 2.5},
                flierprops={"marker": "o", "markerfacecolor": "white",
                            "markeredgecolor": BLUE, "alpha": 0.65})
    ax.set(xlabel="Сумма, нем. марки", ylabel="Класс")
    save(fig, "boxplot")

    labels = ["Срок", "Сумма", "Платёж", "Проживание", "Возраст", "Кредиты", "Иждивенцы"]
    corr = df[NUM].corr()
    corr.index = corr.columns = labels
    fig, ax = plt.subplots(figsize=(9.5, 5.6), layout="constrained")
    sns.heatmap(corr, vmin=-1, vmax=1, center=0, cmap=sns.blend_palette([ORANGE, "#f7f9fa", BLUE], as_cmap=True),
                annot=corr.apply(lambda col: col.map(lambda x: f"{x:.3f}".replace(".", ","))),
                fmt="", linewidths=1, ax=ax)
    ax.tick_params(axis="x", labelrotation=35)
    ax.tick_params(axis="y", labelrotation=0)
    save(fig, "correlation")

    freq = df.purpose.replace(PURPOSE).value_counts().sort_values()
    fig, ax = plt.subplots(figsize=(8.4, 4), layout="constrained")
    colors = [BLUE if n >= freq.nlargest(3).min() else "#83b4c3" for n in freq]
    bars = ax.barh(freq.index, freq, color=colors, height=0.72)
    ax.bar_label(bars, padding=4, fontweight="bold")
    ax.set(xlim=(0, freq.max() * 1.16), xlabel="Число записей")
    ax.grid(axis="y", visible=False)
    save(fig, "purposes")

    # Сопоставляем обе медианы внутри одного интервала.
    fig, ax = plt.subplots(figsize=(8.6, 3.7), layout="constrained")
    for k, color, marker in [(1, BLUE, "o"), (2, ORANGE, "s")]:
        ax.plot(TERMS, medians[k], marker=marker, ms=8, lw=2.2, color=color, label=f"Класс {k}")
        for i, value in enumerate(medians[k]):
            ax.annotate(f"{value:g}".replace(".", ","), (i, value), xytext=(0, 10 if k == 1 else -18),
                        textcoords="offset points", ha="center", color=color)
    ax.set(xlabel="Срок, мес.", ylabel="Медиана суммы, марки", ylim=(0, 8700))
    ax.margins(x=0.09)
    ax.legend(loc="upper left", frameon=False)
    save(fig, "medians")


def main():
    OUT.mkdir(exist_ok=True)
    df = load_data(ROOT / "german.data")
    # Статус храним отдельно от входных признаков при кодировании.
    encoded = pd.get_dummies(df.drop(columns="status"), columns=CAT, dtype=int)
    print("Размер матрицы признаков:", encoded.shape)
    encoded["status"] = df.status
    describe(df)
    medians = compare(df)
    database(df, encoded)
    plots(df, medians)
    print("\nГрафики и база данных:", OUT)


if __name__ == "__main__":
    main()
