"""Тесты источников, сервиса и CLI (интеграционные)."""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import main  # noqa: E402
from model import INCREASED, STANDARD, Student  # noqa: E402
from rules import RULES  # noqa: E402
from sample_data import SAMPLE_STUDENTS  # noqa: E402
from service import ScholarshipService  # noqa: E402
from sources import CsvFormatError, CsvSource, MemorySource  # noqa: E402

CSV_PATH = ROOT / "data" / "students.csv"


def csv_text():
    return CSV_PATH.read_text(encoding="utf-8")


class CsvSourceTests(unittest.TestCase):
    def test_csv_and_memory_give_same_normalized_data(self):
        self.assertEqual(CsvSource(csv_text()).load(), MemorySource(SAMPLE_STUDENTS).load())

    def test_empty_grades_field_becomes_empty_tuple(self):
        [student] = CsvSource("id,grades,debts\n6,,0\n").load()
        self.assertEqual(student, Student(6, (), 0))

    def test_header_only_and_empty_text_give_empty_tuple(self):
        self.assertEqual(CsvSource("id,grades,debts\n").load(), ())
        self.assertEqual(CsvSource("").load(), ())

    def test_broken_csv_is_not_silenced(self):
        broken = {
            "нечисловая оценка": "id,grades,debts\n1,90 abc,0\n",
            "оценка вне диапазона": "id,grades,debts\n1,90 150,0\n",
            "пустой ID": "id,grades,debts\n,90,0\n",
            "лишнее поле": "id,grades,debts\n1,90,0,extra\n",
            "нет поля": "id,grades,debts\n1,90\n",
            "чужой заголовок": "sid,marks,debts\n1,90,0\n",
        }
        for label, text in broken.items():
            with self.subTest(case=label):
                with self.assertRaises(CsvFormatError):
                    CsvSource(text).load()

    def test_error_message_contains_line_number(self):
        with self.assertRaisesRegex(CsvFormatError, "Строка 3"):
            CsvSource("id,grades,debts\n1,90,0\n2,x,0\n").load()


class ServiceIntegrationTests(unittest.TestCase):
    def test_all_source_and_rule_combinations_agree(self):
        sources = {"memory": MemorySource(SAMPLE_STUDENTS), "csv": CsvSource(csv_text())}
        for policy in (STANDARD, INCREASED):
            results = {
                (s_name, r_name): ScholarshipService(source, rule).execute(policy)
                for s_name, source in sources.items()
                for r_name, rule in RULES.items()
            }
            with self.subTest(policy=policy.name):
                self.assertEqual(len(set(results.values())), 1, results)

    def test_service_propagates_duplicate_id_error(self):
        text = "id,grades,debts\n1,90,0\n1,95,0\n"
        with self.assertRaises(ValueError):
            ScholarshipService(CsvSource(text), RULES["functional"]).execute(STANDARD)


class CliTests(unittest.TestCase):
    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_cli_normal_scenario_from_csv(self):
        code, out, _ = self.run_cli("--source", "csv", "--csv", str(CSV_PATH), "--rule", "functional")
        self.assertEqual(code, 0)
        self.assertIn("ID   2  средний  75.00", out)
        self.assertIn("нет оценок", out)

    def test_cli_reports_broken_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            path.write_text("id,grades,debts\n1,abc,0\n", encoding="utf-8")
            code, out, err = self.run_cli("--source", "csv", "--csv", str(path))
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("Ошибка формата CSV", err)

    def test_cli_reports_missing_file(self):
        code, _, err = self.run_cli("--source", "csv", "--csv", "no_such_file.csv")
        self.assertEqual(code, 2)
        self.assertIn("Ошибка", err)


if __name__ == "__main__":
    unittest.main()
