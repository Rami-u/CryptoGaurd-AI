"""Verify the textbook RSA arithmetic and its tiny-number inputs.
The example stays separate from the PEM and OAEP workflows.
"""
from unittest import TestCase

from crypto.errors import InvalidInputError
from crypto.toy_rsa import explain


class ToyRsaTests(TestCase):
    def test_textbook_steps(self) -> None:
        steps = explain()
        self.assertIn("insecure", steps[0])
        for fragment in ("p = 61, q = 53", "= 3233", "= 3120", "e = 17", "= 2753", "= 2790", "= 65"):
            self.assertTrue(any(fragment in step for step in steps), fragment)

    def test_invalid_prime_and_exponent(self) -> None:
        with self.assertRaisesRegex(InvalidInputError, "prime"):
            explain(p=60)
        with self.assertRaisesRegex(InvalidInputError, "coprime"):
            explain(e=12)
