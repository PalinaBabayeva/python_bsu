import pytest

from lab.models import Student


@pytest.fixture
def group():
    return {
        3: Student(3, "Яна", [100, None, 0]),
        2: Student(2, "Антон", [50]),
        1: Student(1, "Юлия", [90]),
    }
