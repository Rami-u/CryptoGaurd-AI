# CryptoGuard AI performance (T29)

- CPU Intel64 Family 6 Model 158 Stepping 13, GenuineIntel
- Python 3.13.3
- Samples per measurement 10

| Operation | Input size | Median time (ms) |
| --- | --- | ---: |
| PBKDF2 alone | One key | 262.571 |
| AES-GCM round trip (with PBKDF2) | 1 KB | 500.830 |
| Hybrid RSA round trip | 1 KB | 31.312 |
| Direct RSA round trip | 1 KB | not possible |
| AES-GCM round trip (with PBKDF2) | 1 MB | 500.709 |
| Hybrid RSA round trip | 1 MB | 32.387 |
| Direct RSA round trip | 1 MB | not possible |
| AES-GCM round trip (with PBKDF2) | 10 MB | 515.688 |
| Hybrid RSA round trip | 10 MB | 49.122 |
| Direct RSA round trip | 10 MB | not possible |
| Direct RSA round trip | 190 bytes | 31.463 |

Timings include normal crypto API calls, including PEM parsing for RSA. Key generation sits outside the timed operations. The PBKDF2-only measurement uses salts generated before timing. The size labels use powers of 1024.

RSA-OAEP in direct mode holds up to 190 bytes with a 2048-bit key and SHA-256. Hybrid encryption wraps a small random AES key with RSA so AES-GCM can process the entire message or file.
