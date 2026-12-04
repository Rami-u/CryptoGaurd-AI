"""Adapt the controller's results to the desktop window's JavaScript API.
Keep chosen paths and binary results in Python and expose only named actions.
"""
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from secrets import token_urlsafe
from threading import Lock
from typing import Any, Callable

from services import controller

_ALL_FILES = ("All files (*.*)",)
_TEXT_FILES = ("Text files (*.txt)", *_ALL_FILES)
_PEM_FILES = ("PEM files (*.pem)", *_ALL_FILES)
_ENCRYPTED_FILES = ("CryptoGuard files (*.cgaes;*.cgrsa)", *_ALL_FILES)
_INPUT_FILTERS = {"text": _TEXT_FILES, "package": _TEXT_FILES, "pem": _PEM_FILES}
_OUTPUT_EXTENSIONS = {"text": ".txt", "package": ".txt", "pem": ".pem"}
_FILE_SCOPES = {"aes", "rsa", "integrity"}


@dataclass(frozen=True, repr=False)
class _BinaryOutput:
    token: str
    data: bytes
    extension: str
    encrypted: bool


def _web_report(text: str, report: Any) -> dict[str, Any]:
    data = asdict(report)
    findings = data["findings"]
    # Python indexes characters. JavaScript text selections count UTF-16 units.
    boundaries = sorted({finding[key] for finding in findings for key in ("start", "end")})
    offsets = {0: 0}
    previous = units = 0
    for point in boundaries:
        units += len(text[previous:point].encode("utf-16-le", errors="surrogatepass")) // 2
        offsets[point] = units
        previous = point
    for finding in findings:
        finding["start"], finding["end"] = offsets[finding["start"]], offsets[finding["end"]]
    return data


