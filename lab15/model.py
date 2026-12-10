"""Предметная модель подсистемы «Назначение стипендии».

Модуль не выполняет ввод-вывод. Все типы неизменяемы (frozen dataclass,
кортежи), инварианты проверяются при создании объекта.
"""
from __future__ import annotations

from dataclasses import dataclass

MIN_GRADE = 0
MAX_GRADE = 100


def _is_int(value: object) -> bool:
    """bool — подкласс int, поэтому True/False отвергаются явно."""
    return type(value) is int


@dataclass(frozen=True)
class Student:
    """Студент: ID, оценки за сессию и число академических задолженностей.

    Инварианты:
      * sid — целое число > 0;
      * grades — кортеж целых чисел из диапазона 0..100 (может быть пустым);
      * debts — целое число >= 0.
    """

    sid: int
    grades: tuple[int, ...]
    debts: int = 0

    def __post_init__(self) -> None:
        if not _is_int(self.sid) or self.sid <= 0:
            raise ValueError(f"Некорректный ID: {self.sid!r}")
        if not isinstance(self.grades, tuple):
            raise ValueError(f"Студент {self.sid}: оценки должны быть кортежем")
        for grade in self.grades:
            if not _is_int(grade) or not MIN_GRADE <= grade <= MAX_GRADE:
                raise ValueError(f"Студент {self.sid}: некорректная оценка {grade!r}")
        if not _is_int(self.debts) or self.debts < 0:
            raise ValueError(f"Студент {self.sid}: некорректное число задолженностей {self.debts!r}")


@dataclass(frozen=True)
class Policy:
    """Политика допуска к стипендии.

    Студент допускается, если одновременно:
      * есть хотя бы одна оценка;
      * задолженностей не больше max_debts;
      * средний балл >= min_mean (граница включается);
      * каждая оценка >= min_grade.
    """

    name: str
    min_mean: float
    max_debts: int
    min_grade: int

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Имя политики не может быть пустым")
        if type(self.min_mean) not in (int, float) or not MIN_GRADE <= self.min_mean <= MAX_GRADE:
            raise ValueError(f"Некорректный порог среднего: {self.min_mean!r}")
        if not _is_int(self.max_debts) or self.max_debts < 0:
            raise ValueError(f"Некорректный лимит задолженностей: {self.max_debts!r}")
        if not _is_int(self.min_grade) or not MIN_GRADE <= self.min_grade <= MAX_GRADE:
            raise ValueError(f"Некорректная минимальная оценка: {self.min_grade!r}")


# Две бизнес-политики варианта 1. Реализации правила сравниваются
# внутри одной фиксированной политики, а не между политиками.
STANDARD = Policy(name="standard", min_mean=75, max_debts=0, min_grade=50)
INCREASED = Policy(name="increased", min_mean=90, max_debts=0, min_grade=85)

POLICIES: dict[str, Policy] = {p.name: p for p in (STANDARD, INCREASED)}


@dataclass(frozen=True)
class Decision:
    """Решение по одному студенту. mean = None, если оценок нет."""

    sid: int
    admitted: bool
    mean: float | None
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class ScholarshipResult:
    """Итог расчета.

    admitted — допущенные, по убыванию среднего, при равенстве по возрастанию ID;
    refused  — получившие отказ, по возрастанию ID, с причинами.
    """

    admitted: tuple[Decision, ...]
    refused: tuple[Decision, ...]
