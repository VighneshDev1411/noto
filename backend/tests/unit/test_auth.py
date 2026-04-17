from unittest.mock import AsyncMock, MagicMock

import pytest

from src.services.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    hash_token,
    verify_password,
)


class TestPasswordHashing:
    def test_hash_and_verify(self) -> None:
        hashed = hash_password("mysecretpassword")
        assert verify_password("mysecretpassword", hashed) is True

    def test_wrong_password_fails(self) -> None:
        hashed = hash_password("correct")
        assert verify_password("wrong", hashed) is False

    def test_truncates_long_passwords(self) -> None:
        long_password = "a" * 200
        hashed = hash_password(long_password)
        assert verify_password(long_password, hashed) is True

    def test_empty_password(self) -> None:
        hashed = hash_password("")
        assert verify_password("", hashed) is True
        assert verify_password("notempty", hashed) is False


class TestTokens:
    def test_access_token_roundtrip(self) -> None:
        token = create_access_token("user-123", is_guest=False)
        payload = decode_access_token(token)
        assert payload["sub"] == "user-123"
        assert payload["is_guest"] is False

    def test_guest_token(self) -> None:
        token = create_access_token("guest-456", is_guest=True)
        payload = decode_access_token(token)
        assert payload["is_guest"] is True

    def test_invalid_token_returns_empty(self) -> None:
        payload = decode_access_token("not.a.valid.token")
        assert payload == {}

    def test_hash_token_deterministic(self) -> None:
        assert hash_token("abc") == hash_token("abc")
        assert hash_token("abc") != hash_token("xyz")


class TestSignupLogin:
    async def test_signup_creates_user(self, db_session: object) -> None:
        from src.services.auth import signup

        db = MagicMock()
        db.add = MagicMock()
        db.flush = AsyncMock()

        user = await signup(db, "test@example.com", "password123")
        assert user.email == "test@example.com"
        assert user.is_guest is False
        db.add.assert_called_once()

    async def test_login_returns_none_for_missing_user(self) -> None:
        from src.services.auth import login

        mock_result = MagicMock()
        mock_result.scalar_one_or_none = MagicMock(return_value=None)
        db = MagicMock()
        db.execute = AsyncMock(return_value=mock_result)

        result = await login(db, "nobody@example.com", "password")
        assert result is None

    async def test_login_returns_none_for_wrong_password(self) -> None:
        from src.services.auth import login

        user = MagicMock()
        user.password_hash = hash_password("correct")

        mock_result = MagicMock()
        mock_result.scalar_one_or_none = MagicMock(return_value=user)
        db = MagicMock()
        db.execute = AsyncMock(return_value=mock_result)

        result = await login(db, "user@example.com", "wrong")
        assert result is None

    async def test_login_returns_user_for_correct_password(self) -> None:
        from src.services.auth import login

        user = MagicMock()
        user.password_hash = hash_password("correct")

        mock_result = MagicMock()
        mock_result.scalar_one_or_none = MagicMock(return_value=user)
        db = MagicMock()
        db.execute = AsyncMock(return_value=mock_result)

        result = await login(db, "user@example.com", "correct")
        assert result is user

    async def test_guest_user_creation(self) -> None:
        from src.services.auth import create_guest_user

        db = MagicMock()
        db.add = MagicMock()
        db.flush = AsyncMock()

        user = await create_guest_user(db)
        assert user.is_guest is True
