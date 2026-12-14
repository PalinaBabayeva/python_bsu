"""Форматирование консольных отчётов."""

from shutil import get_terminal_size
from textwrap import wrap

from .models import Student
from .processing import Stats

MENU = """
  ЖУРНАЛ ГРУППЫ
  ─────────────────────────────────────────────────────
   1  Загрузить CSV           7  Статистика
   2  Сохранить CSV          8  Экспорт ТОП-N
   3  Список студентов       9  Сортировка
   4  Добавить              10  Фильтр по среднему
   5  Удалить               11  Изменить ФИО
   6  Изменить отметки      12  Экспорт JSON
   0  Выход"""


def show(rows: list[Student]) -> None:
    """Разбить широкий журнал на блоки с повторяющимися ID и ФИО."""
    if not rows:
        print("Нет записей.")
        return
    width = get_terminal_size().columns
    iw = max(3, max(len(str(s.id)) for s in rows))
    nw = min(max(16, max(len(s.name) for s in rows)), max(10, width // 3))
    count = max(len(s.grades) for s in rows)
    gw = max(4, len(str(count)) + 1)
    step = max(1, (width - iw - nw - 15) // (gw + 3))
    for start in range(0, max(1, count), step):
        cols = range(start, min(start + step, count))
        labels = [f"{'ID':>{iw}}", f"{'ФИО':<{nw}}"]
        labels += [f"{'№' + str(i + 1):>{gw}}" for i in cols]
        labels.append("Среднее")
        line = " │ ".join(labels)
        print("\n" + line)
        print("─" * len(line))
        for s in rows:
            names = wrap(s.name, nw, replace_whitespace=False)
            cells = [f"{s.id:>{iw}}", f"{names[0]:<{nw}}"]
            for i in cols:
                g = s.grades[i] if i < len(s.grades) else None
                cells.append(f"{'—' if g is None else g:>{gw}}")
            print(" │ ".join(cells + [f"{s.average:7.2f}"]))
            for part in names[1:]:
                print(" " * iw + " │ " + part)


def show_stats(stats: Stats) -> None:
    """Показать сводку и интервальные частоты."""
    print(f"Студентов   {stats.count}    Отметок   {sum(stats.distribution)}")
    print(f"Общий балл  {stats.overall_avg:.2f}")
    for title, student in (("Лучший", stats.best), ("Худший", stats.worst)):
        if student:
            print(f"{title:<11} {student.name} ({student.average:.2f})")
    if stats.median is None:
        print("Нет выставленных отметок.")
        return
    print(f"Медиана     {stats.median:.2f}")
    print("Моды        " + ", ".join(map(str, stats.modes)))
    for a in range(0, 100, 20):
        b = a + 19 if a < 80 else 100
        print(f"{a:2}–{b:<3}      {sum(stats.distribution[a : b + 1])}")
