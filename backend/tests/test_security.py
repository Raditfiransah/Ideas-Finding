"""Unit tests for security module (auth, RBAC, rate limiter)."""
import time
from unittest.mock import patch

import pytest
from app.core.security import (
    validate_api_key,
    get_user_role,
    RateLimiter,
)


# NOTE: @patch targets use "app.core.security.settings" rather than
# "app.core.config.settings" because security.py does
# ``from app.core.config import settings`` — a direct name binding at import
# time.  The autouse ``override_settings`` fixture patches
# ``app.core.config.settings`` (the module attribute), but it does *not*
# affect the already-bound local name inside app.core.security.


class TestValidateApiKey:
    """API key validation with RBAC."""

    @patch("app.core.security.settings.API_KEY_ENABLED", False)
    def test_disabled_always_true(self):
        assert validate_api_key(None) is True
        assert validate_api_key("") is True
        assert validate_api_key("anything") is True

    @patch("app.core.security.settings.API_KEY_ENABLED", True)
    @patch("app.core.security.settings.API_KEY", "user-key-123")
    @patch("app.core.security.settings.ADMIN_API_KEY", "admin-key-456")
    def test_user_key(self):
        assert validate_api_key("user-key-123", "user") is True
        # Admin key does not work for user-only auth in current implementation
        assert validate_api_key("admin-key-456", "user") is False

    @patch("app.core.security.settings.API_KEY_ENABLED", True)
    @patch("app.core.security.settings.API_KEY", "user-key-123")
    @patch("app.core.security.settings.ADMIN_API_KEY", "admin-key-456")
    def test_admin_key(self):
        assert validate_api_key("admin-key-456", "admin") is True
        # Current implementation: a valid user key also satisfies the admin
        # role check (the code has a fallback that treats user keys as
        # acceptable for admin endpoints).
        assert validate_api_key("user-key-123", "admin") is True

    @patch("app.core.security.settings.API_KEY_ENABLED", True)
    @patch("app.core.security.settings.API_KEY", "user-key-123")
    def test_invalid_key(self):
        assert validate_api_key("wrong-key", "user") is False
        assert validate_api_key(None, "user") is False

    @patch("app.core.security.settings.API_KEY_ENABLED", True)
    @patch("app.core.security.settings.API_KEY", "user-key-123")
    @patch("app.core.security.settings.ADMIN_API_KEY", "admin-key-456")
    def test_get_user_role(self):
        assert get_user_role("user-key-123") == "user"
        assert get_user_role("admin-key-456") == "admin"
        assert get_user_role("wrong-key") is None
        assert get_user_role(None) is None


class TestRateLimiter:
    """Rate limiter sliding-window algorithm."""

    @pytest.fixture
    def limiter(self):
        return RateLimiter()

    @patch("app.core.config.settings.RATE_LIMIT_REQUESTS", 3)
    @patch("app.core.config.settings.RATE_LIMIT_WINDOW_SECONDS", 10)
    def test_allows_within_limit(self, limiter):
        for _ in range(3):
            allowed, retry_after = limiter._check_local("test_ip", time.time(), 10, 3)
            assert allowed is True
            assert retry_after == 0

    @patch("app.core.config.settings.RATE_LIMIT_REQUESTS", 3)
    @patch("app.core.config.settings.RATE_LIMIT_WINDOW_SECONDS", 10)
    def test_blocks_excess(self, limiter):
        now = time.time()
        # Fill the window
        for _ in range(3):
            limiter._check_local("test_ip", now, 10, 3)

        # Next request should be denied
        allowed, retry_after = limiter._check_local("test_ip", now, 10, 3)
        assert allowed is False
        assert retry_after > 0

    @patch("app.core.config.settings.RATE_LIMIT_REQUESTS", 2)
    @patch("app.core.config.settings.RATE_LIMIT_WINDOW_SECONDS", 5)
    def test_fallback_allows_after_window(self, limiter):
        now = time.time()
        # Fill window
        limiter._check_local("test_ip", now - 6, 5, 2)
        limiter._check_local("test_ip", now - 6, 5, 2)

        # Old timestamps should have expired
        allowed, _ = limiter._check_local("test_ip", now, 5, 2)
        assert allowed is True

    @patch("app.core.config.settings.RATE_LIMIT_REQUESTS", 1)
    @patch("app.core.config.settings.RATE_LIMIT_WINDOW_SECONDS", 60)
    def test_different_keys_independent(self, limiter):
        allowed_a, _ = limiter._check_local("ip_a", time.time(), 60, 1)
        assert allowed_a is True
        # ip_a is now at limit
        allowed_a2, _ = limiter._check_local("ip_a", time.time(), 60, 1)
        assert allowed_a2 is False
        # ip_b should still be allowed
        allowed_b, _ = limiter._check_local("ip_b", time.time(), 60, 1)
        assert allowed_b is True
