"""International Morse code (ITU) encode/decode.

Letters within a word are separated by a single space, words by
``" / "``.  Input is upper-cased before encoding.  Unsupported
characters raise ``ValueError`` instead of being silently dropped,
so a round trip is always exact for supported text.
"""
from __future__ import annotations

MORSE_CODE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".",
    "F": "..-.", "G": "--.", "H": "....", "I": "..", "J": ".---",
    "K": "-.-", "L": ".-..", "M": "--", "N": "-.", "O": "---",
    "P": ".--.", "Q": "--.-", "R": ".-.", "S": "...", "T": "-",
    "U": "..-", "V": "...-", "W": ".--", "X": "-..-", "Y": "-.--",
    "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--",
    "4": "....-", "5": ".....", "6": "-....", "7": "--...",
    "8": "---..", "9": "----.",
    ".": ".-.-.-", ",": "--..--", "?": "..--..", "'": ".----.",
    "!": "-.-.--", "/": "-..-.", "(": "-.--.", ")": "-.--.-",
    "&": ".-...", ":": "---...", ";": "-.-.-.", "=": "-...-",
    "+": ".-.-.", "-": "-....-", "_": "..--.-", '"': ".-..-.",
    "$": "...-..-", "@": ".--.-.",
}

_DECODE = {code: ch for ch, code in MORSE_CODE.items()}
assert len(_DECODE) == len(MORSE_CODE), "morse codes must be unique"

SUPPORTED_CHARACTERS = "".join(sorted(MORSE_CODE))


def encode_morse(text: str) -> str:
    """Encode *text* as Morse: ``SOS`` -> ``... --- ...``."""
    if not isinstance(text, str):
        raise TypeError(f"text must be str, got {type(text).__name__}")
    words = []
    for word in text.upper().split():
        codes = []
        for ch in word:
            try:
                codes.append(MORSE_CODE[ch])
            except KeyError:
                raise ValueError(
                    f"character {ch!r} has no Morse code; "
                    f"supported characters: {SUPPORTED_CHARACTERS}"
                ) from None
        words.append(" ".join(codes))
    return " / ".join(words)


def decode_morse(morse: str) -> str:
    """Decode Morse produced by :func:`encode_morse` back to text."""
    if not isinstance(morse, str):
        raise TypeError(f"morse must be str, got {type(morse).__name__}")
    words = []
    for word in morse.strip().split("/"):
        chars = []
        for code in word.split():
            try:
                chars.append(_DECODE[code])
            except KeyError:
                raise ValueError(f"unknown Morse code {code!r}") from None
        if chars:
            words.append("".join(chars))
    return " ".join(words)
