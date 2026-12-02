import os
import sys
from pathlib import Path

import ctranslate2
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator

dll = os.add_dll_directory(
    r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.0\bin"
)

model_path = Path("models/indictrans2/it2-en-indic")
tokenizer_path = model_path / "tokenizer"
sys.path.insert(0, str(tokenizer_path))

from tokenization_indictrans import IndicTransTokenizer

tok = IndicTransTokenizer.__new__(IndicTransTokenizer)
tok.__dict__["_special_tokens_map"] = {}
tok.__init__(
    src_vocab_fp=str(tokenizer_path / "dict.SRC.json"),
    tgt_vocab_fp=str(tokenizer_path / "dict.TGT.json"),
    src_spm_fp=str(tokenizer_path / "model.SRC"),
    tgt_spm_fp=str(tokenizer_path / "model.TGT"),
)

placeholder = "ENTITYPLACEHOLDER0TOKEN"
sentence = f"Please sign in to your {placeholder} account."

targets = [
    ("Hindi", "hin_Deva", "hi"),
    ("Kannada", "kan_Knda", "kn"),
    ("Telugu", "tel_Telu", "te"),
    ("Sanskrit", "san_Deva", "sa"),
]

sources = []
for name, target_tag, _ in targets:
    encoded = tok(
        f"eng_Latn {target_tag} {sentence}",
        add_special_tokens=True,
    )
    sources.append(tok.convert_ids_to_tokens(encoded["input_ids"]))

translator = ctranslate2.Translator(
    str(model_path),
    device="cuda",
    device_index=0,
    compute_type="int8_float16",
)

results = translator.translate_batch(
    sources,
    beam_size=1,
    max_decoding_length=128,
)

tok._switch_to_target_mode()

print("\n--- PLACEHOLDER PRESERVATION RESULTS ---")
for (name, _, _), result in zip(targets, results):
    output = tok.convert_tokens_to_string(result.hypotheses[0])
    preserved = placeholder in output

    print(f"\n{name}:")
    print("Output:", output)
    print("Placeholder preserved:", preserved)

print("\n--- TEST COMPLETE ---")