class DesktopBridge:
    """Handle bridge calls on PyWebView's background threads."""

    def __init__(
        self,
        open_dialog: Callable[[tuple[str, ...]], str | None],
        save_dialog: Callable[[str, tuple[str, ...]], str | None],
    ) -> None:
        self._open_dialog = open_dialog
        self._save_dialog = save_dialog
        self._lock = Lock()
        self._input_files: dict[str, tuple[str, str]] = {}
        self._binary_outputs: dict[str, _BinaryOutput] = {}
        self._last_scan: tuple[str, Any] | None = None
        self._actions = {
            "initialize": self._initialize,
            "scan": self._scan,
            "recommend": self._recommend,
            "traceClassical": self._trace_classical,
            "breakCaesar": controller.break_caesar,
            "password": self._password,
            "aes": self._aes,
            "rsa": self._rsa,
            "keyPair": controller.generate_rsa,
            "rsaMath": controller.learn_rsa_math,
            "integrity": self._integrity,
            "chooseFile": self._choose_file,
            "loadText": self._load_text,
            "saveText": self._save_text,
            "saveFile": self._save_file,
            "release": self._release,
            "benchmarks": controller.read_benchmarks,
        }

        self._dialog_actions = frozenset({"chooseFile", "loadText", "saveText", "saveFile"})

    def request(self, action: str, fields: dict[str, Any]) -> dict[str, Any]:
        try:
            if not isinstance(action, str) or action not in self._actions or not isinstance(fields, dict):
                result = controller.Result("error", "Choose a valid desktop action.")
            elif action in self._dialog_actions:
                # Native dialogs block on user input, so lock only around bridge state access.
                result = self._actions[action](**fields)
            else:
                # Serializing operations bounds file buffers and makes selections safe to replace.
                with self._lock:
                    result = self._actions[action](**fields)
            data = asdict(result.data) if is_dataclass(result.data) else result.data
            return {"status": result.status, "message": result.message, "data": data}
        except (TypeError, ValueError):
            return {"status": "error", "message": "Check the inputs and try again.", "data": None}
        except Exception:
            return {"status": "error", "message": "The desktop action could not be completed.", "data": None}

    def _initialize(self) -> controller.Result:
        result = controller.initialize_models()
        return controller.Result(result.status, result.message, controller.desktop_limits())

    def _scan(self, text: str) -> controller.Result:
        self._last_scan = None
        result = controller.analyze(text)
        if result.status != "ok":
            return result
        token = token_urlsafe()
        self._last_scan = token, result.data
        return controller.Result("ok", result.message, {"token": token, "report": _web_report(text, result.data)})

    def _recommend(self, token: str, intent: str, goal: str | None = None) -> controller.Result:
        if self._last_scan is None or token != self._last_scan[0]:
            return controller.Result("error", "Analyze the current text first.")
        return controller.recommend(self._last_scan[1], intent, goal)

    def _trace_classical(self, text: str, algorithm: str, key: str, decrypt: bool) -> controller.Result:
        self._require_flags(decrypt)
        return controller.trace_classical(text, algorithm, key, decrypt)

    def _password(self, password: str, high_risk: bool) -> controller.Result:
        self._require_flags(high_risk)
        return controller.assess_password(password, high_risk)

    def _aes(self, text: str, password: str, file: str | None, decrypt: bool) -> controller.Result:
        self._require_flags(decrypt)
        self._binary_outputs.pop("aes", None)
        path = self._path_for("aes", file)
        operation = controller.decrypt_aes if decrypt else controller.encrypt_aes
        return self._output(operation(text, password, path), "aes", decrypt)

    def _rsa(
        self, text: str, key: str, passphrase: str | None, file: str | None, decrypt: bool, direct: bool,
    ) -> controller.Result:
        self._require_flags(decrypt, direct)
        self._binary_outputs.pop("rsa", None)
        path = self._path_for("rsa", file)
        if decrypt:
            result = controller.decrypt_rsa(text, key, passphrase, path, direct)
        else:
            result = controller.encrypt_rsa(text, key, path, direct)
        return self._output(result, "rsa", decrypt, direct)

    def _integrity(
        self, mode: str, text: str, key: str, file: str | None, passphrase: str | None, expected: str | None,
    ) -> controller.Result:
        path = self._path_for("integrity", file)
        if expected is not None:
            return controller.verify_integrity(mode, text, expected, key, path)
        return controller.compute_integrity(mode, text, key, path, passphrase)

    def _choose_file(self, scope: str, encrypted: bool) -> controller.Result:
        self._require_flags(encrypted)
        if scope not in _FILE_SCOPES:
            raise ValueError
        path = self._open_dialog(_ENCRYPTED_FILES if encrypted else _ALL_FILES)
        if path is None:
            return controller.Result("ok", "File selection canceled.")
        token = token_urlsafe()
        with self._lock:
            self._input_files[scope] = token, path
        return controller.Result("ok", "Input file selected.", {"token": token, "name": Path(path).name})

    def _load_text(self, kind: str) -> controller.Result:
        if kind not in _INPUT_FILTERS:
            raise ValueError
        path = self._open_dialog(_INPUT_FILTERS[kind])
        if path is None:
            return controller.Result("ok", "File selection canceled.")
        return controller.load_text(path, encrypted=kind == "package")

    def _save_text(self, text: str, kind: str) -> controller.Result:
        if kind not in _OUTPUT_EXTENSIONS or not isinstance(text, str):
            raise ValueError
        path = self._save_dialog("cryptoguard" + _OUTPUT_EXTENSIONS[kind], _INPUT_FILTERS[kind])
        if path is None:
            return controller.Result("ok", "Save canceled.")
        return controller.save_output(path, text, encrypted=kind == "package")

    def _path_for(self, scope: str, token: str | None) -> str | None:
        if token is None:
            return None
        selection = self._input_files.get(scope)
        if selection is None or token != selection[0]:
            raise ValueError
        return selection[1]

    def _output(self, result: controller.Result, scope: str, decrypt: bool, direct: bool = False) -> controller.Result:
        if result.status != "ok":
            return result
        value = result.data
        package = controller.encryption_details(value, scope, decrypt, direct)
        if isinstance(value, str):
            return controller.Result("ok", result.message, {"text": value, "file": None, "package": package})

        extension = ".bin" if decrypt else (".cgaes" if scope == "aes" else ".cgrsa")
        token = token_urlsafe()
        self._binary_outputs[scope] = _BinaryOutput(token, value, extension, not decrypt)
        return controller.Result("ok", result.message, {
            "text": None, "file": {"token": token, "bytes": len(value)}, "package": package,
        })

    def _save_file(self, token: str) -> controller.Result:
        with self._lock:
            output = next((item for item in self._binary_outputs.values() if item.token == token), None)
        if output is None:
            return controller.Result("error", "Run the file operation again before saving.")
        filters = _ENCRYPTED_FILES if output.encrypted else _ALL_FILES
        path = self._save_dialog("cryptoguard" + output.extension, filters)
        if path is None:
            return controller.Result("ok", "Save canceled.")
        return controller.save_output(path, output.data, encrypted=output.encrypted)

    def _release(self, token: str) -> controller.Result:
        for scope, selection in list(self._input_files.items()):
            if token == selection[0]:
                del self._input_files[scope]
        for scope, output in list(self._binary_outputs.items()):
            if token == output.token:
                del self._binary_outputs[scope]
        if self._last_scan is not None and token == self._last_scan[0]:
            self._last_scan = None
        return controller.Result("ok", "Selection cleared.")

    @staticmethod
    def _require_flags(*flags: bool) -> None:
        if any(type(flag) is not bool for flag in flags):
            raise ValueError
