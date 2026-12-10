"""Расчетное ядро: правило назначения стипендии в двух эквивалентных версиях.

Обе функции чистые: не читают файлы, не печатают, не меняют входные данные.
Контракт (одинаковый для обеих версий):

  вход:   коллекция Student, Policy;
  выход:  ScholarshipResult;
  ошибки: ValueError — повторяющийся ID; TypeError — элемент не Student
          или policy не Policy;
  пустая коллекция -> пустой результат;
  нет оценок       -> отказ с причиной NO_GRADES (не «скрытый ноль»);
  граница min_mean -> включается;
  равные средние   -> упорядочиваются по возрастанию ID.
"""
from __future__ import annotations

from collections import Counter
from typing import Callable, Iterable

from model import Decision, Policy, ScholarshipResult, Student

NO_GRADES = "нет оценок"

Rule = Callable[[Iterable[Student], Policy], ScholarshipResult]


# ---------- общие предусловия и форматирование (не бизнес-логика) ----------

def validate_input(students: tuple[Student, ...], policy: Policy) -> None:
    """Проверить типы и уникальность ID. Ничего не изменяет."""
    if not isinstance(policy, Policy):
        raise TypeError("policy должна быть экземпляром Policy")
    for item in students:
        if not isinstance(item, Student):
            raise TypeError(f"Ожидался Student, получено {type(item).__name__}")
    duplicates = sorted(sid for sid, n in Counter(s.sid for s in students).items() if n > 1)
    if duplicates:
        raise ValueError(f"Повторяющиеся ID: {duplicates}")


def debts_reason(debts: int, limit: int) -> str:
    return f"задолженностей: {debts} (допустимо не более {limit})"


def mean_reason(mean: float, threshold: float) -> str:
    return f"средний балл {mean:.2f} ниже порога {threshold}"


def low_grade_reason(grade: int, threshold: int) -> str:
    return f"есть оценка {grade} ниже {threshold}"


def admitted_key(decision: Decision) -> tuple[float, int]:
    return (-decision.mean, decision.sid)


# ---------- версия 1: императивная (явный цикл и накопление) ----------

def imperative_rule(students: Iterable[Student], policy: Policy) -> ScholarshipResult:
    students = tuple(students)
    validate_input(students, policy)

    admitted: list[Decision] = []
    refused: list[Decision] = []
    for student in students:
        reasons: list[str] = []
        mean = None
        if not student.grades:
            reasons.append(NO_GRADES)
        if student.debts > policy.max_debts:
            reasons.append(debts_reason(student.debts, policy.max_debts))
        if student.grades:
            total = 0
            lowest = student.grades[0]
            for grade in student.grades:
                total += grade
                if grade < lowest:
                    lowest = grade
            mean = total / len(student.grades)
            if mean < policy.min_mean:
                reasons.append(mean_reason(mean, policy.min_mean))
            if lowest < policy.min_grade:
                reasons.append(low_grade_reason(lowest, policy.min_grade))

        decision = Decision(student.sid, not reasons, mean, tuple(reasons))
        if decision.admitted:
            admitted.append(decision)
        else:
            refused.append(decision)

    admitted.sort(key=admitted_key)
    refused.sort(key=lambda d: d.sid)
    return ScholarshipResult(tuple(admitted), tuple(refused))


# ---------- версия 2: функциональная (композиция преобразований) ----------

def _mean(grades: tuple[int, ...]) -> float | None:
    return sum(grades) / len(grades) if grades else None


def _reasons(student: Student, mean: float | None, policy: Policy) -> tuple[str, ...]:
    # Каждая проверка — пара (условие отказа, ленивое построение причины).
    checks = (
        (not student.grades, lambda: NO_GRADES),
        (student.debts > policy.max_debts,
         lambda: debts_reason(student.debts, policy.max_debts)),
        (mean is not None and mean < policy.min_mean,
         lambda: mean_reason(mean, policy.min_mean)),
        (bool(student.grades) and min(student.grades) < policy.min_grade,
         lambda: low_grade_reason(min(student.grades), policy.min_grade)),
    )
    return tuple(make() for failed, make in checks if failed)


def _decide(student: Student, policy: Policy) -> Decision:
    mean = _mean(student.grades)
    reasons = _reasons(student, mean, policy)
    return Decision(student.sid, not reasons, mean, reasons)


def functional_rule(students: Iterable[Student], policy: Policy) -> ScholarshipResult:
    students = tuple(students)
    validate_input(students, policy)
    decisions = tuple(_decide(s, policy) for s in students)
    return ScholarshipResult(
        admitted=tuple(sorted((d for d in decisions if d.admitted), key=admitted_key)),
        refused=tuple(sorted((d for d in decisions if not d.admitted), key=lambda d: d.sid)),
    )


RULES: dict[str, Rule] = {
    "imperative": imperative_rule,
    "functional": functional_rule,
}
