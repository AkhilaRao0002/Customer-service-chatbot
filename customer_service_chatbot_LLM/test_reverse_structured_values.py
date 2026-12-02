import os
import sys
from pathlib import Path

import ctranslate2
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator as T

dll = os.add_dll_directory(
    r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.0\bin"
)

p = Path("models/indictrans2/it2-indic-en/tokenizer")
sys.path.insert(0, str(p))

from tokenization_indictrans import IndicTransTokenizer

tok = IndicTransTokenizer.__new__(IndicTransTokenizer)
tok.__dict__["_special_tokens_map"] = {}
tok.__init__(
    src_vocab_fp=str(p / "dict.SRC.json"),
    tgt_vocab_fp=str(p / "dict.TGT.json"),
    src_spm_fp=str(p / "model.SRC"),
    tgt_spm_fp=str(p / "model.TGT"),
)

tests = [
    (
        "Hindi", "hin_Deva", "hi",
        "कृपया ORD-12345 की स्थिति जाँचें और support@example.com पर संपर्क करें।"
    ),
    (
        "Kannada", "kan_Knda", "kn",
        "ದಯವಿಟ್ಟು ORD-12345 ಸ್ಥಿತಿಯನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತು support@example.com ಗೆ ಸಂಪರ್ಕಿಸಿ."
    ),
    (
        "Telugu", "tel_Telu", "te",
        "దయచేసి ORD-12345 స్థితిని తనిఖీ చేయండి మరియు support@example.com ను సంప్రదించండి."
    ),
    (
        "Sanskrit", "san_Deva", "sa",
        "कृपया ORD-12345 स्थितिं पश्यतु तथा support@example.com सम्पर्कं करोतु।"
    ),
]

sources = []

for name, tag, script, sentence in tests:
    normalized = (
        sentence if script in ("hi", "sa")
        else T.transliterate(sentence, script, "hi")
    )
    encoded = tok(
        f"{tag} eng_Latn {normalized}",
        add_special_tokens=True,
    )
    sources.append(tok.convert_ids_to_tokens(encoded["input_ids"]))
    print(f"{name} input: {normalized}")

translator = ctranslate2.Translator(
    "models/indictrans2/it2-indic-en",
    device="cuda",
    device_index=0,
    compute_type="int8_float16",
)

results = translator.translate_batch(
    sources,
    beam_size=1,
    max_decoding_length=160,
)

tok._switch_to_target_mode()

print("\n--- REVERSE STRUCTURED VALUE RESULTS ---")

for (name, _, _, sentence), result in zip(tests, results):
    output = tok.convert_tokens_to_string(result.hypotheses[0]).strip()

    print(f"\n{name}:")
    print(output)
    print("Order ID preserved:", "ORD-12345" in output)
    print("Email preserved:", "support@example.com" in output)
