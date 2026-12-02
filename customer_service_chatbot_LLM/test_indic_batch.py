import os
import sys
import time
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
    ("Hindi", "hin_Deva", "hi", "कृपया अपने LearnSphere खाते में साइन इन करें।"),
    ("Kannada", "kan_Knda", "kn", "ದಯವಿಟ್ಟು ನಿಮ್ಮ LearnSphere ಖಾತೆಗೆ ಸೈನ್ ಇನ್ ಮಾಡಿ."),
    ("Telugu", "tel_Telu", "te", "దయచేసి మీ LearnSphere ఖాతాలో సైన్ ఇన్ చేయండి."),
    ("Sanskrit", "san_Deva", "sa", "कृपया स्वस्य LearnSphere खाते प्रवेशं कुर्वन्तु।"),
]

sources = []
for name, lang_tag, script, sentence in tests:
    normalized = sentence if script in ("hi", "sa") else T.transliterate(sentence, script, "hi")
    encoded = tok(f"{lang_tag} eng_Latn {normalized}", add_special_tokens=True)
    sources.append(tok.convert_ids_to_tokens(encoded["input_ids"]))
    print(f"{name} normalized: {normalized}")

print("\nLoading reverse model on GPU...")
translator = ctranslate2.Translator(
    "models/indictrans2/it2-indic-en",
    device="cuda",
    device_index=0,
    compute_type="int8_float16",
)

start = time.time()
results = translator.translate_batch(
    sources, beam_size=1, max_decoding_length=128
)

tok._switch_to_target_mode()

print("\n--- TRANSLATION RESULTS ---")
for (name, _, _, _), result in zip(tests, results):
    print(f"{name} -> English: {tok.convert_tokens_to_string(result.hypotheses[0])}")

print(f"\nTotal batch inference: {time.time() - start:.2f} seconds")
print("GPU:", translator.device, "| Compute:", translator.compute_type)
