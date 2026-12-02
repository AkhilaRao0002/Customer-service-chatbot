import os
import sys
from pathlib import Path
from functools import lru_cache

import ctranslate2
from indicnlp.transliterate.unicode_transliterate import (
    UnicodeIndicTransliterator,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent

if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

MODEL_ROOT = PROJECT_ROOT / "models" / "indictrans2"

CUDA_BIN = Path(
    r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.0\bin"
)

LANGUAGE_TAGS = {
    "hi": "hin_Deva",
    "kn": "kan_Knda",
    "te": "tel_Telu",
    "sa": "san_Deva",
}

SUPPORTED_LANGUAGES = ("en", *LANGUAGE_TAGS)

SCRIPT_CODES = {
    "kn": "kn",
    "te": "te",
}

_DLL_DIRECTORY = None


def _register_cuda_dlls():
    global _DLL_DIRECTORY

    if _DLL_DIRECTORY is None:
        if not CUDA_BIN.is_dir():
            raise FileNotFoundError(
                f"CUDA DLL directory not found: {CUDA_BIN}"
            )

        _DLL_DIRECTORY = os.add_dll_directory(str(CUDA_BIN))


@lru_cache(maxsize=2)
def _load_translator(direction):
    """
    Load one IndicTrans2 model and tokenizer on first use.
    The cached objects are reused for subsequent translations.
    """

    if direction not in {"en-indic", "indic-en"}:
        raise ValueError("Unsupported translation direction.")

    _register_cuda_dlls()

    model_dir = MODEL_ROOT / (
        "it2-en-indic" if direction == "en-indic"
        else "it2-indic-en"
    )

    tokenizer_dir = model_dir / "tokenizer"

    if not model_dir.is_dir() or not tokenizer_dir.is_dir():
        raise FileNotFoundError(
            f"IndicTrans2 model files not found: {model_dir}"
        )

    tokenizer_path = str(tokenizer_dir)

    if tokenizer_path not in sys.path:
        sys.path.insert(0, tokenizer_path)

    from tokenization_indictrans import IndicTransTokenizer

    tokenizer = IndicTransTokenizer.__new__(
        IndicTransTokenizer
    )
    tokenizer.__dict__["_special_tokens_map"] = {}

    tokenizer.__init__(
        src_vocab_fp=str(tokenizer_dir / "dict.SRC.json"),
        tgt_vocab_fp=str(tokenizer_dir / "dict.TGT.json"),
        src_spm_fp=str(tokenizer_dir / "model.SRC"),
        tgt_spm_fp=str(tokenizer_dir / "model.TGT"),
    )

    translator = ctranslate2.Translator(
        str(model_dir),
        device="cpu",
        compute_type="int8",
    )

    return tokenizer, translator


def _translate_batch(texts, language_tags, direction):
    if not texts:
        return []

    tokenizer, translator = _load_translator(direction)

    if len(texts) != len(language_tags):
        raise ValueError(
            "Text and language-tag counts must match."
        )

    if direction == "en-indic":
        tokenizer._switch_to_input_mode()
        inputs = [
            f"eng_Latn {tag} {text}"
            for text, tag in zip(texts, language_tags)
        ]
    else:
        tokenizer._switch_to_input_mode()
        inputs = [
            f"{tag} eng_Latn {text}"
            for text, tag in zip(texts, language_tags)
        ]

    sources = []

    for item in inputs:
        encoded = tokenizer(
            item,
            add_special_tokens=True,
        )
        sources.append(
            tokenizer.convert_ids_to_tokens(
                encoded["input_ids"]
            )
        )

    results = translator.translate_batch(
        sources,
        beam_size=1,
        max_decoding_length=256,
    )

    tokenizer._switch_to_target_mode()

    outputs = [
        tokenizer.convert_tokens_to_string(
            result.hypotheses[0]
        ).strip()
        for result in results
    ]

    if direction == "en-indic":
        return outputs

    return outputs


def _validate_language(language):
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(
            f"Unsupported language: {language!r}. "
            f"Supported languages: {SUPPORTED_LANGUAGES}"
        )


def translate_from_english(
    text,
    language,
    additional_entities=None,
):
    """
    Translate English text into Hindi, Kannada, Telugu or Sanskrit.

    Until semantic-surrogate restoration is fully validated, text
    containing protected entities is returned unchanged.
    """

    if not isinstance(text, str):
        raise TypeError("Text must be a string.")

    _validate_language(language)

    if not text.strip() or language == "en":
        return text

    from task6_multilingual_chatbot.src.text_normalizer import (
        find_protected_entities,
    )

    protected = find_protected_entities(
        text,
        additional_entities=additional_entities,
    )

    # Do not risk transliterating IDs, contact details, URLs or names.
    if protected:
        return text

    tag = LANGUAGE_TAGS[language]
    translated = _translate_batch(
        [text],
        [tag],
        "en-indic",
    )[0]

    if not translated:
        return text

    if language in SCRIPT_CODES:
        translated = UnicodeIndicTransliterator.transliterate(
            translated,
            "hi",
            SCRIPT_CODES[language],
        )

    return translated


def translate_to_english(
    text,
    language,
    additional_entities=None,
):
    """
    Translate Hindi, Kannada, Telugu or Sanskrit text into English.

    Structured entities are checked after translation. If any
    protected value is changed or lost, the original is returned.
    """

    if not isinstance(text, str):
        raise TypeError("Text must be a string.")

    _validate_language(language)

    if not text.strip() or language == "en":
        return text

    from task6_multilingual_chatbot.src.text_normalizer import (
        find_protected_entities,
    )

    protected = find_protected_entities(
        text,
        additional_entities=additional_entities,
    )

    source_text = text

    if language in SCRIPT_CODES:
        source_text = UnicodeIndicTransliterator.transliterate(
            text,
            SCRIPT_CODES[language],
            "hi",
        )

    tag = LANGUAGE_TAGS[language]

    translated = _translate_batch(
        [source_text],
        [tag],
        "indic-en",
    )[0]

    if not translated:
        return text

    # Verify every protected value is still present exactly.
    if any(entity not in translated for entity in protected):
        return text

    return translated
