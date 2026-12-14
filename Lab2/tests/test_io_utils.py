import csv
import json

import pytest

from lab.errors import FormatError, StorageError
from lab.io_utils import export_json, export_top, load_csv, save_csv
from lab.models import Student


@pytest.mark.parametrize("prefix", ["", "\ufeffid,name,grade1,grade2,grade3\n"])
def test_roundtrip(tmp_path, prefix):
    path = tmp_path / "список.csv"
    path.write_text(prefix + '\n1,"Анна, А.",,0,\n', encoding="utf-8")
    group = load_csv(path)
    assert group[1] == Student(1, "Анна, А.", [None, 0, None])
    save_csv(path, group)
    assert load_csv(path) == group


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   \n",
        "id,wrong",
        "id,name,grade2",
        "1",
        ",И",
        "1,,10",
        "2,А,20\n2,Б,30",
        "1,И,три",
        "1,И,-2",
        "1,И,101",
        '1,"И',
        "id,name\n1,И,0",
    ],
)
def test_invalid(tmp_path, text):
    path = tmp_path / "bad.csv"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(FormatError):
        load_csv(path)


def test_alignment(group, tmp_path):
    p = tmp_path / "a.csv"
    save_csv(p, group)
    assert p.read_text(encoding="utf-8").splitlines()[-1] == "1,Юлия,90,,"
    assert load_csv(p)[1].grades == [90, None, None]
    assert group[1].grades == [90]
    save_csv(p, {})
    assert load_csv(p) == {}


def test_exports(group, tmp_path):
    p = tmp_path / "top.csv"
    export_top(p, group, 3)
    with p.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.reader(stream))
    assert rows[0] == ["id", "name", "average", "grades"]
    assert rows[1] == ["1", "Юлия", "90.00", "90"]
    assert rows[-1][-1] == "100  0"
    export_json(p, group)
    assert json.loads(p.read_text(encoding="utf-8"))[0]["grades"] == [100, None, 0]


def test_access(tmp_path, monkeypatch, group):
    p = tmp_path / "a.csv"
    with pytest.raises(StorageError):
        load_csv(p)
    p.write_bytes(b"\xff")
    with pytest.raises(FormatError):
        load_csv(p)

    def denied(*args):
        raise PermissionError

    monkeypatch.setattr(type(p), "replace", denied)
    with pytest.raises(StorageError, match="Нет доступа"):
        save_csv(p, group)
    assert p.read_bytes() == b"\xff" and list(tmp_path.iterdir()) == [p]
