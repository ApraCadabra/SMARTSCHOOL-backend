"""Tests for authentication primitives."""

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_access_token_round_trip() -> None:
    token = create_access_token("user-123", additional_claims={"role": "student"})

    payload = decode_access_token(token)

    assert payload["sub"] == "user-123"
    assert payload["role"] == "student"


def test_password_hash_round_trip() -> None:
    hashed_password = hash_password("correct horse battery staple")

    assert hashed_password != "correct horse battery staple"
    assert verify_password("correct horse battery staple", hashed_password)
    assert not verify_password("wrong password", hashed_password)
