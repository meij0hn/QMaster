import jwt
import pytest

from app.core import security


def test_hash_and_verify_password():
    hashed = security.hash_password("Rahasia#123")
    assert hashed != "Rahasia#123"
    assert len(hashed) == 60  # muat di varchar(60)
    assert security.verify_password("Rahasia#123", hashed)
    assert not security.verify_password("salah", hashed)


def test_verify_password_invalid_hash():
    assert not security.verify_password("apapun", "bukan-hash-bcrypt")


def test_access_token_roundtrip():
    jti = security.new_jti()
    token = security.create_access_token(42, "BACKOFFICE", jti)
    payload = security.decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["user_type"] == "BACKOFFICE"
    assert payload["jti"] == jti


def test_decode_rejects_tampered_token():
    token = security.create_access_token(1, None, security.new_jti())
    with pytest.raises(jwt.PyJWTError):
        security.decode_access_token(token + "x")


def test_refresh_token_fits_column():
    assert len(security.new_refresh_token()) <= 100
