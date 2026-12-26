"""Vendored copy of LangBridge's conversion core.

LangBridge (https://github.com/manwcismo/langbridge) is by the same
author, manwcismo, and MIT licensed.  Its parser/generator modules
are copied here unchanged apart from a provenance header, so
CodeFossil stays self-contained with zero runtime dependencies.
Only the conversion core is vendored -- not LangBridge's CLI or
web UI.
"""

from .converter import LANGUAGES, convert, detect_language, normalize_language
from .ir import ConversionError, ConversionResult

__all__ = ["LANGUAGES", "convert", "detect_language", "normalize_language",
           "ConversionError", "ConversionResult"]
