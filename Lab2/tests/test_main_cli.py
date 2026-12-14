from lab.io_utils import load_csv
from lab.main import main
from lab.models import Student
from lab.view import show


def test_session(monkeypatch, capsys, tmp_path):
    p = tmp_path / "input.csv"
    p.write_text("1,Иван,10\n", encoding="utf-8")
    answers = iter(
        [
            "1",
            str(p),
            "6",
            "1",
            "78,,0",
            "3",
            "7",
            "2",
            str(p),
            "1",
            str(p) + "missing",
            "3",
            "0",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert main([]) == 0
    out = capsys.readouterr().out
    assert "—" in out and "39.00" in out and "Иван" in out.split("не найден")[-1]
    assert load_csv(p)[1].grades == [78, None, 0]


def test_recovery(monkeypatch, capsys, tmp_path):
    p = tmp_path / "saved.csv"
    answers = iter(
        [
            "?",
            "x",
            "5",
            "7",
            "4",
            "1",
            "Ян",
            "0",
            "6",
            "1",
            "101",
            "6",
            "1",
            "",
            "11",
            "1",
            "Лев",
            "9",
            "avg",
            "10",
            "0",
            "2",
            str(p),
            "5",
            "1",
            "0",
            "да",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert main([]) == 0
    out = capsys.readouterr().out
    assert "не найден" in out and "от 0 до 100" in out and "Лев" in out
    assert load_csv(p) == {1: Student(1, "Лев")}


def test_batch(tmp_path, capsys):
    p = tmp_path / "out.csv"
    args = ["--load", "data/students.csv"]
    assert main(args + ["--sort", "avg", "--stats", "--top", "2", str(p)]) == 0
    assert "77.75" in capsys.readouterr().out
    assert len(p.read_text(encoding="utf-8").splitlines()) == 3
    assert main(args + ["--save", args[1]]) == 1


def test_columns(monkeypatch, capsys):
    monkeypatch.setenv("COLUMNS", "60")
    show([Student(1, "Ян", [0, None, 100]), Student(222, "Иванова Анна", [75])])
    rows = [s for s in capsys.readouterr().out.splitlines() if "│" in s]
    assert len(rows) == 3
    assert len({tuple(i for i, c in enumerate(s) if c == "│") for s in rows}) == 1
    assert "—" in rows[-1] and " 0 " in rows[1]


def test_wide(monkeypatch, capsys):
    monkeypatch.setenv("COLUMNS", "55")
    show([Student(1, "Анна", [100] * 12)])
    out = capsys.readouterr().out
    assert "№12" in out and out.count("ФИО") > 1
    assert max(map(len, out.splitlines())) <= 55
