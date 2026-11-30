import os
import subprocess
import sys
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def run_cli(source: bytes) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", "-m", "src.main"],
        input=source,
        capture_output=True,
        cwd=ROOT,
        timeout=10,
        check=False,
    )


class CliTests(unittest.TestCase):
    def test_yaml_round_trip_with_utf8_bom(self):
        source = '$[on: "true", title: "Проба", data: {"2.0", -1.2, ""}]'
        result = run_cli(source.encode("utf-8-sig"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertIn("Проба".encode(), result.stdout)
        self.assertEqual(yaml.safe_load(result.stdout), {
            "on": "true", "title": "Проба", "data": ["2.0", -1.2, ""],
        })

    def test_print_writes_to_stderr(self):
        result = run_cli('?(print("Готово"))'.encode())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(yaml.safe_load(result.stdout), "Готово")
        self.assertEqual(result.stderr.decode().strip(), "Готово")

    def test_syntax_error_leaves_stdout_empty(self):
        result = run_cli(b'a := ?(print(1))\r\n$[name: {1.0 2.0}]\r\n')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn("Строка 2, столбец", result.stderr.decode())

    def test_evaluation_error_leaves_stdout_empty(self):
        result = run_cli(b'$[a: 1.0, b: ?(1 / 0)]')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn("деление на ноль", result.stderr.decode())

    def test_invalid_utf8(self):
        result = run_cli(b'"\xff"')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn("UTF-8", result.stderr.decode())

    @unittest.skipUnless(sys.platform == "win32", "Требуется Windows")
    def test_windows_launcher_reads_file(self):
        result = subprocess.run(
            ["cmd.exe", "/d", "/c", "run.bat", r"examples\web.cfg"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            cwd=ROOT,
            env=dict(os.environ, PYTHON=sys.executable),
            timeout=10,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(yaml.safe_load(result.stdout)["service"], "Каталог")

    def test_examples(self):
        cases = {
            "web.cfg": ("cache_sizes_mb", [128.0, 256.0, 512.0], ""),
            "greenhouse.cfg": ("thresholds_c", [24.0, 25.0], "24.5"),
            "bakery.cfg": ("plan", {
                "total_loaves": 24.0, "loaves_per_batch": 8.0,
                "flour_kg": 12.0,
            }, ""),
        }
        for filename, (key, expected, message) in cases.items():
            with self.subTest(example=filename):
                source = (ROOT / "examples" / filename).read_bytes()
                result = run_cli(source)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(yaml.safe_load(result.stdout)[key], expected)
                self.assertEqual(result.stderr.decode().strip(), message)
