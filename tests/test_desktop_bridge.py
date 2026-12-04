"""Exercise the desktop wire contract through the real controller.
Native dialogs are represented by selected paths, so these tests need no window.
"""
import base64
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event, Thread

import pytest

from crypto import aes, classical
from services import controller
from services.desktop_bridge import DesktopBridge


@pytest.fixture
def bridge() -> DesktopBridge:
    return DesktopBridge(lambda _filters: None, lambda _name, _filters: None)


def test_T01_T03_caesar_steps_match_output(bridge):
    text = "Hello, 5!🙂"
    result = bridge.request("traceClassical", {"text": text, "algorithm": "Caesar", "key": "3", "decrypt": False})
    assert result["status"] == "ok"
    trace = result["data"]
    assert trace["output"] == classical.caesar_encrypt(text, 3) == "Khoor, 5!🙂"
    assert "".join(step["target"] for step in trace["steps"]) == trace["output"]
    assert trace["steps"][-1]["shift"] is None
    column = trace["alphabet"].index("H")
    assert trace["rows"][0][column] == "K"
    json.dumps(result)


def test_T05_vigenere_square_and_punctuation(bridge):
    text, key = "A!🙂t-taCKATDAWN", "LEMON"
    ciphertext = classical.vigenere_encrypt(text, key)
    result = bridge.request("traceClassical", {"text": ciphertext, "algorithm": "Vigenere", "key": key, "decrypt": True})
    trace = result["data"]
    assert trace["output"] == text
    steps, alphabet = trace["steps"], trace["alphabet"]
    assert steps[0]["key_letter"] == "L"
    assert [step["key_letter"] for step in steps[1:4]] == [None, None, "E"]
    for step in steps:
        if step["key_letter"] is not None:
            row, column = alphabet.index(step["key_letter"]), alphabet.index(step["target"].upper())
            assert trace["rows"][row][column] == step["source"].upper()


def test_T05_preview_bound_preserves_full_result(bridge):
    text = "HELLO" * classical.TRACE_LIMIT
    result = bridge.request("traceClassical", {"text": text, "algorithm": "Vigenere", "key": "LEMON", "decrypt": False})
    trace = result["data"]
    assert len(trace["steps"]) == classical.TRACE_LIMIT
    assert trace["character_count"] == len(text)
    assert trace["output"] == classical.vigenere_encrypt(text, "LEMON")


def test_T02_invalid_shift_and_unknown_actions_are_controlled(bridge):
    result = bridge.request("traceClassical", {"text": "HELLO", "algorithm": "Caesar", "key": "0", "decrypt": False})
    assert result["status"] == "error"
    assert "Shift" in result["message"]
    assert bridge.request("load_text", {"path": "unused"})["status"] == "error"


def test_T27_scan_recommend_encrypt_and_reject_modified_package(bridge, monkeypatch):
    monkeypatch.setattr(aes, "PBKDF2_ITERATIONS", 10)
    card = "4539 1488 0343 6467"
    text = f"🙂 My card is {card}."
    scan = bridge.request("scan", {"text": text})["data"]
    assert scan["report"]["level"] == "high"
    finding = next(item for item in scan["report"]["findings"] if item["kind"] == "credit_card")
    assert finding["start"] == text.index(card) + 1
    assert finding["end"] - finding["start"] == len(card)
    recommendation = bridge.request("recommend", {"token": scan["token"], "intent": "store", "goal": None})
    assert recommendation["data"]["algorithm"] == "aes-256-gcm"

    fields = {"text": text, "password": "Nile-Coffee-Train-92!", "file": None}
    encrypted = bridge.request("aes", {**fields, "decrypt": False})["data"]
    package = bytearray(base64.b64decode(encrypted["text"]))
    assert sum(field["bytes"] for field in encrypted["package"]["fields"]) == len(package)
    assert bridge.request("aes", {**fields, "text": encrypted["text"], "decrypt": True})["data"]["text"] == text

    package[-1] ^= 1
    tampered = bridge.request("aes", {**fields, "text": base64.b64encode(package).decode(), "decrypt": True})
    wrong_password = bridge.request("aes", {**fields, "text": encrypted["text"], "password": "wrong", "decrypt": True})
    assert tampered == wrong_password
    assert tampered["status"] == "error"
    assert tampered["data"] is None
    bridge.request("release", {"token": scan["token"]})
    assert bridge.request("recommend", {"token": scan["token"], "intent": "send", "goal": None})["status"] == "error"


