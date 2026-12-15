import subprocess
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[2] / ".agents" / "skills" / "evalbase-rules" / "assets" / "checks" / "test_checks_template.py"
CHECK = 'def check_digits(record, output):\n    return None if "acct" not in record["input"] else "42" not in output\n'


def run(tmp_path, selftest):
    src = TEMPLATE.read_text(encoding="utf-8")
    src = src.replace('CHECKS = {"too_long": check_max_length}', CHECK + 'CHECKS = {"too_long": check_max_length, "digits": check_digits}')
    src = src.replace('SELFTESTS = {"too_long": ("a short answer", "word " * 61)}',
                      'SELFTESTS = {"too_long": ("a short answer", "word " * 61), "digits": %s}' % selftest)
    (tmp_path / "test_x.py").write_text(src, encoding="utf-8")
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-k", "selftest", str(tmp_path / "test_x.py")],
                          capture_output=True, text=True, cwd=tmp_path).returncode


REC = '{"id": "s", "input": "acct"}'


def test_selftest_accepts_optional_record(tmp_path):
    assert run(tmp_path, '("acct none", "acct 42", %s)' % REC) == 0


def test_selftest_without_record_still_fails_for_record_dependent_check(tmp_path):
    assert run(tmp_path, '("acct none", "acct 42")') != 0


def test_selftest_with_record_still_catches_wrong_selftest(tmp_path):
    assert run(tmp_path, '("acct none", "acct none", %s)' % REC) != 0
