"""Запуск журнала через python -m lab.main."""

import argparse
from pathlib import Path
from typing import Optional

from . import processing as op
from .errors import JournalError, ValidationError
from .io_utils import export_json, export_top, load_csv, save_csv
from .models import Grade, Student, integer, parse_grades
from .view import MENU, show, show_stats


def path_input() -> str:
    """Принять путь, в том числе скопированный в кавычках."""
    path = input("Путь к файлу › ").strip().strip('"')
    if not path:
        raise ValidationError("Пустой путь.")
    return path


def marks() -> list[Grade]:
    """Принять полный новый список с пустыми позициями."""
    return parse_grades(input("Отметки (78,,0 или 78 - 0, Enter — очистить) › "))


def edit(group: op.Group, choice: str) -> None:
    """Изменить одну запись."""
    sid = integer(input("ID › "))
    if choice == "4":
        op.add(group, Student(sid, input("ФИО › "), marks()))
    else:
        student = op.find(group, sid)
        print(student.name)
        if choice == "5":
            op.remove(group, sid)
        elif choice == "6":
            op.update(group, sid, grades=marks())
        else:
            op.update(group, sid, name=input("Новое ФИО › "))
    print("Журнал обновлён.")


def menu(group: op.Group) -> None:
    """Обрабатывать команды до выхода, сохраняя состояние при ошибках."""
    dirty = False
    print(MENU)
    while True:
        try:
            choice = input("\nКоманда (? — меню) › ").strip()
            if choice in ("0", "1") and dirty:
                if input(
                    "Отменить несохранённые изменения? [да/нет] › "
                ).strip().lower() not in ("да", "д", "y", "yes"):
                    continue
            if choice == "0":
                return
            if choice == "1":
                group = load_csv(path_input())
                dirty = False
                print(f"Загружено записей — {len(group)}")
            elif choice == "2":
                save_csv(path_input(), group)
                dirty = False
                print("Журнал сохранён.")
            elif choice == "3":
                show(list(group.values()))
            elif choice in ("4", "5", "6", "11"):
                edit(group, choice)
                dirty = True
            elif choice == "7":
                show_stats(op.statistics(group))
            elif choice == "8":
                n = integer(input("Число студентов › "), "N")
                export_top(path_input(), group, n)
                print("Рейтинг сохранён.")
            elif choice == "9":
                show(op.ordered(group, input("avg / name / id › ").strip().lower()))
            elif choice == "10":
                try:
                    threshold = float(input("Среднее от › ").replace(",", "."))
                except ValueError as exc:
                    raise ValidationError("Укажите числовой порог.") from exc
                show(op.filtered(group, threshold))
            elif choice == "12":
                export_json(path_input(), group)
                print("JSON сохранён.")
            elif choice == "?":
                print(MENU)
            else:
                print("Неизвестная команда. Введите ? для справки.")
        except JournalError as exc:
            print(f"Ошибка — {exc}")
        except (EOFError, KeyboardInterrupt):
            print("\nВвод завершён." + (" Изменения не сохранены." if dirty else ""))
            return


def main(argv: Optional[list[str]] = None) -> int:
    """Запустить меню либо выполнить пакетную обработку файла."""
    parser = argparse.ArgumentParser(description="Журнал группы")
    parser.add_argument("--load", type=Path, help="входной CSV")
    parser.add_argument("--save", type=Path, help="выровненный CSV")
    parser.add_argument(
        "--top", nargs=2, metavar=("N", "CSV"), help="выгрузить рейтинг"
    )
    parser.add_argument("--json", type=Path, help="выгрузить JSON")
    parser.add_argument("--sort", choices=("avg", "id", "name"))
    parser.add_argument("--stats", action="store_true", help="показать статистику")
    parser.add_argument("--show", action="store_true", help="показать таблицу")
    args = parser.parse_args(argv)
    batch = any((args.save, args.top, args.json, args.sort, args.stats, args.show))
    if batch and not args.load:
        parser.error("Для пакетной обработки нужен --load.")
    try:
        group = load_csv(args.load) if args.load else {}
        if not batch:
            menu(group)
            return 0
        paths = [
            p
            for p in (args.load, args.save, args.json, args.top and Path(args.top[1]))
            if p
        ]
        if len({p.resolve() for p in paths}) != len(paths):
            raise ValidationError("Используйте разные пути для входа и результатов.")
        if args.top:
            export_top(args.top[1], group, integer(args.top[0], "N"))
        if args.save:
            save_csv(args.save, group)
        if args.json:
            export_json(args.json, group)
        if args.sort or args.show:
            show(op.ordered(group, args.sort) if args.sort else list(group.values()))
        if args.stats:
            show_stats(op.statistics(group))
    except (JournalError, OSError, RuntimeError) as exc:
        print(f"Ошибка — {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
