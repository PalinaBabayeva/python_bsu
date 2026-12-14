import pytest

from lab.errors import ValidationError
from lab.models import Student, parse_grade, parse_grades


@pytest.mark.parametrize(
    "text,expected",
    [
        ("", []),
        (" , , ", [None] * 3),
        ("0,,100", [0, None, 100]),
        (",1,", [None, 1, None]),
        ("78 - 0", [78, None, 0]),
        ("—", [None]),
        (" 4  10 ", [4, 10]),
    ],
)
def test_input(text, expected):
    assert parse_grades(text) == expected


@pytest.mark.parametrize("text", ["-1", "101", "4.0", "два", "1_0", "-"])
def test_invalid_grade(text):
    with pytest.raises(ValidationError):
        parse_grade(text)


@pytest.mark.parametrize(
    "args",
    [
        (True, "И"),
        ("1", "И"),
        (1, "  "),
        (1, None),
        (2, "а\nб"),
        (1, "И", [False]),
        (1, "И", [1.5]),
        (1, "И", None),
    ],
)
def test_bad_student(args):
    with pytest.raises(ValidationError):
        Student(*args)


@pytest.mark.parametrize(
    "grades,avg", [([], 0.0), ([None], 0.0), ([100, None, 0], 50.0)]
)
def test_average(grades, avg):
    assert Student(1, "А", grades).average == avg
