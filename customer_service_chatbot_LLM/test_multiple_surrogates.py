import os
import sys
from pathlib import Path

import ctranslate2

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

model = ctranslate2.Translator(
    str(model_path),
    device="cuda",
    device_index=0,
    compute_type="int8_float16",
)

sentence = (
    "Please sign in to your platform account, "
    "visit the website, and include your reference number "
    "when contacting support at the email address."
)

targets = [
    ("Hindi", "hin_Deva"),
    ("Kannada", "kan_Knda"),
    ("Telugu", "tel_Telu"),
    ("Sanskrit", "san_Deva"),
]

sources = []
for _, tag in targets:
    encoded = tok(
        f"eng_Latn {tag} {sentence}",
        add_special_tokens=True,
    )
    sources.append(tok.convert_ids_to_tokens(encoded["input_ids"]))

results = model.translate_batch(
    sources,
    beam_size=1,
    max_decoding_length=180,
)

tok._switch_to_target_mode()

print("\n--- MULTIPLE SURROGATE TRANSLATION RESULTS ---")
for (name, _), result in zip(targets, results):
    print(f"\n{name}:")
    print(tok.convert_tokens_to_string(result.hypotheses[0]))
