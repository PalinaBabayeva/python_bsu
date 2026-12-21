"""Дерево решений для двух измерений лепестка."""
import csv
from dataclasses import dataclass
from pathlib import Path
from random import Random

SPECIES = ("setosa", "versicolor", "virginica")


def load_data():
    """В каждой группе из 50 цветов выбираем 40 для обучения и 10 для теста."""
    with Path(__file__).with_name("iris.csv").open(encoding="utf-8", newline="") as f:
        rows = [(float(r["length"]), float(r["width"]), SPECIES.index(r["species"]))
                for r in csv.DictReader(f)]
    rng = Random(42)
    train, test = [], []
    for label in range(3):
        group = [row for row in rows if row[2] == label]
        rng.shuffle(group)
        train.extend(group[:40])
        test.extend(group[40:])
    return train, test


@dataclass
class Node:
    counts: tuple
    feature: int = -1
    threshold: float = 0
    left: "Node" = None
    right: "Node" = None

    @property
    def prediction(self):
        return self.counts.index(max(self.counts))


def impurity(counts):
    """Число объектов в узле, умноженное на индекс Джини."""
    n = sum(counts)
    return n - sum(c*c for c in counts) / n


def build(rows, depth):
    """Ищем лучший порог по каждому признаку за один проход после сортировки."""
    counts = [0, 0, 0]
    for row in rows:
        counts[row[2]] += 1
    node = Node(tuple(counts))
    if depth == 0 or max(counts) == len(rows):
        return node

    best = impurity(counts)
    for feature in (0, 1):
        ordered = sorted(rows, key=lambda row: row[feature])
        left, right = [0, 0, 0], counts.copy()
        for a, b in zip(ordered, ordered[1:]):
            left[a[2]] += 1
            right[a[2]] -= 1
            if a[feature] == b[feature]:
                continue
            score = impurity(left) + impurity(right)
            if score < best - 1e-12:
                best = score
                node.feature = feature
                node.threshold = round((a[feature] + b[feature]) / 2, 2)

    if node.feature != -1:
        lower, upper = [], []
        for row in rows:
            side = lower if row[node.feature] <= node.threshold else upper
            side.append(row)
        node.left = build(lower, depth - 1)
        node.right = build(upper, depth - 1)
    return node


def classify(node, point):
    """Возвращаем лист и весь путь до него для объяснения результата."""
    path = []
    while node.feature != -1:
        value = point[node.feature]
        go_left = value <= node.threshold
        path.append((node.feature, value, "≤" if go_left else ">", node.threshold))
        node = node.left if go_left else node.right
    return node, path
