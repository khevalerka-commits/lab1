"""CLI: единственное место ввода-вывода (аргументы, чтение файла, печать).

Примеры:
    python main.py
    python main.py --source csv --csv data/students.csv --rule functional
    python main.py --source csv --csv data/students.csv --policy increased
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from model import POLICIES, ScholarshipResult
from rules import RULES
from sample_data import SAMPLE_STUDENTS
from service import ScholarshipService
from sources import CsvFormatError, CsvSource, MemorySource, StudentSource


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Назначение стипендии (ЛР 15, вариант 1)")
    parser.add_argument("--source", choices=("memory", "csv"), default="memory")
    parser.add_argument("--csv", type=Path, help="путь к CSV (UTF-8) для --source csv")
    parser.add_argument("--rule", choices=sorted(RULES), default="imperative")
    parser.add_argument("--policy", choices=sorted(POLICIES), default="standard")
    return parser.parse_args(argv)


def build_source(args: argparse.Namespace) -> StudentSource:
    if args.source == "memory":
        return MemorySource(SAMPLE_STUDENTS)
    if args.csv is None:
        raise ValueError("Для --source csv укажите --csv ПУТЬ")
    return CsvSource(args.csv.read_text(encoding="utf-8"))


def format_result(result: ScholarshipResult) -> str:
    lines = ["Допущены к стипендии:"]
    lines += [f"  ID {d.sid:>3}  средний {d.mean:6.2f}" for d in result.admitted] or ["  нет"]
    lines.append("Отказ:")
    for d in result.refused:
        mean = "  —   " if d.mean is None else f"{d.mean:6.2f}"
        lines.append(f"  ID {d.sid:>3}  средний {mean}  причины: {'; '.join(d.reasons)}")
    if not result.refused:
        lines.append("  нет")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        source = build_source(args)
        service = ScholarshipService(source, RULES[args.rule])
        result = service.execute(POLICIES[args.policy])
    except CsvFormatError as error:
        print(f"Ошибка формата CSV: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 2
    print(f"Источник: {args.source}, правило: {args.rule}, политика: {args.policy}")
    print(format_result(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
