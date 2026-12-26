"""CodeFossil （代码化石） -- excavate code through computing history.

Modern language -> C -> B -> x86-64 assembly -> machine code ->
Hollerith punch cards -> Morse telegraph code.  Zero runtime
dependencies; the language conversion core is vendored from
LangBridge by the same author (manwcismo, MIT).
"""

from ._langbridge import LANGUAGES, detect_language
from .fossil import (LAYER_IDS, FossilResult, Layer, build_layers,
                     excavate, normalize_layer)
from .morse import decode_morse, encode_morse
from .punchcard import (PunchCard, decode_punchcards, encode_punchcards,
                        render_punchcards)

__version__ = "0.1.0"
__all__ = [
    "LANGUAGES", "detect_language",
    "LAYER_IDS", "FossilResult", "Layer", "build_layers", "excavate",
    "normalize_layer",
    "decode_morse", "encode_morse",
    "PunchCard", "decode_punchcards", "encode_punchcards",
    "render_punchcards",
    "__version__",
]
