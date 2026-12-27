"""Hollerith-style 80-column punch cards.

Each column holds one character, punched in the classic IBM 029 /
Hollerith code for letters and digits:

- digits ``0``-``9``: a single punch in the matching digit row
  (``0`` punches the 0 row);
- ``A``-``I``: 12-row plus 1-9; ``J``-``R``: 11-row plus 1-9;
  ``S``-``Z``: 0-row plus 2-9;
- space: no punch at all;
- a few punctuation marks follow the 029 layout where it is
  unambiguous (``&`` = 12, ``-`` = 11, ``/`` = 0+1); the rest of the
  supported punctuation uses documented extension combinations (see
  ``_PUNCTUATION`` below) so every supported character round-trips.

Rows are labelled, top to bottom, ``12, 11, 0, 1, 2, ..., 9`` -- the
12 rows of a real card.  Text longer than 80 characters flows onto
further cards.  Column count is preserved exactly (cards are not
padded to 80 columns in the data model), so decoding reproduces the
original text byte for byte, trailing spaces included.
"""
from __future__ import annotations

from dataclasses import dataclass

ROWS = (12, 11, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9)
COLUMNS_PER_CARD = 80

# Punctuation: &, - and / are the classic 029 punches; the remaining
# combinations are CodeFossil extensions chosen to not collide with
# any letter/digit code above.
_PUNCTUATION = {
    "&": (12,),
    "-": (11,),
    "/": (0, 1),
    ".": (12, 3, 8),
    ",": (0, 3, 8),
    ":": (11, 2, 8),
    ";": (11, 5, 8),
    "(": (12, 5, 8),
    ")": (11, 4, 8),
    "+": (12, 6, 8),
    "=": (11, 6, 8),
    "*": (11, 4, 9),
    "'": (12, 5, 9),
    '"': (11, 7, 8),
    "?": (0, 7, 8),
    "!": (11, 2, 9),
    "$": (11, 3, 8),
    "@": (12, 4, 8),
    "#": (12, 3, 9),
    "%": (0, 4, 8),
    "_": (0, 6, 8),
}


def _build_code() -> dict:
    code = {" ": ()}
    for digit in range(10):
        code[str(digit)] = (digit,)
    for i, ch in enumerate("ABCDEFGHI"):        # 12 + 1..9
        code[ch] = (12, i + 1)
    for i, ch in enumerate("JKLMNOPQR"):        # 11 + 1..9
        code[ch] = (11, i + 1)
    for i, ch in enumerate("STUVWXYZ"):         # 0 + 2..9
        code[ch] = (0, i + 2)
    code.update(_PUNCTUATION)
    return code


CODE = _build_code()
_DECODE = {punches: ch for ch, punches in CODE.items()}
assert len(_DECODE) == len(CODE), "punch codes must be unique"

SUPPORTED_CHARACTERS = "".join(sorted(CODE))


@dataclass(frozen=True)
class PunchCard:
    """One card: the text chunk it holds and its punched columns.

    ``columns[i]`` is the tuple of row labels punched for
    ``text[i]`` (empty tuple = blank column = space).
    """

    text: str
    columns: tuple  # tuple[tuple[int, ...], ...]

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "rows": list(ROWS),
            # Row *indices* (0..11) are easier for renderers than labels.
            "columns": [[ROWS.index(r) for r in col] for col in self.columns],
        }


def encode_punchcards(text: str) -> list:
    """Encode *text* (upper-cased) onto 80-column punch cards.

    Raises ``ValueError`` for characters with no punch code; callers
    that must not fail should sanitise first (CodeFossil only ever
    punches hex digits, which are always supported).
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be str, got {type(text).__name__}")
    upper = text.upper()
    columns = []
    for ch in upper:
        try:
            columns.append(CODE[ch])
        except KeyError:
            raise ValueError(
                f"character {ch!r} has no Hollerith punch code; "
                f"supported characters: {SUPPORTED_CHARACTERS}"
            ) from None
    cards = []
    for start in range(0, len(upper), COLUMNS_PER_CARD):
        chunk = upper[start:start + COLUMNS_PER_CARD]
        cards.append(PunchCard(
            text=chunk,
            columns=tuple(columns[start:start + COLUMNS_PER_CARD]),
        ))
    return cards


def decode_punchcards(cards) -> str:
    """Decode cards produced by :func:`encode_punchcards` back to text."""
    chars = []
    for card in cards:
        for column in card.columns:
            key = tuple(sorted(column, key=ROWS.index))
            try:
                chars.append(_DECODE[key])
            except KeyError:
                raise ValueError(
                    f"punch combination {column!r} is not a known "
                    "Hollerith character"
                ) from None
    return "".join(chars)


def render_punchcards(cards) -> str:
    """Render cards as ASCII art: 12 rows, ``●`` = hole, ``·`` = blank."""
    if not cards:
        return "(no punch cards -- empty input)\n"
    blocks = []
    for index, card in enumerate(cards, 1):
        lines = [f"--- card {index}/{len(cards)} "
                 f"({len(card.columns)} of {COLUMNS_PER_CARD} columns) ---",
                 "    " + "".join(
                     str((i + 1) % 10) for i in range(len(card.columns)))]
        for row in ROWS:
            label = f"{row:>2}  " if row >= 10 else f" {row}  "
            lines.append(label + "".join(
                "●" if row in column else "·" for column in card.columns))
        lines.append("    " + card.text)
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"
