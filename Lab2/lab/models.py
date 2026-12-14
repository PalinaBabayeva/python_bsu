"""Модель и общие правила проверки данных."""

import re
from dataclasses import dataclass, field
from typing import Optional

from .errors import ValidationError

Grade = Optional[int]


def integer(text: str, label: str = "ID") -> int:
    """Разобрать десятичное целое без дробей и разделителей разрядов."""
    if not re.fullmatch(r"[+-]?[0-9]+", text.strip()):
        raise ValidationError(f"{label} — введите целое число.")
    try:
        return int(text)
    except ValueError as exc:
        raise ValidationError(f"{label} — слишком длинное число.") from exc


def check_grade(value: Grade) -> Grade:
    """Проверить отметку, включая отсутствие значения."""
    if value is not None and (type(value) is not int or not 0 <= value <= 100):
        raise ValidationError("Допустимы отметки от 0 до 100 или пропуск.")
    return value


def parse_grade(text: str) -> Grade:
    """Пустое поле CSV соответствует None."""
    return check_grade(integer(text, "Отметка")) if text.strip() else None


def parse_grades(text: str) -> list[Grade]:
    """В консоли запятые сохраняют позиции, прочерк задаёт явный пропуск."""
    if not text.strip():
        return []
    parts = text.split(",") if "," in text else text.split()
    return [None if s.strip() in ("-", "—") else parse_grade(s) for s in parts]


@dataclass
class Student:
    """Запись журнала с упорядоченным списком отметок."""

    id: int
    name: str
    grades: list[Grade] = field(default_factory=list)

    def __post_init__(self) -> None:
        if type(self.id) is not int:
            raise ValidationError("ID должен быть целым.")
        if (
            not isinstance(self.name, str)
            or not self.name.strip()
            or not self.name.isprintable()
        ):
            raise ValidationError("Укажите непустое ФИО без управляющих символов.")
        self.name = self.name.strip()
        if not isinstance(self.grades, list):
            raise ValidationError("Ожидался список отметок.")
        self.grades = [check_grade(g) for g in self.grades]

    @property
    def average(self) -> float:
        """Среднее только по выставленным отметкам."""
        total = count = 0
        for g in self.grades:
            if g is not None:
                total += g
                count += 1
        return total / count if count else 0.0
