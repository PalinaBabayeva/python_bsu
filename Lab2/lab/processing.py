"""Операции с журналом без консольного и файлового ввода."""

from dataclasses import dataclass
from heapq import nsmallest
from typing import Optional

from .errors import DuplicateID, MissingStudent, ValidationError
from .models import Grade, Student

Group = dict[int, Student]


def add(group: Group, student: Student) -> None:
    """Добавить запись, сохранив уникальность ключа."""
    if student.id in group:
        raise DuplicateID(f"ID {student.id} уже занят.")
    group[student.id] = student


def find(group: Group, sid: int) -> Student:
    """Найти запись по ключу."""
    if sid not in group:
        raise MissingStudent(f"Студент с ID {sid} не найден.")
    return group[sid]


def remove(group: Group, sid: int) -> None:
    """Удалить существующую запись."""
    find(group, sid)
    del group[sid]


def update(
    group: Group,
    sid: int,
    *,
    name: Optional[str] = None,
    grades: Optional[list[Grade]] = None,
) -> None:
    """Заменить запись только после проверки всех новых полей."""
    old = find(group, sid)
    group[sid] = Student(
        sid,
        old.name if name is None else name,
        old.grades if grades is None else grades,
    )


def ranking(s: Student) -> tuple[float, str]:
    """Первым идёт больший балл, при равенстве — имя по алфавиту."""
    return -s.average, s.name.casefold()


def ordered(group: Group, key: str) -> list[Student]:
    """Вернуть упорядоченную копию последовательности."""
    keys = {"avg": ranking, "name": lambda s: s.name.casefold(), "id": lambda s: s.id}
    if key not in keys:
        raise ValidationError("Выберите avg, name или id.")
    return sorted(group.values(), key=keys[key])


def filtered(group: Group, minimum: float) -> list[Student]:
    """Отобрать студентов по нижней границе среднего включительно."""
    if not 0 <= minimum <= 100:
        raise ValidationError("Порог должен быть от 0 до 100.")
    return [s for s in group.values() if s.average >= minimum]


def top(group: Group, n: int) -> list[Student]:
    """Для небольшого N выбрать лидеров без полной сортировки."""
    if type(n) is not int or n < 1:
        raise ValidationError("N должно быть положительным целым.")
    return nsmallest(n, group.values(), key=ranking)


@dataclass
class Stats:
    """Итоги по всей группе."""

    count: int
    overall_avg: float
    best: Optional[Student]
    worst: Optional[Student]
    median: Optional[float]
    modes: list[int]
    distribution: list[int]


def statistics(group: Group) -> Stats:
    """Найти медиану и моды по частотам без сортировки всех оценок."""
    freq = [0] * 101
    best = worst = None
    high, low = -1.0, 101.0
    for s in group.values():
        avg = s.average
        if avg > high:
            best, high = s, avg
        if avg < low:
            worst, low = s, avg
        for g in s.grades:
            if g is not None:
                freq[g] += 1
    count = sum(freq)
    total = sum(i * f for i, f in enumerate(freq))
    peak = max(freq)
    modes = [i for i, f in enumerate(freq) if f and f == peak]

    def at(index: int) -> int:
        for i, f in enumerate(freq):
            if index < f:
                return i
            index -= f
        raise IndexError(index)

    median = (at((count - 1) // 2) + at(count // 2)) / 2 if count else None
    return Stats(
        len(group), total / count if count else 0.0, best, worst, median, modes, freq
    )
