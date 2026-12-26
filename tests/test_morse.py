import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codefossil.morse import MORSE_CODE, decode_morse, encode_morse


class TestMorse(unittest.TestCase):
    def test_known_codes(self):
        self.assertEqual(encode_morse("SOS"), "... --- ...")
        self.assertEqual(encode_morse("E"), ".")
        self.assertEqual(encode_morse("T"), "-")
        self.assertEqual(encode_morse("0123456789"),
                         "----- .---- ..--- ...-- ....- "
                         "..... -.... --... ---.. ----.")
        self.assertEqual(decode_morse("... --- ..."), "SOS")

    def test_word_separator(self):
        self.assertEqual(encode_morse("HELLO WORLD"),
                         ".... . .-.. .-.. --- / .-- --- .-. .-.. -..")
        self.assertEqual(
            decode_morse(".... . .-.. .-.. --- / .-- --- .-. .-.. -.."),
            "HELLO WORLD")

    def test_round_trip(self):
        for text in ["ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                     "0123456789ABCDEF",
                     "WHAT HATH GOD WROUGHT",
                     ".,?'!/()&:;=+-_\"$@"]:
            self.assertEqual(decode_morse(encode_morse(text)), text)

    def test_every_supported_character_round_trips(self):
        for ch in MORSE_CODE:
            if ch == " ":
                continue
            self.assertEqual(decode_morse(encode_morse(ch)), ch)

    def test_lowercase_and_extra_space(self):
        self.assertEqual(encode_morse("  sos  "), "... --- ...")
        self.assertEqual(decode_morse("  ...   ---   ...  "), "SOS")

    def test_empty(self):
        self.assertEqual(encode_morse(""), "")
        self.assertEqual(decode_morse(""), "")

    def test_unsupported_character_raises(self):
        with self.assertRaises(ValueError):
            encode_morse("héllo")
        with self.assertRaises(ValueError):
            encode_morse("a~b")

    def test_unknown_code_raises(self):
        with self.assertRaises(ValueError):
            decode_morse("... ..--..-- ...")


if __name__ == "__main__":
    unittest.main()
