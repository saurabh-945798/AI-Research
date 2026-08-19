"""Unit tests for LLM retry, failover, and error classification."""

import time
from unittest.mock import MagicMock, patch

import pytest

from app.services.llm import (
    ProviderError,
    ProviderUnavailableError,
    classify_error,
    generate_content,
    generate_structured_content,
    _backoff_delay,
    _MAX_RETRIES,
)


class TestClassifyError:
    def test_transient_429(self):
        err = classify_error("gemini", RuntimeError("HTTP status 429: rate limit"))
        assert err.retryable is True
        assert err.status_code == 429

    def test_transient_high_demand(self):
        err = classify_error("gemini", RuntimeError("This model is currently experiencing high demand"))
        assert err.retryable is True

    def test_transient_503(self):
        err = classify_error("groq", RuntimeError("HTTP 503 Service Unavailable"))
        assert err.retryable is True
        assert err.status_code == 503

    def test_transient_timeout(self):
        err = classify_error("gemini", RuntimeError("Request timed out after 30s"))
        assert err.retryable is True

    def test_permanent_invalid_api_key(self):
        err = classify_error("gemini", RuntimeError("Invalid API key"))
        assert err.retryable is False

    def test_permanent_401(self):
        err = classify_error("groq", RuntimeError("HTTP status 401 Unauthorized"))
        assert err.retryable is False
        assert err.status_code == 401

    def test_permanent_403(self):
        err = classify_error("gemini", RuntimeError("HTTP 403 Forbidden"))
        assert err.retryable is False
        assert err.status_code == 403

    def test_provider_and_model_captured(self):
        err = classify_error("groq", RuntimeError("some error"))
        assert err.provider == "groq"
        assert err.model != "unknown"

    def test_message_truncated(self):
        long_msg = "x" * 600
        err = classify_error("gemini", RuntimeError(long_msg))
        assert len(err.message) <= 500


class TestBackoffDelay:
    def test_increasing_delays(self):
        d1 = _backoff_delay(1)
        d2 = _backoff_delay(2)
        d3 = _backoff_delay(3)
        assert d2 > d1
        assert d3 > d2

    def test_bounded(self):
        for attempt in range(1, 10):
            delay = _backoff_delay(attempt)
            assert delay >= 0
            assert delay <= 8 * 1.3 + 1


class TestProviderUnavailableError:
    def test_retryable_flag(self):
        err = ProviderUnavailableError("test", retryable=True)
        assert err.retryable is True
        assert str(err) == "test"

    def test_not_retryable(self):
        err = ProviderUnavailableError("perm", retryable=False)
        assert err.retryable is False


