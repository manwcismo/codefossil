"""Excavate a program through the strata of computing history.

The layers, youngest first:

    source (modern language) -> C -> B -> x86-64 assembly
    -> machine code (hex) -> punch cards -> Morse telegraph code

The C / B / assembly / machine-code layers are generated from the
same intermediate representation by the vendored LangBridge core
(same author, MIT; see ``codefossil/_langbridge/__init__.py``) --
each layer is generated from the parsed program rather than by
re-parsing the previous layer's text, which keeps every layer as
faithful as the teaching-code subset allows.

The punch-card and Morse layers encode the machine code's hex text
(uppercase, no separators): hex digits and A-F all have classic
Hollerith punches and Morse codes, so both layers decode back to
exactly the same hex string.

A layer that fails to convert carries an ``error`` message instead
of raising, so the remaining layers still display.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ._langbridge import ConversionError, convert, normalize_language
from ._langbridge.asm import parse_hex_dump
from .morse import encode_morse
from .punchcard import encode_punchcards, render_punchcards

# (layer id, Chinese title, English title, era label)
LAYER_DEFS = (
    ("source", "现代语言（源代码）", "Modern language (source)", "today"),
    ("c", "C 语言", "C", "1972"),
    ("b", "B 语言（C 的前身）", "B (C's predecessor)", "1969"),
    ("asm", "x86-64 汇编", "x86-64 assembly", "1978 / 2003"),
    ("machine", "机器码", "Machine code", "raw bytes"),
    ("punchcard", "打孔卡片", "Punch cards (Hollerith)", "1890 / 1928"),
    ("morse", "电报码（摩尔斯）", "Telegraph code (Morse)", "1844"),
)
LAYER_IDS = tuple(d[0] for d in LAYER_DEFS)

LAYER_ALIASES = {
    "modern": "source", "src": "source",
    "assembly": "asm", "nasm": "asm", "x86-64": "asm",
    "binary": "machine", "hex": "machine", "machine-code": "machine",
    "punch": "punchcard", "card": "punchcard", "cards": "punchcard",
    "hollerith": "punchcard",
    "telegraph": "morse",
}

# LangBridge's binary warning mentions its own CLI's .bin behaviour;
# replace it with a CodeFossil-appropriate note.
_LB_BINARY_WARNING = (
    "binary target is raw x86-64 machine code (not an ELF "
    "executable), shown here as a hex dump; the CLI writes raw "
    "bytes when the output file ends in .bin")
_MACHINE_NOTE = ("raw x86-64 machine-code bytes (not an ELF executable), "
                 "shown as a hex dump")


def normalize_layer(name: str) -> str:
    key = name.strip().lower()
    key = LAYER_ALIASES.get(key, key)
    if key not in LAYER_IDS:
        raise ValueError(
            f"unknown layer {name!r}; choose from {', '.join(LAYER_IDS)}")
    return key


@dataclass
class Layer:
    id: str
    title_zh: str
    title_en: str
    era: str
    content: str = ""
    warnings: list = field(default_factory=list)
    error: str | None = None
    data: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.error is None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title_zh": self.title_zh,
            "title_en": self.title_en,
            "era": self.era,
            "content": self.content,
            "warnings": list(self.warnings),
            "error": self.error,
            "data": self.data,
        }


@dataclass
class FossilResult:
    source_language: str
    layers: list  # list[Layer], youngest first

    def layer(self, layer_id: str) -> Layer:
        layer_id = normalize_layer(layer_id)
        for layer in self.layers:
            if layer.id == layer_id:
                return layer
        raise KeyError(layer_id)  # pragma: no cover - ids are fixed

    @property
    def converted_ok(self) -> bool:
        """True when at least one generated layer succeeded."""
        return any(layer.ok for layer in self.layers[1:])

    def to_dict(self) -> dict:
        return {
            "source_language": self.source_language,
            "layers": [layer.to_dict() for layer in self.layers],
        }


def _blank_layers() -> dict:
    return {d[0]: Layer(id=d[0], title_zh=d[1], title_en=d[2], era=d[3])
            for d in LAYER_DEFS}


def excavate(source: str, source_language: str = "python") -> FossilResult:
    """Dig *source* down through every layer.  Never raises for bad
    code -- failed layers carry ``error`` -- but raises
    ``ConversionError`` for an unknown *source_language*."""
    if not isinstance(source, str):
        raise ConversionError(
            f"source code must be str, got {type(source).__name__}")
    src_lang = normalize_language(source_language)
    layers = _blank_layers()
    layers["source"].content = source
    layers["source"].data = {"language": src_lang}

    if not source.strip():
        for layer_id in LAYER_IDS[1:]:
            layers[layer_id].error = "input is empty; nothing to excavate"
        return FossilResult(src_lang, [layers[i] for i in LAYER_IDS])

    hex_text = None
    for layer_id, target in (("c", "c"), ("b", "b"),
                             ("asm", "asm"), ("machine", "binary")):
        layer = layers[layer_id]
        try:
            result = convert(source, src_lang, target)
        except ConversionError as exc:
            layer.error = str(exc)
            continue
        except Exception as exc:  # a converter bug must not crash the dig
            layer.error = f"{type(exc).__name__}: {exc}"
            continue
        layer.content = result.code
        layer.warnings = [
            _MACHINE_NOTE if w == _LB_BINARY_WARNING else w
            for w in result.warnings
        ]
        if layer_id == "machine":
            raw = parse_hex_dump(result.code)
            hex_text = raw.hex().upper()
            layer.data = {"hex": hex_text, "byte_count": len(raw)}

    if hex_text is None:
        reason = layers["machine"].error or "machine code unavailable"
        for layer_id in ("punchcard", "morse"):
            layers[layer_id].error = (
                f"cannot encode: the machine-code layer failed ({reason})")
    else:
        punch = layers["punchcard"]
        try:
            cards = encode_punchcards(hex_text)
            punch.content = render_punchcards(cards)
            punch.data = {
                "hex": hex_text,
                "card_count": len(cards),
                "cards": [card.to_dict() for card in cards],
            }
            punch.warnings.append(
                f"{len(hex_text)} hex characters punched on "
                f"{len(cards)} card(s), 80 columns each")
        except ValueError as exc:  # pragma: no cover - hex always punches
            punch.error = str(exc)

        morse = layers["morse"]
        try:
            morse.content = encode_morse(hex_text) + "\n"
            morse.data = {"hex": hex_text}
            morse.warnings.append(
                f"Morse for the same {len(hex_text)} hex characters; "
                "letters separated by spaces")
        except ValueError as exc:  # pragma: no cover - hex always encodes
            morse.error = str(exc)

    return FossilResult(src_lang, [layers[i] for i in LAYER_IDS])


# Friendly alias.
build_layers = excavate
