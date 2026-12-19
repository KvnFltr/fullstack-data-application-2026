import hashlib

import pytest

from app.core.security import ITERATIONS, hash_password, verify_password

PASSWORD = "mot-de-passe-de-test"


def test_hash_password_utilise_sel_unique_et_verifie_le_mot_de_passe() -> None:
    first_hash = hash_password(PASSWORD)
    second_hash = hash_password(PASSWORD)

    assert first_hash != second_hash
    algorithm, iterations, salt, _ = first_hash.split("$")
    assert algorithm == "pbkdf2_sha256"
    assert int(iterations) == ITERATIONS == 600_000
    assert len(bytes.fromhex(salt)) == 16
    assert verify_password(PASSWORD, first_hash)
    assert not verify_password("autre-mot-de-passe", first_hash)


@pytest.mark.parametrize(
    "stored",
    ["x", "pbkdf2_sha256$0$00$00", "unknown$600000$00$00", ""],
)
def test_hash_malforme_est_refuse_sans_exception(stored: str) -> None:
    assert not verify_password(PASSWORD, stored)


def test_verification_utilise_le_cout_stocke() -> None:
    salt = b"0123456789abcdef"
    iterations = 100_000
    digest = hashlib.pbkdf2_hmac(
        "sha256", PASSWORD.encode(), salt, iterations
    )
    stored = (
        f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"
    )

    assert verify_password(PASSWORD, stored)
