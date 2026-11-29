"""Measure round trips and PBKDF2 using synthetic inputs.
Generate the Markdown and CSV from the same median measurements.
"""
import csv
import os
import platform
import secrets
from dataclasses import dataclass
from pathlib import Path
from statistics import median
from time import perf_counter
from typing import Callable

from crypto import aes, rsa

# Repeated samples make each median less sensitive to one slow run.
TRIALS = 10
SIZES = (("1 KB", 1024), ("1 MB", 1024 ** 2), ("10 MB", 10 * 1024 ** 2))
DOCS = Path(__file__).resolve().parents[1] / "docs"


@dataclass
class Timing:
    operation: str
    size: str
    size_bytes: int | None
    milliseconds: float | None

    def displayed(self) -> str:
        return f"{self.milliseconds:.3f}" if self.milliseconds is not None else "not possible"


def _measure(work: Callable[[], bytes], expected: bytes | None = None) -> float:
    samples = []
    for _ in range(TRIALS):
        start = perf_counter()
        result = work()
        samples.append((perf_counter() - start) * 1000)
        if expected is not None and result != expected:
            raise RuntimeError("Benchmark round trip failed")
    return median(samples)


def _benchmark() -> list[Timing]:
    password = secrets.token_urlsafe(24)
    private, public = rsa.generate_keypair()
    salts = iter([os.urandom(aes.SALT_BYTES) for _ in range(TRIALS)])
    timings = [Timing("PBKDF2 alone", "One key", None, _measure(lambda: aes._derive_key(password, next(salts))))]
    for label, size in SIZES:
        data = b"A" * size
        aes_ms = _measure(lambda: aes.decrypt_bytes(aes.encrypt_bytes(data, password), password), data)
        rsa_ms = _measure(lambda: rsa.hybrid_decrypt(rsa.hybrid_encrypt(data, public), private), data)
        timings.extend([
            Timing("AES-GCM round trip (with PBKDF2)", label, size, aes_ms),
            Timing("Hybrid RSA round trip", label, size, rsa_ms),
            Timing("Direct RSA round trip", label, size, None),
        ])
    direct = b"A" * rsa.DIRECT_MAX_BYTES
    direct_ms = _measure(lambda: rsa.rsa_decrypt_direct(rsa.rsa_encrypt_direct(direct, public), private), direct)
    timings.append(Timing("Direct RSA round trip", f"{len(direct)} bytes", len(direct), direct_ms))
    return timings


def _write_results(timings: list[Timing], cpu: str, python: str) -> None:
    with (DOCS / "benchmarks.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("operation", "size", "size_bytes", "median_ms", "status", "cpu", "python", "trials"))
        for row in timings:
            measured = row.milliseconds is not None
            writer.writerow((
                row.operation, row.size, row.size_bytes, row.displayed() if measured else "",
                "measured" if measured else "not possible", cpu, python, TRIALS,
            ))
    lines = [
        "# CryptoGuard AI performance (T29)", "", f"- CPU {cpu}", f"- Python {python}",
        f"- Samples per measurement {TRIALS}", "",
        "| Operation | Input size | Median time (ms) |", "| --- | --- | ---: |",
    ]
    lines.extend(f"| {row.operation} | {row.size} | {row.displayed()} |" for row in timings)
    lines.extend([
        "", "Timings include normal crypto API calls, including PEM parsing for RSA. Key generation sits outside the "
        "timed operations. The PBKDF2-only measurement uses salts generated before timing. The size labels use powers "
        "of 1024.", "",
        f"RSA-OAEP in direct mode holds up to {rsa.DIRECT_MAX_BYTES} bytes with a 2048-bit key and SHA-256. "
        "Hybrid encryption wraps a small random AES key with RSA so AES-GCM can process the entire message or file.",
    ])
    report = "\n".join(lines) + "\n"
    (DOCS / "benchmarks.md").write_text(report, encoding="utf-8")
    print(report, end="")


def main() -> None:
    cpu = platform.processor() or platform.machine() or "Unavailable"
    _write_results(_benchmark(), cpu, platform.python_version())


if __name__ == "__main__":
    main()
