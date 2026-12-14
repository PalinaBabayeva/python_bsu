"""Чтение журнала и безопасная замена файлов после успешной записи."""

import csv
import json
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Iterator, TextIO, Union

from .errors import FormatError, StorageError, ValidationError
from .models import Student, integer, parse_grade
from .processing import Group, add, top

PathLike = Union[str, Path]


@contextmanager
def file_errors(path: PathLike) -> Iterator[None]:
    """Сообщить причину отказа на языке интерфейса."""
    try:
        yield
    except FileNotFoundError as exc:
        raise StorageError(f"Файл или каталог не найден — {path}") from exc
    except PermissionError as exc:
        raise StorageError(f"Нет доступа — {path}") from exc
    except IsADirectoryError as exc:
        raise StorageError(f"Вместо файла указан каталог — {path}") from exc
    except UnicodeError as exc:
        raise FormatError("Проверьте кодировку UTF-8.") from exc
    except (OSError, ValueError) as exc:
        raise StorageError(f"Ошибка файла {path} — {exc}") from exc


@contextmanager
def output(path: PathLike) -> Iterator[TextIO]:
    """Писать во временный файл рядом с целевым, затем заменить целевой."""
    target = Path(path)
    with file_errors(path):
        stream = NamedTemporaryFile(
            mode="w", dir=target.parent, delete=False, encoding="utf-8", newline=""
        )
        temp = Path(stream.name)
        try:
            with stream:
                yield stream
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)


def header(width: int) -> list[str]:
    """Сформировать имена полей журнала."""
    return ["id", "name"] + [f"grade{i + 1}" for i in range(width)]


def load_csv(path: PathLike) -> Group:
    """Прочитать файл целиком или сообщить о первой ошибке без частичной загрузки."""
    group: Group = {}
    first = True
    width = None
    with file_errors(path), open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            for row in reader:
                if not row or (len(row) == 1 and not row[0].strip()):
                    continue
                if first:
                    first = False
                    if row[0].strip().lower() == "id":
                        width = len(row) - 2
                        if [s.strip().lower() for s in row] != header(width):
                            raise ValidationError("Нужен заголовок id,name,grade1,…")
                        continue
                if len(row) < 2:
                    raise ValidationError("Нужны как минимум ID и ФИО.")
                if width is not None and len(row) > width + 2:
                    raise ValidationError("Лишние поля после последнего столбца.")
                grades = [parse_grade(s) for s in row[2:]]
                if width is not None:
                    grades.extend([None] * (width - len(grades)))
                add(group, Student(integer(row[0]), row[1], grades))
        except (ValidationError, csv.Error) as exc:
            raise FormatError(f"CSV, строка {reader.line_num} — {exc}") from exc
    if first:
        raise FormatError("Файл пуст.")
    return group


def save_csv(path: PathLike, group: Group) -> None:
    """Дополнить короткие строки пустыми ячейками без изменения модели."""
    width = max((len(s.grades) for s in group.values()), default=0)
    with output(path) as stream:
        writer = csv.writer(stream)
        writer.writerow(header(width))
        for s in group.values():
            writer.writerow(
                [s.id, s.name, *s.grades] + [None] * (width - len(s.grades))
            )


def export_top(path: PathLike, group: Group, n: int) -> None:
    """Свести отметки в одно поле, оставив пробелы на местах пропусков."""
    leaders = top(group, n)
    with output(path) as stream:
        writer = csv.writer(stream)
        writer.writerow(["id", "name", "average", "grades"])
        for s in leaders:
            grades = " ".join("" if g is None else str(g) for g in s.grades)
            writer.writerow([s.id, s.name, f"{s.average:.2f}", grades])


def export_json(path: PathLike, group: Group) -> None:
    """Сохранить массив объектов с явными null для пропусков."""
    with output(path) as stream:
        stream.write("[")
        for i, s in enumerate(group.values()):
            if i:
                stream.write(",")
            stream.write("\n  ")
            json.dump(dict(asdict(s), average=s.average), stream, ensure_ascii=False)
        stream.write("\n]\n")
