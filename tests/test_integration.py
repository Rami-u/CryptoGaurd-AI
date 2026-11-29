"""Exercise the fixed demo through the same controller used by the app.
Only the Strong assessment step needs a verified trained password model.
"""
from unittest import TestCase, skipUnless

from ai.model_loader import MODEL_DIR
from ai.password_model import MODEL_NAME
from crypto.errors import DecryptionError
from services import controller

DEMO_TEXT = "Hi Ahmed, my card is 4539 1488 0343 6467 and the portal password: Sunshine123"
DEMO_PASSPHRASE = "Nile-Coffee-Train-92!"


class IntegrationTests(TestCase):
    def test_T27_demo_scan_store_encrypt_and_reject_tampering(self) -> None:
        scan = controller.analyze(DEMO_TEXT)
        self.assertEqual(scan.status, "ok")
        self.assertEqual(scan.data.level, "high")
        self.assertEqual({finding.kind for finding in scan.data.findings}, {"credit_card", "password"})
        recommendation = controller.recommend(scan.data, "store")
        self.assertEqual(recommendation.data.algorithm, "aes-256-gcm")

        weak = controller.assess_password("123456", high_risk=True)
        self.assertEqual((weak.status, weak.data.label), ("warning", "weak"))
        encrypted = controller.encrypt_aes(DEMO_TEXT, DEMO_PASSPHRASE)
        self.assertEqual(encrypted.status, "ok")
        restored = controller.decrypt_aes(encrypted.data, DEMO_PASSPHRASE)
        self.assertEqual((restored.status, restored.data), ("ok", DEMO_TEXT))

        token = encrypted.data
        middle = len(token) // 2
        different = "A" if token[middle] != "A" else "B"
        changed = token[:middle] + different + token[middle + 1:]
        tampered = controller.decrypt_aes(changed, DEMO_PASSPHRASE)
        self.assertEqual((tampered.status, tampered.message, tampered.data), ("error", str(DecryptionError()), None))

    @skipUnless((MODEL_DIR / MODEL_NAME).is_file(), "A trained password model is required")
    def test_T27_demo_strong_password_step(self) -> None:
        result = controller.assess_password(DEMO_PASSPHRASE, high_risk=True)
        self.assertEqual(result.status, "ok", result.message)
        self.assertEqual(result.data.label, "strong")

    def test_T27_demo_sign_and_verify_an_edited_message(self) -> None:
        keys = controller.generate_rsa()
        self.assertEqual(keys.status, "ok")
        private, public = keys.data
        signature = controller.compute_integrity("rsa-pss", "Demo message", private)
        self.assertEqual(signature.status, "ok")
        accepted = controller.verify_integrity("rsa-pss", "Demo message", signature.data, public)
        rejected = controller.verify_integrity("rsa-pss", "Demo messagE", signature.data, public)
        self.assertEqual((accepted.status, accepted.data), ("ok", True))
        self.assertEqual((rejected.status, rejected.data), ("error", False))
