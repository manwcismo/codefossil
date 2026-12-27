"""Command-line interface: ``python -m codefossil file.c [--layer morse]``."""
from __future__ import annotations

import argparse
import json
import re
import sys

from . import __version__
from ._langbridge import LANGUAGES, detect_language
from ._langbridge import ConversionError
from .fossil import LAYER_ALIASES, LAYER_IDS, excavate, normalize_layer

_SOURCE_CHOICES = [*LANGUAGES, "py", "js", "c++", "c#", "assembly", "bin"]
_LAYER_CHOICES = [*LAYER_IDS, *sorted(LAYER_ALIASES)]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codefossil",
        description="Excavate code through the strata of computing "
                    "history: modern language -> C -> B -> x86-64 "
                    "assembly -> machine code -> punch cards -> "
                    "Morse telegraph code.")
    parser.add_argument("input", nargs="?", default="-",
                        help="input file, or - for stdin (default)")
    parser.add_argument("--from", dest="source", choices=_SOURCE_CHOICES,
                        help="source language (default: detect from "
                             "the file extension)")
    parser.add_argument("--layer", choices=_LAYER_CHOICES,
                        help="print only this layer "
                             f"({', '.join(LAYER_IDS)})")
    parser.add_argument("--json", action="store_true",
                        help="output all layers as JSON")
    parser.add_argument("-o", "--output", default="-",
                        help="output file, or - for stdout (default)")
    parser.add_argument("--version", action="version",
                        version=f"codefossil {__version__}")
    return parser


def _render_all(result) -> str:
    blocks = []
    for layer in result.layers:
        head = f"=== [{layer.era}] {layer.title_zh} / {layer.title_en} ==="
        lines = [head]
        for warning in layer.warnings:
            lines.append(f"warning: {warning}")
        if layer.error:
            lines.append(f"⚠ this layer could not be excavated: {layer.error}")
        else:
            lines.append(layer.content.rstrip("\n"))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"


def _binary_source_text(raw: bytes) -> str:
    """Raw machine-code bytes, or a hex-dump text file, as hex text."""
    try:
        text = raw.decode("ascii").strip()
    except UnicodeDecodeError:
        text = ""
    if text and re.fullmatch(r"[0-9a-fA-F\s]+", text):
        return text  # hex text file, not raw bytes
    return raw.hex()


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.json and args.layer:
        parser.error("--json and --layer cannot be used together")

    if args.input == "-":
        source_lang = args.source
        if not source_lang:
            parser.error("--from is required when reading from stdin")
        if source_lang in ("binary", "bin"):
            buffer = getattr(sys.stdin, "buffer", None)
            raw = buffer.read() if buffer is not None \
                else sys.stdin.read().encode("utf-8")
            source = _binary_source_text(raw)
        else:
            try:
                source = sys.stdin.read()
            except UnicodeDecodeError:
                print("error: stdin is not valid UTF-8 text",
                      file=sys.stderr)
                return 2
    else:
        try:
            if args.input.lower().endswith((".bin", ".hex")) or \
                    args.source in ("binary", "bin"):
                with open(args.input, "rb") as fh:
                    source = _binary_source_text(fh.read())
            else:
                with open(args.input, encoding="utf-8") as fh:
                    source = fh.read()
        except UnicodeDecodeError:
            print(f"error: {args.input} is not UTF-8 text; pass "
                  "--from binary for raw machine code",
                  file=sys.stderr)
            return 2
        except OSError as exc:
            print(f"error: cannot read {args.input}: {exc.strerror}",
                  file=sys.stderr)
            return 2
        source_lang = args.source or detect_language(args.input)
        if not source_lang:
            parser.error(f"cannot detect language of {args.input}; "
                         "pass --from")

    try:
        result = excavate(source, source_lang)
    except ConversionError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        text = json.dumps(result.to_dict(), ensure_ascii=False, indent=2) + "\n"
        exit_code = 0 if result.converted_ok else 1
    elif args.layer:
        layer = result.layer(normalize_layer(args.layer))
        for warning in layer.warnings:
            print(f"warning: {warning}", file=sys.stderr)
        if layer.error:
            print(f"warning: layer {layer.id} could not be excavated: "
                  f"{layer.error}", file=sys.stderr)
            text = ""
            exit_code = 1
        else:
            text = layer.content
            if text and not text.endswith("\n"):
                text += "\n"
            exit_code = 0
    else:
        text = _render_all(result)
        exit_code = 0 if result.converted_ok else 1

    if args.output == "-":
        sys.stdout.write(text)
    else:
        try:
            with open(args.output, "w", encoding="utf-8") as fh:
                fh.write(text)
        except OSError as exc:
            print(f"error: cannot write {args.output}: {exc.strerror}",
                  file=sys.stderr)
            return 2
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
