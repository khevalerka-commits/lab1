"""Модульные тесты правила: контракт, границы, ошибки, эквивалентность версий."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from model import INCREASED, STANDARD, Policy, Student  # noqa: E402
from rules import NO_GRADES, RULES, functional_rule, imperative_rule  # noqa: E402
from sample_data import SAMPLE_STUDENTS  # noqa: E402


def admitted_pairs(result):
    return [(d.sid, d.mean) for d in result.admitted]


def refused_ids(result):
    return [d.sid for d in result.refused]


class RuleContractTests(unittest.TestCase):
    """Каждый тест выполняется для обеих реализаций через subTest."""

    def for_each_rule(self, check):
        for name, rule in RULES.items():
            with self.subTest(rule=name):
                check(rule)

    def test_standard_policy_matches_manual_calculation(self):
        def check(rule):
            result = rule(SAMPLE_STUDENTS, STANDARD)
            self.assertEqual(admitted_pairs(result),
                             [(1, 90.0), (4, 90.0), (10, 90.0), (8, 80.0), (2, 75.0)])
            self.assertEqual(refused_ids(result), [3, 5, 6, 7, 9])
        self.for_each_rule(check)

    def test_increased_policy_matches_manual_calculation(self):
        def check(rule):
            result = rule(SAMPLE_STUDENTS, INCREASED)
            self.assertEqual(admitted_pairs(result), [(1, 90.0), (4, 90.0), (10, 90.0)])
            self.assertEqual(refused_ids(result), [2, 3, 5, 6, 7, 8, 9])
        self.for_each_rule(check)

    def test_empty_collection_gives_empty_result(self):
        def check(rule):
            result = rule((), STANDARD)
            self.assertEqual(result.admitted, ())
            self.assertEqual(result.refused, ())
        self.for_each_rule(check)

    def test_empty_grades_is_refusal_not_hidden_zero(self):
        def check(rule):
            [decision] = rule((Student(6, (), 0),), STANDARD).refused
            self.assertIsNone(decision.mean)
            self.assertEqual(decision.reasons, (NO_GRADES,))
        self.for_each_rule(check)

    def test_boundary_mean_is_included(self):
        students = (Student(1, (75,), 0), Student(2, (74, 75), 0))   # 75.0 и 74.5

        def check(rule):
            result = rule(students, STANDARD)
            self.assertEqual(admitted_pairs(result), [(1, 75.0)])
            self.assertEqual(refused_ids(result), [2])
        self.for_each_rule(check)

    def test_equal_means_are_ordered_by_id(self):
        students = (Student(30, (80,), 0), Student(10, (80,), 0), Student(20, (70, 90), 0))

        def check(rule):
            self.assertEqual([d.sid for d in rule(students, STANDARD).admitted], [10, 20, 30])
        self.for_each_rule(check)

    def test_all_refusal_reasons_are_reported(self):
        def check(rule):
            [decision] = rule((Student(9, (60, 45), 2),), STANDARD).refused
            self.assertEqual(len(decision.reasons), 3)   # долги, среднее, низкая оценка
        self.for_each_rule(check)

    def test_duplicate_id_is_rejected(self):
        students = (Student(1, (90,), 0), Student(1, (95,), 0))
        self.for_each_rule(lambda rule: self.assertRaises(ValueError, rule, students, STANDARD))

    def test_non_student_item_is_rejected(self):
        self.for_each_rule(lambda rule: self.assertRaises(TypeError, rule, [("1", 90)], STANDARD))

    def test_input_is_not_mutated(self):
        def check(rule):
            data = list(SAMPLE_STUDENTS)
            snapshot = list(data)
            rule(data, STANDARD)
            self.assertEqual(data, snapshot)
        self.for_each_rule(check)

    def test_accepts_one_shot_iterator(self):
        def check(rule):
            result = rule(iter(SAMPLE_STUDENTS), STANDARD)
            self.assertEqual(len(result.admitted) + len(result.refused), len(SAMPLE_STUDENTS))
        self.for_each_rule(check)


class ModelInvariantTests(unittest.TestCase):
    def test_invalid_student_values_are_rejected(self):
        bad = [
            dict(sid=0, grades=(90,)), dict(sid=True, grades=(90,)),
            dict(sid=1, grades=[90]), dict(sid=1, grades=(101,)),
            dict(sid=1, grades=(-1,)), dict(sid=1, grades=(90.0,)),
            dict(sid=1, grades=(90,), debts=-1),
        ]
        for kwargs in bad:
            with self.subTest(**{k: repr(v) for k, v in kwargs.items()}):
                with self.assertRaises(ValueError):
                    Student(**kwargs)

    def test_invalid_policy_is_rejected(self):
        with self.assertRaises(ValueError):
            Policy("x", min_mean=101, max_debts=0, min_grade=50)
        with self.assertRaises(ValueError):
            Policy("x", min_mean=75, max_debts=-1, min_grade=50)
        with self.assertRaises(TypeError):
            imperative_rule(SAMPLE_STUDENTS, "standard")


class EquivalenceTests(unittest.TestCase):
    def test_versions_are_equivalent_on_random_data(self):
        rng = random.Random(15)          # фиксированное зерно — воспроизводимость
        for case in range(300):
            students = tuple(
                Student(sid, tuple(rng.randint(40, 100) for _ in range(rng.randint(0, 5))),
                        rng.randint(0, 2))
                for sid in rng.sample(range(1, 1000), rng.randint(0, 12))
            )
            for policy in (STANDARD, INCREASED):
                with self.subTest(case=case, policy=policy.name):
                    self.assertEqual(imperative_rule(students, policy),
                                     functional_rule(students, policy))


if __name__ == "__main__":
    unittest.main()
