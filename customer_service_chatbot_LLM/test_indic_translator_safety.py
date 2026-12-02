import unittest
from unittest.mock import patch

from src import indic_translator


class TestIndicTranslatorSafety(unittest.TestCase):

    def test_english_passthrough(self):
        with patch.object(indic_translator, "_translate_batch") as mock:
            self.assertEqual(
                indic_translator.translate_from_english("Hello", "en"),
                "Hello",
            )
            mock.assert_not_called()

    def test_empty_text_passthrough(self):
        with patch.object(indic_translator, "_translate_batch") as mock:
            self.assertEqual(
                indic_translator.translate_from_english("  ", "hi"),
                "  ",
            )
            mock.assert_not_called()

    def test_invalid_language_rejected(self):
        with self.assertRaises(ValueError):
            indic_translator.translate_from_english("Hello", "fr")

    def test_non_string_rejected(self):
        with self.assertRaises(TypeError):
            indic_translator.translate_from_english(123, "hi")

    def test_forward_protected_text_is_not_translated(self):
        text = "Contact support@example.com for help."

        with patch.object(indic_translator, "_translate_batch") as mock:
            result = indic_translator.translate_from_english(text, "hi")

        self.assertEqual(result, text)
        mock.assert_not_called()

    def test_reverse_preserves_protected_values(self):
        original = "ORD-12345 support@example.com"
        translated = "Please check ORD-12345 and contact support@example.com."

        with patch.object(
            indic_translator,
            "_translate_batch",
            return_value=[translated],
        ):
            result = indic_translator.translate_to_english(
                original,
                "hi",
            )

        self.assertEqual(result, translated)

    def test_reverse_falls_back_when_protected_value_is_lost(self):
        original = "कृपया ORD-12345 की स्थिति जाँचें।"

        with patch.object(
            indic_translator,
            "_translate_batch",
            return_value=["Please check the status."],
        ):
            result = indic_translator.translate_to_english(
                original,
                "hi",
            )

        self.assertEqual(result, original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
