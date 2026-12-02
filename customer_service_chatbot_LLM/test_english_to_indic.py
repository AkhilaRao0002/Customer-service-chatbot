import os
import sys
import time
from pathlib import Path

import ctranslate2
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator as T

dll = os.add_dll_directory(
    r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.0\bin"
)

p = Path("models/indictrans2/it2-en-indic/tokenizer")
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

sentence = "Please sign in to your LearnSphere account."

tests = [
    ("Hindi", "hin_Deva", "hi"),
    ("Kannada", "kan_Knda", "kn"),
    ("Telugu", "tel_Telu", "te"),
    ("Sanskrit", "san_Deva", "sa"),
]

sources = []
for name, lang_tag, script in tests:
    encoded = tok(
        f"eng_Latn {lang_tag} {sentence}",
        add_special_tokens=True,
    )
    sources.append(tok.convert_ids_to_tokens(encoded["input_ids"]))

print("Loading English-to-Indic model on GPU...")
translator = ctranslate2.Translator(
    "models/indictrans2/it2-en-indic",
    device="cuda",
    device_index=0,
    compute_type="int8_float16",
)

start = time.time()
results = translator.translate_batch(
    sources,
    beam_size=1,
    max_decoding_length=128,
)

tok._switch_to_target_mode()

print("\n--- TRANSLATION RESULTS ---")
for (name, _, script), result in zip(tests, results):
    raw = tok.convert_tokens_to_string(result.hypotheses[0]).strip()

    if script in ("kn", "te"):
        converted = T.transliterate(raw, "hi", script)
    else:
        converted = raw

    print(f"\n{name} raw:       {raw}")
    print(f"{name} converted: {converted}")

print(f"\nTotal batch inference: {time.time() - start:.2f} seconds")
print("GPU:", translator.device, "| Compute:", translator.compute_type)
