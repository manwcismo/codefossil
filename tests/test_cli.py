import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codefossil import LAYER_IDS, decode_morse

ROOT = Path(__file__).resolve().parent.parent


def run_cli(*args, stdin=None):
    return subprocess.run(
        [sys.executable, "-m", "codefossil", *args],
        cwd=ROOT, input=stdin, capture_output=True, text=True, timeout=60)


class TestCli(unittest.TestCase):
    def test_all_layers_from_file(self):
        proc = run_cli("examples/grade.py")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for title in ["现代语言", "C 语言", "B 语言", "x86-64 汇编",
                      "机器码", "打孔卡片", "电报码"]:
            self.assertIn(title, proc.stdout)

    def test_single_layer_c(self):
        proc = run_cli("examples/fibonacci.c", "--layer", "c")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("int fib(int n)", proc.stdout)
        self.assertNotIn("打孔卡片", proc.stdout)

    def test_single_layer_punchcard(self):
        proc = run_cli("examples/sum.js", "--layer", "punchcard")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("card 1/", proc.stdout)
        self.assertIn("●", proc.stdout)

    def test_single_layer_morse_decodes_to_hex(self):
        proc = run_cli("examples/sum.js", "--layer", "morse")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        hex_text = decode_morse(proc.stdout)
        self.assertRegex(hex_text, r"^[0-9A-F]+$")

    def test_layer_alias(self):
        proc = run_cli("examples/sum.js", "--layer", "telegraph")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(".", proc.stdout)

    def test_json_output(self):
        proc = run_cli("examples/grade.py", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["source_language"], "python")
        self.assertEqual([layer["id"] for layer in data["layers"]],
                         list(LAYER_IDS))
        punch = data["layers"][5]
        self.assertGreater(punch["data"]["card_count"], 0)

    def test_stdin_with_from(self):
        proc = run_cli("-", "--from", "python", "--layer", "b",
                       stdin="print(1 + 2)\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("extrn printf;", proc.stdout)

    def test_stdin_without_from_is_an_error(self):
        proc = run_cli("-", stdin="print(1)\n")
        self.assertNotEqual(proc.returncode, 0)

    def test_unconvertible_code_reports_and_exits_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.py"
            path.write_text("class Foo:\n    pass\n", encoding="utf-8")
            proc = run_cli(str(path))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("could not be excavated", proc.stdout)
        self.assertNotIn("Traceback", proc.stderr)

    def test_failed_single_layer_exits_1(self):
        proc = run_cli("-", "--from", "python", "--layer", "morse",
                       stdin="class Foo:\n    pass\n")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("could not be excavated", proc.stderr)

    def test_missing_file_exits_2(self):
        proc = run_cli("examples/nope.py")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("cannot read", proc.stderr)

    def test_unknown_extension_needs_from(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "code.txt"
            path.write_text("print(1)\n", encoding="utf-8")
            proc = run_cli(str(path))
            self.assertNotEqual(proc.returncode, 0)
            proc = run_cli(str(path), "--from", "python", "--layer", "c")
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_raw_bin_and_hex_files_are_binary_sources(self):
        raw = bytes.fromhex("b805000000c3")  # mov eax,5; ret
        with tempfile.TemporaryDirectory() as tmp:
            bin_path = Path(tmp) / "prog.bin"
            bin_path.write_bytes(raw)
            hex_path = Path(tmp) / "prog.hex"
            hex_path.write_text("b8 05 00 00 00 c3\n", encoding="utf-8")
            for path in (bin_path, hex_path):
                proc = run_cli(str(path), "--layer", "c")
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn("printf", proc.stdout)

    def test_stdin_binary_raw_bytes(self):
        proc = subprocess.run(
            [sys.executable, "-m", "codefossil", "-", "--from", "binary",
             "--layer", "c"],
            cwd=ROOT, input=bytes.fromhex("b805000000c3"),
            capture_output=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(b"printf", proc.stdout)

    def test_json_and_layer_conflict_is_an_error(self):
        proc = run_cli("examples/grade.py", "--json", "--layer", "b")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("cannot be used together", proc.stderr)

    def test_version(self):
        proc = run_cli("--version")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("codefossil", proc.stdout)


if __name__ == "__main__":
    unittest.main()
