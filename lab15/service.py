"""Сервис: связывает источник данных, правило и политику.

Зависимости передаются явно; сервис не создает источник и не знает формат CSV.
"""
from __future__ import annotations

from model import Policy, ScholarshipResult
from rules import Rule
from sources import StudentSource


class ScholarshipService:
    def __init__(self, source: StudentSource, rule: Rule) -> None:
        self._source = source
        self._rule = rule

    def execute(self, policy: Policy) -> ScholarshipResult:
        return self._rule(self._source.load(), policy)
