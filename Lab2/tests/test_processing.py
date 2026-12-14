import pytest

from lab import processing as op
from lab.errors import DuplicateID, MissingStudent, ValidationError
from lab.models import Student


def test_edit(group):
    with pytest.raises(DuplicateID):
        op.add(group, Student(1, "Иван"))
    with pytest.raises(ValidationError):
        op.update(group, 1, name="Алла", grades=[101])
    assert group[1] == Student(1, "Юлия", [90])
    op.update(group, 1, grades=[])
    op.update(group, 1, name="Алла")
    assert group[1] == Student(1, "Алла")
    op.remove(group, 1)
    with pytest.raises(MissingStudent):
        op.remove(group, 1)
    with pytest.raises(MissingStudent):
        op.update(group, 1, grades=[])


@pytest.mark.parametrize(
    "key,ids", [("avg", [1, 2, 3]), ("name", [2, 1, 3]), ("id", [1, 2, 3])]
)
def test_sort(group, key, ids):
    assert [s.id for s in op.ordered(group, key)] == ids
    assert list(group) == [3, 2, 1]


def test_top_filter(group):
    assert op.top(group, 2) == [group[1], group[2]]
    assert op.top(group, 8) == op.ordered(group, "avg")
    assert op.filtered(group, 90) == [group[1]]
    assert len(op.filtered(group, 50)) == 3
    with pytest.raises(ValidationError):
        op.top(group, 0)
    with pytest.raises(ValidationError):
        op.filtered(group, float("nan"))


def test_weighted(group):
    s = op.statistics(group)
    assert (s.count, s.overall_avg, s.median) == (3, 60, 70)
    assert (s.best, s.worst) == (group[1], group[3])
    assert s.modes == [0, 50, 90, 100]
    assert sum(s.distribution) == 4


def test_no_grades():
    s = op.statistics({})
    assert s.best is s.worst is s.median is None
    assert not s.count and not s.modes and s.overall_avg == 0
    assert op.statistics({1: Student(1, "А")}).median is None


def test_odd(group):
    op.update(group, 2, grades=[90, 0])
    s = op.statistics(group)
    assert s.median == 90 and s.modes == [0, 90]