def test_T12_native_path_tokens_keep_binary_results_in_python():
    sample = b"\x00\xfffile content\x00"
    with NamedTemporaryFile(delete=False) as source, NamedTemporaryFile(delete=False) as destination:
        source.write(sample)
    try:
        paths = iter((source.name, destination.name))
        bridge = DesktopBridge(lambda _filters: next(paths), lambda _name, _filters: destination.name)
        keys = bridge.request("keyPair", {"passphrase": None})["data"]
        selected = bridge.request("chooseFile", {"scope": "rsa", "encrypted": False})["data"]
        assert selected["name"] == Path(source.name).name
        assert source.name not in json.dumps(selected)
        fields = {"text": "", "key": keys[1], "passphrase": None, "decrypt": False, "direct": False}
        assert bridge.request("rsa", {**fields, "file": source.name})["status"] == "error"
        encrypted = bridge.request("rsa", {**fields, "file": selected["token"]})["data"]
        assert encrypted["text"] is None and encrypted["file"]["bytes"] > len(sample)
        assert bridge.request("saveFile", {"token": encrypted["file"]["token"]})["status"] == "ok"
        assert Path(destination.name).read_bytes() != sample

        incoming = bridge.request("chooseFile", {"scope": "rsa", "encrypted": True})["data"]
        decrypt = {**fields, "key": keys[0], "decrypt": True, "file": incoming["token"]}
        recovered = bridge.request("rsa", decrypt)["data"]
        assert recovered["file"]["bytes"] == len(sample)
        assert bridge.request("saveFile", {"token": recovered["file"]["token"]})["status"] == "ok"
        assert Path(destination.name).read_bytes() == sample
        bridge.request("release", {"token": recovered["file"]["token"]})
        assert bridge.request("saveFile", {"token": recovered["file"]["token"]})["status"] == "error"
    finally:
        Path(source.name).unlink(missing_ok=True)
        Path(destination.name).unlink(missing_ok=True)


def test_T16_signed_message_and_mismatch_replies(bridge):
    private, public = bridge.request("keyPair", {"passphrase": None})["data"]
    fields = {"mode": "rsa-pss", "text": "Original message", "key": private, "passphrase": None, "file": None, "expected": None}
    signed = bridge.request("integrity", fields)["data"]
    verification = {**fields, "key": public, "expected": signed}
    assert bridge.request("integrity", verification)["data"] is True
    mismatch = bridge.request("integrity", {**verification, "text": "Edited message"})
    assert mismatch["status"] == "error" and mismatch["data"] is False


def test_startup_carries_limits_when_models_are_unavailable(bridge, monkeypatch):
    monkeypatch.setattr(controller, "initialize_models", lambda: controller.Result("warning", "AI model unavailable."))
    result = bridge.request("initialize", {})
    assert result["status"] == "warning"
    assert result["data"]["caesar_shift"] == classical.MAX_SHIFT


def test_T29_desktop_reads_recorded_measurements(bridge):
    result = bridge.request("benchmarks", {})
    assert result["status"] == "ok"
    assert all(isinstance(row["median_ms"], float) for row in result["data"] if row["status"] == "measured")
    assert any(row["median_ms"] is None for row in result["data"] if row["status"] == "not possible")


def test_open_dialog_does_not_block_other_bridge_requests():
    opened = Event()
    release_dialog = Event()

    def slow_open(_filters):
        opened.set()
        assert release_dialog.wait(timeout=5)
        return None

    bridge = DesktopBridge(slow_open, lambda _name, _filters: None)
    reply: list[dict] = []
    worker = Thread(target=lambda: reply.append(bridge.request("chooseFile", {"scope": "aes", "encrypted": False})))
    worker.start()
    try:
        assert opened.wait(timeout=5)
        concurrent = bridge.request("traceClassical", {"text": "HELLO", "algorithm": "Caesar", "key": "3", "decrypt": False})
        assert concurrent["status"] == "ok"
        assert concurrent["data"]["output"] == "KHOOR"
    finally:
        release_dialog.set()
        worker.join(timeout=5)
    assert reply == [{"status": "ok", "message": "File selection canceled.", "data": None}]
