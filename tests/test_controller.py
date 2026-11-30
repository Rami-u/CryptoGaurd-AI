"""Check the controller with no GUI or model dependency.
Failures become safe status messages and files obey the app limit.
"""
from pathlib import Path
from tempfile import NamedTemporaryFile
from unittest import TestCase
from unittest.mock import call, patch

from ai import detector, password_model
from ai.model_loader import ModelUnavailableError
from services import controller


class ControllerTests(TestCase):
    def test_invalid_input_and_key_have_simple_messages(self) -> None:
        shift = controller.transform_classical("Hello", "Caesar", "letter")
        key = controller.encrypt_rsa("Hello", "bad test PEM")
        self.assertEqual((shift.status, shift.message), ("error", "Shift must be a number from 1 to 25"))
        self.assertEqual((key.status, key.message), ("error", "Invalid key"))

    def test_unexpected_error_cannot_show_input_or_traceback(self) -> None:
        with patch("services.controller.aes.encrypt_text", side_effect=RuntimeError("test-only private value")):
            result = controller.encrypt_aes("test message", "test-only password")
        self.assertEqual(result.status, "error")
        self.assertIsNone(result.data)
        self.assertNotIn("test-only", result.message)
        self.assertNotIn("Traceback", result.message)

    def test_ai_disabled_still_allows_scan_and_crypto(self) -> None:
        def unavailable(name: str) -> None:
            raise ModelUnavailableError("test model missing")

        with patch("services.controller.load_model", unavailable):
            result = controller.initialize_models()
        self.assertEqual(result.status, "warning")
        self.assertIn("AI features disabled", result.message)
        self.assertEqual(controller.analyze("Meeting tomorrow").status, "ok")
        self.assertEqual(controller.compute_integrity("sha-256", "sample").status, "ok")

    def test_startup_loads_both_models_and_reports_partial_availability(self) -> None:
        missing = ModelUnavailableError("test detector unavailable")
        with patch("services.controller.load_model", side_effect=[object(), missing]) as load:
            result = controller.initialize_models()
        self.assertEqual(load.call_args_list, [call(password_model.MODEL_NAME), call(detector.MODEL_NAME)])
        self.assertEqual(result.status, "warning")
        self.assertIn("sensitive-data detection", result.message)

    def test_file_limit_rejects_overflow_without_partial_output(self) -> None:
        with NamedTemporaryFile(dir=".", delete=False) as file:
            path = Path(file.name)
            file.write(b"old")
        self.addCleanup(path.unlink)
        with patch.object(controller, "MAX_FILE_BYTES", 3):
            result = controller.save_output(str(path), b"long")
            self.assertEqual(result.status, "error")
            self.assertEqual(path.read_bytes(), b"old")
            self.assertEqual(controller.save_output(str(path), b"new").status, "ok")
            self.assertEqual(controller.load_text(str(path)).data, "new")
        with patch.object(controller, "MAX_FILE_BYTES", 2):
            result = controller.load_text(str(path))
            self.assertEqual(result.status, "error")
            self.assertIn("50 MB", result.message)

    def test_integrity_mismatch_is_a_red_result(self) -> None:
        expected = controller.compute_integrity("sha-256", "correct").data
        self.assertEqual(controller.verify_integrity("sha-256", "correct", expected).status, "ok")
        wrong = controller.verify_integrity("sha-256", "modified", expected)
        self.assertEqual((wrong.status, wrong.data), ("error", False))

    def test_rsa_text_decrypt_rejects_binary_payload_clearly(self) -> None:
        import base64
        with patch("services.controller.rsa.hybrid_decrypt", return_value=b"\xff\xfe\x00"):
            res = controller.decrypt_rsa(base64.b64encode(b"x" * 300).decode("ascii"), "pem")
        self.assertEqual(res.status, "error")
        self.assertIn("UTF-8", res.message)

    def test_file_mode_hmac_and_rsa_pss_round_trip(self) -> None:
        with NamedTemporaryFile(dir=".", delete=False) as file:
            path = Path(file.name)
            file.write(b"file integrity test payload")
        self.addCleanup(path.unlink)
        tag = controller.compute_integrity("hmac-sha256", "", key="shared-secret", path=str(path))
        self.assertEqual(tag.status, "ok")
        self.assertTrue(controller.verify_integrity("hmac-sha256", "", tag.data, key="shared-secret", path=str(path)).data)
        self.assertFalse(controller.verify_integrity("hmac-sha256", "", tag.data, key="wrong-secret", path=str(path)).data)

    def test_direct_rsa_decrypt_controller_errors(self) -> None:
        import base64
        self.assertEqual(controller.decrypt_rsa("", "pem", direct=True).status, "error")
        bad_b64 = controller.decrypt_rsa("not-base64!", "pem", direct=True)
        self.assertEqual((bad_b64.status, bad_b64.message), ("error", "Decryption failed: wrong key or the data was modified"))
        short = controller.decrypt_rsa(base64.b64encode(b"short").decode("ascii"), "pem", direct=True)
        self.assertEqual(short.status, "error")
        self.assertIn("256", short.message)
