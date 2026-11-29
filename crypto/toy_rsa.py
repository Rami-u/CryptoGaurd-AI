"""Show the textbook RSA arithmetic with tiny integers.
This worksheet is educational and insecure. It only returns an explanation.
"""
from math import gcd, isqrt

from crypto.errors import InvalidInputError


def _is_prime(number: int) -> bool:
    return type(number) is int and number >= 2 and all(
        number % divisor != 0 for divisor in range(2, isqrt(number) + 1)
    )


def explain(p: int = 61, q: int = 53, e: int = 17, message: int = 65) -> list[str]:
    if not _is_prime(p) or not _is_prime(q) or p == q:
        raise InvalidInputError("Choose two different prime numbers for p and q")
    modulus = p * q
    phi = (p - 1) * (q - 1)
    if type(e) is not int or not 1 < e < phi or gcd(e, phi) != 1:
        raise InvalidInputError("Choose e greater than 1 and coprime to phi")
    if type(message) is not int or not 0 <= message < modulus:
        raise InvalidInputError("The message must be an integer between 0 and n - 1")

    d = pow(e, -1, phi)
    encrypted = pow(message, e, modulus)
    recovered = pow(encrypted, d, modulus)
    return [
        "Educational only. Tiny textbook RSA is insecure.",
        f"p = {p}, q = {q}",
        f"n = p × q = {modulus}",
        f"phi = (p - 1) × (q - 1) = {phi}",
        f"e = {e}, with gcd(e, phi) = 1",
        f"d = inverse of {e} modulo {phi} = {d}",
        f"Encrypt with pow({message}, {e}, {modulus}) = {encrypted}",
        f"Decrypt with pow({encrypted}, {d}, {modulus}) = {recovered}",
    ]
