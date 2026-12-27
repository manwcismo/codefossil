import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codefossil import (LAYER_IDS, decode_morse, decode_punchcards,
                        encode_morse, encode_punchcards, excavate,
                        normalize_layer)
from codefossil.punchcard import PunchCard

ROOT = Path(__file__).resolve().parent.parent

PY_GRADE = (ROOT / "examples" / "grade.py").read_text(encoding="utf-8")
C_FIB = (ROOT / "examples" / "fibonacci.c").read_text(encoding="utf-8")
JS_SUM = (ROOT / "examples" / "sum.js").read_text(encoding="utf-8")


def cards_from_data(layer):
    """Rebuild PunchCards from a layer's JSON-able data."""
    cards = []
    for card in layer.data["cards"]:
        rows = card["rows"]
        columns = tuple(tuple(rows[i] for i in col)
                        for col in card["columns"])
        cards.append(PunchCard(text=card["text"], columns=columns))
    return cards


class TestExcavate(unittest.TestCase):
    def assert_all_layers_ok(self, result):
        self.assertEqual([layer.id for layer in result.layers],
                         list(LAYER_IDS))
        for layer in result.layers:
            self.assertIsNone(layer.error, f"{layer.id}: {layer.error}")
            self.assertTrue(layer.content.strip(), layer.id)
        self.assertTrue(result.converted_ok)

    def test_python_excavates_every_layer(self):
        result = excavate(PY_GRADE, "python")
        self.assert_all_layers_ok(result)
        self.assertEqual(result.source_language, "python")
        self.assertEqual(result.layer("source").content, PY_GRADE)
        self.assertIn("int main(void)", result.layer("c").content)
        self.assertIn("printf", result.layer("c").content)
        self.assertIn("extrn printf;", result.layer("b").content)
        self.assertIn("main()", result.layer("b").content)
        self.assertIn("section .text", result.layer("asm").content)
        self.assertIn("_start", result.layer("asm").content)

    def test_c_and_javascript_sources(self):
        self.assert_all_layers_ok(excavate(C_FIB, "c"))
        self.assert_all_layers_ok(excavate(JS_SUM, "javascript"))

    def test_machine_punch_and_morse_agree_on_hex(self):
        result = excavate(PY_GRADE, "python")
        machine = result.layer("machine")
        hex_text = machine.data["hex"]
        self.assertGreater(machine.data["byte_count"], 0)
        self.assertEqual(len(hex_text), machine.data["byte_count"] * 2)
        bytes.fromhex(hex_text)  # must be valid hex

        punch = result.layer("punchcard")
        self.assertEqual(punch.data["hex"], hex_text)
        self.assertEqual(decode_punchcards(cards_from_data(punch)), hex_text)

        morse = result.layer("morse")
        self.assertEqual(morse.data["hex"], hex_text)
        self.assertEqual(decode_morse(morse.content), hex_text)

    def test_other_modern_languages(self):
        samples = {
            "go": ("package main\n\nimport \"fmt\"\n\n"
                   "func main() {\n\ttotal := 0\n"
                   "\tfor i := 1; i <= 10; i++ {\n\t\ttotal += i\n\t}\n"
                   "\tfmt.Println(total)\n}\n"),
            "rust": ("fn main() {\n    let mut total = 0;\n"
                     "    for i in 1..=10 {\n        total += i;\n    }\n"
                     "    println!(\"{}\", total);\n}\n"),
            "ruby": ("total = 0\nfor i in 1..10\n  total += i\nend\n"
                     "puts total\n"),
        }
        for lang, source in samples.items():
            with self.subTest(lang=lang):
                self.assert_all_layers_ok(excavate(source, lang))

    def test_unconvertible_code_warns_instead_of_crashing(self):
        result = excavate("class Foo:\n    pass\n", "python")
        self.assertEqual([layer.id for layer in result.layers],
                         list(LAYER_IDS))
        self.assertTrue(result.layer("source").ok)
        for layer_id in LAYER_IDS[1:]:
            self.assertIsNotNone(result.layer(layer_id).error, layer_id)
        self.assertIn("machine-code layer failed",
                      result.layer("punchcard").error)
        self.assertIn("machine-code layer failed",
                      result.layer("morse").error)
        self.assertFalse(result.converted_ok)

    def test_partial_failure_keeps_other_layers(self):
        # Arrays convert to C/B but the vendored assembly back end
        # cannot handle this program; the dig must still report
        # every layer rather than raising.
        source = ("const values = [1, 2, 3, 4];\nlet sum = 0;\n"
                  "for (const v of values) {\n  sum += v;\n}\n"
                  "console.log(sum);\n")
        result = excavate(source, "javascript")
        self.assertEqual([layer.id for layer in result.layers],
                         list(LAYER_IDS))
        self.assertTrue(result.layer("source").ok)
        self.assertTrue(result.layer("c").ok)

    def test_empty_input(self):
        result = excavate("   \n", "python")
        self.assertTrue(result.layer("source").ok)
        for layer_id in LAYER_IDS[1:]:
            self.assertIn("empty", result.layer(layer_id).error)
        self.assertFalse(result.converted_ok)

    def test_unknown_language_raises(self):
        with self.assertRaises(Exception):
            excavate("print(1)", "cobol")

    def test_non_string_source_raises_cleanly(self):
        with self.assertRaises(Exception) as ctx:
            excavate(None, "python")
        self.assertIn("must be str", str(ctx.exception))
        with self.assertRaises(TypeError):
            encode_morse(None)
        with self.assertRaises(TypeError):
            encode_punchcards(None)

    def test_layer_aliases(self):
        self.assertEqual(normalize_layer("hex"), "machine")
        self.assertEqual(normalize_layer("Punch"), "punchcard")
        self.assertEqual(normalize_layer("telegraph"), "morse")
        self.assertEqual(normalize_layer("assembly"), "asm")
        with self.assertRaises(ValueError):
            normalize_layer("stone-tablet")

    def test_to_dict_is_json_shaped(self):
        import json
        data = excavate(JS_SUM, "javascript").to_dict()
        json.dumps(data)  # must not raise
        self.assertEqual(data["source_language"], "javascript")
        self.assertEqual([layer["id"] for layer in data["layers"]],
                         list(LAYER_IDS))


if __name__ == "__main__":
    unittest.main()
