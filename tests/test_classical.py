"""Check the textbook vectors, validation and Caesar ranking.
These cases also verify how punctuation and case are handled.
"""
from unittest import TestCase

from crypto import classical
from crypto.errors import InvalidInputError


class ClassicalTests(TestCase):
    def test_T01_caesar_vector(self) -> None:
        encrypted = classical.caesar_encrypt("HELLO", 3)
        self.assertEqual(encrypted, "KHOOR")
        self.assertEqual(classical.caesar_decrypt(encrypted, 3), "HELLO")

    def test_T02_invalid_shift(self) -> None:
        for shift in (0, 26, 3.5, "abc", True):
            with self.subTest(shift=shift), self.assertRaisesRegex(InvalidInputError, "Shift"):
                classical.caesar_encrypt("Hello", shift)

    def test_T03_preserves_case_and_non_letters(self) -> None:
        self.assertEqual(classical.caesar_encrypt("Hi, 5!", 3), "Kl, 5!")
        self.assertEqual(classical.caesar_decrypt("Kl, 5!", 3), "Hi, 5!")

    def test_T04_ranks_correct_caesar_shift(self) -> None:
        sentence = "The students will meet in the library this afternoon to study for the final exam."
        options = classical.caesar_break(classical.caesar_encrypt(sentence, 17))
        self.assertEqual({option[0] for option in options}, set(range(1, 26)))
        self.assertEqual(options[0][:2], (17, sentence))
        self.assertEqual([o[2] for o in options], sorted((o[2] for o in options), reverse=True))

    def test_T05_vigenere_vector(self) -> None:
        encrypted = classical.vigenere_encrypt("ATTACKATDAWN", "LEMON")
        self.assertEqual(encrypted, "LXFOPVEFRNHR")
        self.assertEqual(classical.vigenere_decrypt(encrypted, "LEMON"), "ATTACKATDAWN")
        self.assertEqual(classical.vigenere_encrypt("A-t!", "Bc"), "B-v!")

    def test_T06_invalid_vigenere_key(self) -> None:
        for key in ("", "KEY1", "key word", "é"):
            with self.subTest(key=key), self.assertRaisesRegex(InvalidInputError, "key"):
                classical.vigenere_decrypt("Ciphertext", key)

    def test_rejects_empty_text(self) -> None:
        with self.assertRaisesRegex(InvalidInputError, "Text"):
            classical.caesar_break("")
