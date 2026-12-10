"""Источники данных. Преобразуют внешнее представление в модель Student.

Источники не знают правила стипендии и не читают файлы сами:
CsvSource получает уже прочитанный текст (чтение — в main.py).
"""
from __future__ import annotations

import csv
from io import StringIO
from typing import Iterable, Protocol

from model import Student

CSV_COLUMNS = ("id", "grades", "debts")


class CsvFormatError(ValueError):
    """Поврежденный или некорректный CSV. Строки не пропускаются молча."""


class StudentSource(Protocol):
    def load(self) -> tuple[Student, ...]: ...


class MemorySource:
    """Источник в памяти: хранит неизменяемую копию коллекции."""

    def __init__(self, students: Iterable[Student]) -> None:
        self._students = tuple(students)

    def load(self) -> tuple[Student, ...]:
        return self._students


class CsvSource:
    """Источник из CSV-текста.

    Формат (UTF-8, разделитель — запятая, первая строка — заголовок):
        id,grades,debts
        1,90 85 95,0
        6,,0            <- пустые оценки допустимы
    grades — целые через пробел; debts — целое >= 0.
    """

    def __init__(self, text: str) -> None:
        if not isinstance(text, str):
            raise TypeError("CsvSource ожидает текст CSV")
        self._text = text

    def load(self) -> tuple[Student, ...]:
        reader = csv.DictReader(StringIO(self._text))
        if reader.fieldnames is None:          # совсем пустой текст
            return ()
        header = tuple(name.strip() for name in reader.fieldnames)
        if header != CSV_COLUMNS:
            raise CsvFormatError(f"Ожидался заголовок {','.join(CSV_COLUMNS)}, получено {','.join(header)}")
        return tuple(self._parse_row(row, reader.line_num) for row in reader)

    @staticmethod
    def _parse_row(row: dict, line: int) -> Student:
        if None in row or any(value is None for value in row.values()):
            raise CsvFormatError(f"Строка {line}: неверное число полей")
        try:
            return Student(
                sid=int(row["id"].strip()),
                grades=tuple(int(g) for g in row["grades"].split()),
                debts=int(row["debts"].strip()),
            )
        except ValueError as error:
            raise CsvFormatError(f"Строка {line}: {error}") from error
