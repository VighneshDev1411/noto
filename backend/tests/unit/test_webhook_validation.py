import hashlib
import hmac

from src.utils.security import verify_webhook_signature


class TestWebhookSignatureVerification:
    def test_valid_signature(self) -> None:
        secret = "test-secret"
        payload = b'{"action": "opened"}'
        sig = "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

        assert verify_webhook_signature(payload, sig, secret) is True

    def test_invalid_signature(self) -> None:
        secret = "test-secret"
        payload = b'{"action": "opened"}'
        sig = "sha256=invalid"

        assert verify_webhook_signature(payload, sig, secret) is False

    def test_wrong_prefix(self) -> None:
        secret = "test-secret"
        payload = b'{"action": "opened"}'
        sig = "sha1=something"

        assert verify_webhook_signature(payload, sig, secret) is False

    def test_empty_signature(self) -> None:
        assert verify_webhook_signature(b"payload", "", "secret") is False

    def test_tampered_payload(self) -> None:
        secret = "test-secret"
        original = b'{"action": "opened"}'
        sig = "sha256=" + hmac.new(secret.encode(), original, hashlib.sha256).hexdigest()
        tampered = b'{"action": "closed"}'

        assert verify_webhook_signature(tampered, sig, secret) is False

    def test_different_secret(self) -> None:
        payload = b'{"action": "opened"}'
        sig = "sha256=" + hmac.new(b"secret-1", payload, hashlib.sha256).hexdigest()

        assert verify_webhook_signature(payload, sig, "secret-2") is False
