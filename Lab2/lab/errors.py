"""Ошибки предметной области и файловых операций."""


class JournalError(Exception):
    """Базовая ошибка журнала."""


class ValidationError(JournalError):
    """Нарушение ограничений входных данных."""


class DuplicateID(ValidationError):
    """Повторный идентификатор."""


class MissingStudent(JournalError):
    """Неизвестный идентификатор."""


class FormatError(JournalError):
    """Ошибка содержимого CSV."""


class StorageError(JournalError):
    """Ошибка доступа к файлу."""
