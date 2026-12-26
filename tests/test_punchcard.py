import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codefossil.punchcard import (COLUMNS_PER_CARD, ROWS, PunchCard,
                                  decode_punchcards, encode_punchcards,
                                  render_punchcards)


class TestPunchCardCode(unittest.TestCase):
    def test_classic_hollerith_punches(self):
        # Spot-check the historical IBM 029 / Hollerith code.
        cases = {
            "0": (0,), "5": (5,), "9": (9,),
            "A": (12, 1), "I": (12, 9),
            "J": (11, 1), "R": (11, 9),
            "S": (0, 2), "Z": (0, 9),
            " ": (), "&": (12,), "-": (11,), "/": (0, 1),
        }
        for ch, punches in cases.items():
            cards = encode_punchcards(ch)
            self.assertEqual(cards[0].columns, (punches,), ch)

    def test_rows_are_the_twelve_card_rows(self):
        self.assertEqual(ROWS, (12, 11, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9))
        self.assertEqual(COLUMNS_PER_CARD, 80)

    def test_round_trip(self):
        for text in ["HELLO WORLD", "0123456789ABCDEF",
                     "SOS 123 &-/.,:;()+=*'\"?!$@#%_",
                     "THE QUICK BROWN FOX 0123456789"]:
            self.assertEqual(decode_punchcards(encode_punchcards(text)), text)

    def test_round_trip_lowercase_is_uppercased(self):
        self.assertEqual(
            decode_punchcards(encode_punchcards("hello")), "HELLO")

    def test_round_trip_trailing_space_preserved(self):
        self.assertEqual(
            decode_punchcards(encode_punchcards("AB  ")), "AB  ")

    def test_eighty_columns_per_card(self):
        cards = encode_punchcards("A" * 161)
        self.assertEqual([len(c.columns) for c in cards], [80, 80, 1])
        self.assertEqual(decode_punchcards(cards), "A" * 161)
        self.assertEqual(len(encode_punchcards("A" * 80)), 1)

    def test_empty_input(self):
        self.assertEqual(encode_punchcards(""), [])
        self.assertEqual(decode_punchcards([]), "")

    def test_unsupported_character_raises(self):
        with self.assertRaises(ValueError):
            encode_punchcards("héllo")
        with self.assertRaises(ValueError):
            encode_punchcards("a~b")

    def test_unknown_punch_combination_raises(self):
        bad = PunchCard(text="?", columns=((12, 11, 9),))
        with self.assertRaises(ValueError):
            decode_punchcards([bad])

    def test_to_dict_uses_row_indices(self):
        card = encode_punchcards("A0")[0]
        data = card.to_dict()
        self.assertEqual(data["rows"], list(ROWS))
        self.assertEqual(data["text"], "A0")
        # A = rows 12 and 1 -> indices 0 and 3; 0 = row 0 -> index 2.
        self.assertEqual(data["columns"], [[0, 3], [2]])

    def test_render_ascii_art(self):
        art = render_punchcards(encode_punchcards("SOS"))
        self.assertIn("card 1/1", art)
        self.assertIn("●", art)
        self.assertIn("SOS", art)
        for row in ROWS:
            self.assertIn(f"{row:>2}  " if row >= 10 else f" {row}  ", art)
        self.assertIn("no punch cards", render_punchcards([]))


if __name__ == "__main__":
    unittest.main()