class TestRetryLogic:
    @patch("app.services.llm._load_provider")
    @patch("app.services.llm.time.sleep", return_value=None)
    def test_retry_on_transient_then_succeed(self, mock_sleep, mock_load):
        provider = MagicMock()
        provider.generate_content.side_effect = [
            RuntimeError("429 rate limit exceeded"),
            RuntimeError("503 temporarily unavailable"),
            "success",
        ]
        mock_load.return_value = provider

        result = generate_content("test prompt")
        assert result == "success"
        assert mock_sleep.call_count == 2
        assert provider.generate_content.call_count == 3

    @patch("app.services.llm._load_provider")
    @patch("app.services.llm.time.sleep", return_value=None)
    def test_permanent_error_no_retry(self, mock_sleep, mock_load):
        provider = MagicMock()
        provider.generate_content.side_effect = RuntimeError("Invalid API key")
        mock_load.return_value = provider

        with patch("app.services.llm.settings") as settings:
            settings.LLM_PRIMARY = "gemini"
            settings.LLM_FALLBACK = "gemini"
            with pytest.raises(ProviderUnavailableError) as exc_info:
                generate_content("test prompt")
        assert "no distinct fallback" in str(exc_info.value).lower()
        assert mock_sleep.call_count == 0
        assert provider.generate_content.call_count == 1

    @patch("app.services.llm._load_provider")
    @patch("app.services.llm.time.sleep", return_value=None)
    def test_exhaust_retries_then_fallback(self, mock_sleep, mock_load):
        primary = MagicMock()
        primary.generate_content.side_effect = RuntimeError("429 rate limit")
        fallback = MagicMock()
        fallback.generate_content.return_value = "fallback success"

        def load_side(name):
            return {"gemini": primary, "groq": fallback}[name]

        mock_load.side_effect = load_side

        with patch("app.services.llm.settings") as settings:
            settings.LLM_PRIMARY = "gemini"
            settings.LLM_FALLBACK = "groq"
            settings.GROQ_MODEL = "test-model"
            settings.GROQ_API_KEY = "test-key"
            settings.validate_groq_key.return_value = "test-key"
            result = generate_content("test prompt")

        assert result == "fallback success"
        assert primary.generate_content.call_count == _MAX_RETRIES
        assert fallback.generate_content.call_count == 1

    @patch("app.services.llm._load_provider")
    @patch("app.services.llm.time.sleep", return_value=None)
    def test_both_providers_fail_raises_error(self, mock_sleep, mock_load):
        primary = MagicMock()
        primary.generate_content.side_effect = RuntimeError("429 rate limit")
        fallback = MagicMock()
        fallback.generate_content.side_effect = RuntimeError("503 server error")

        def load_side(name):
            return {"gemini": primary, "groq": fallback}[name]

        mock_load.side_effect = load_side

        with patch("app.services.llm.settings") as settings:
            settings.LLM_PRIMARY = "gemini"
            settings.LLM_FALLBACK = "groq"
            settings.GROQ_MODEL = "test-model"
            settings.GROQ_API_KEY = "test-key"
            settings.validate_groq_key.return_value = "test-key"
            with pytest.raises(ProviderUnavailableError) as exc_info:
                generate_content("test prompt")

        assert exc_info.value.retryable is True

    @patch("app.services.llm._load_provider")
    @patch("app.services.llm.time.sleep", return_value=None)
    def test_same_provider_fallback_raises_error(self, mock_sleep, mock_load):
        provider = MagicMock()
        provider.generate_content.side_effect = RuntimeError("503 unavailable")
        mock_load.return_value = provider

        with patch("app.services.llm.settings") as settings:
            settings.LLM_PRIMARY = "gemini"
            settings.LLM_FALLBACK = "gemini"
            with pytest.raises(ProviderUnavailableError) as exc_info:
                generate_content("test prompt")

        assert "no distinct fallback" in str(exc_info.value).lower()

    @patch("app.services.llm._load_provider")
    @patch("app.services.llm.time.sleep", return_value=None)
    def test_structured_retry_on_transient(self, mock_sleep, mock_load):
        provider = MagicMock()
        provider.generate_structured_content.side_effect = [
            RuntimeError("429 rate limit exceeded"),
            {"result": "ok"},
        ]
        mock_load.return_value = provider

        from pydantic import BaseModel

        class TestSchema(BaseModel):
            result: str

        result = generate_structured_content("system", "user", TestSchema)
        assert result == {"result": "ok"}
        assert provider.generate_structured_content.call_count == 2

    @patch("app.services.llm._load_provider")
    @patch("app.services.llm.time.sleep", return_value=None)
    def test_structured_permanent_error_no_retry(self, mock_sleep, mock_load):
        provider = MagicMock()
        provider.generate_structured_content.side_effect = RuntimeError("Invalid API key")
        mock_load.return_value = provider

        with patch("app.services.llm.settings") as settings:
            settings.LLM_PRIMARY = "gemini"
            settings.LLM_FALLBACK = "gemini"
            with pytest.raises(ProviderUnavailableError) as exc_info:
                generate_structured_content("system", "user", MagicMock)
        assert "no distinct fallback" in str(exc_info.value).lower()
        assert mock_sleep.call_count == 0
        assert provider.generate_structured_content.call_count == 1

    @patch("app.services.llm._load_provider")
    @patch("app.services.llm.time.sleep", return_value=None)
    def test_no_fake_content_on_failure(self, mock_sleep, mock_load):
        primary = MagicMock()
        primary.generate_content.side_effect = RuntimeError("429 rate limit")
        fallback = MagicMock()
        fallback.generate_content.side_effect = RuntimeError("503 server error")

        def load_side(name):
            return {"gemini": primary, "groq": fallback}[name]

        mock_load.side_effect = load_side

        with patch("app.services.llm.settings") as settings:
            settings.LLM_PRIMARY = "gemini"
            settings.LLM_FALLBACK = "groq"
            settings.GROQ_MODEL = "test-model"
            settings.GROQ_API_KEY = "test-key"
            settings.validate_groq_key.return_value = "test-key"
            with pytest.raises(ProviderUnavailableError):
                result = generate_content("test prompt")
                assert result is None or result == ""

    @patch("app.services.llm._load_provider")
    @patch("app.services.llm.time.sleep", return_value=None)
    def test_primary_succeeds_no_fallback(self, mock_sleep, mock_load):
        provider = MagicMock()
        provider.generate_content.return_value = "primary success"
        mock_load.return_value = provider

        with patch("app.services.llm.settings") as settings:
            settings.LLM_PRIMARY = "gemini"
            settings.LLM_FALLBACK = "groq"
            result = generate_content("test prompt")

        assert result == "primary success"
        assert mock_sleep.call_count == 0
        assert provider.generate_content.call_count == 1
