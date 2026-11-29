"""Test password lookup and the feature shared by training and inference.
Use public examples so tests never depend on personal credentials.
"""
from unittest import TestCase

from ai.password_features import characteristics, is_common_password


class PasswordFeatureTests(TestCase):
    def test_T25_common_lookup_and_numeric_feature(self) -> None:
        variants = ("P@ssw0rd!", "Passw0rd123", "Letmein!!", "Secre7!!!", "1234567890")
        for value in variants:
            with self.subTest(length=len(value)):
                self.assertTrue(is_common_password(value))
        self.assertFalse(is_common_password("386942808461"))
        self.assertFalse(is_common_password("Nile-Coffee-Train-92!"))
        features = characteristics([variants[0], "Nile-Coffee-Train-92!"])
        # The common-password flag sits before the repeat and sequence flags.
        self.assertEqual([row[-3] for row in features], [1, 0])
