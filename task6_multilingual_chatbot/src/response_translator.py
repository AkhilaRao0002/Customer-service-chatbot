from .config import SUPPORTED_LANGUAGES
from .text_normalizer import (
    find_protected_entities,
    protect_entities,
    restore_entities,
)


def translate_response(answer, language, translator):
    """
    Translate a response while preserving important entities.

    translator: callable that accepts a prompt and returns translated text.
    """

    if not answer or language == "en":
        return answer

    language_name = SUPPORTED_LANGUAGES.get(language)

    if not language_name:
        return answer

    entities = find_protected_entities(answer)
    protected_text, placeholders = protect_entities(
        answer,
        entities,
    )




    prompt = f"""
Translate the complete text below into natural, fluent {language_name}.

Requirements:
- Use the native script of {language_name}.
- Translate every sentence. Do not leave ordinary text in English.
- Preserve the full meaning and all information.
- Keep every numbered step and bullet in its original order.
- Preserve all numbers, names, identifiers and citations.
- Copy every ENTITYPLACEHOLDER exactly, without modification.
- Preserve Markdown formatting and paragraph structure.
- Do not add, explain, summarize or omit anything.
- Return only the translation.

Text:
{protected_text}
"""




    try:
        print("TRANSLATOR INVOCATION - Language:", language)
        translated = translator(prompt)
        print("TRANSLATION DEBUG - Translator called")

        if not isinstance(translated, str) or not translated.strip():
            return answer

        missing_placeholders = [
            placeholder
            for placeholder in placeholders
            if placeholder not in translated
        ]

        print("TRANSLATION DEBUG - Language:", language)
        print("TRANSLATION DEBUG - Protected entities:", len(placeholders))
        print("TRANSLATION DEBUG - Missing placeholders:", missing_placeholders)
        print("TRANSLATION DEBUG - Translation returned:", translated[:500])

        if missing_placeholders:
            print("TRANSLATION DEBUG - Falling back to original English answer")
            return answer

        return restore_entities(
            translated.strip(),
            placeholders,
        )

    except Exception as e:
        print("TRANSLATION ERROR:", repr(e))
        return answer