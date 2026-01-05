"""Tests for retry logic with exponential backoff."""

import time
from unittest.mock import MagicMock, Mock, patch

import pytest
import requests

from cmrlab.core.retry import (
    RateLimitExceeded,
    RetryExhausted,
    _get_retry_after,
    retry_with_backoff,
    with_fallback_to_cache,
)


class TestRetryWithBackoff:
    """Tests for retry_with_backoff decorator."""
    
    def test_succeeds_on_first_attempt(self):
        """Function succeeds on first attempt, no retry needed."""
        mock_func = Mock(return_value="success")
        decorated = retry_with_backoff()(mock_func)
        
        result = decorated()
        
        assert result == "success"
        assert mock_func.call_count == 1
    
    def test_retries_on_connection_error(self):
        """Retries on ConnectionError and succeeds."""
        mock_func = Mock(side_effect=[
            requests.exceptions.ConnectionError("Network error"),
            "success"
        ])
        decorated = retry_with_backoff(initial_delay=0.01)(mock_func)
        
        result = decorated()
        
        assert result == "success"
        assert mock_func.call_count == 2
    
    def test_retries_on_timeout(self):
        """Retries on Timeout and succeeds."""
        mock_func = Mock(side_effect=[
            requests.exceptions.Timeout("Request timeout"),
            "success"
        ])
        decorated = retry_with_backoff(initial_delay=0.01)(mock_func)
        
        result = decorated()
        
        assert result == "success"
        assert mock_func.call_count == 2
    
    def test_retries_on_http_500(self):
        """Retries on HTTP 500 error."""
        response = Mock()
        response.status_code = 500
        
        error1 = requests.exceptions.HTTPError(response=response)
        mock_func = Mock(side_effect=[error1, "success"])
        decorated = retry_with_backoff(initial_delay=0.01)(mock_func)
        
        result = decorated()
        
        assert result == "success"
        assert mock_func.call_count == 2
    
    def test_retries_on_http_503(self):
        """Retries on HTTP 503 Service Unavailable."""
        response = Mock()
        response.status_code = 503
        
        error1 = requests.exceptions.HTTPError(response=response)
        mock_func = Mock(side_effect=[error1, "success"])
        decorated = retry_with_backoff(initial_delay=0.01)(mock_func)
        
        result = decorated()
        
        assert result == "success"
        assert mock_func.call_count == 2
    
    def test_exhausts_retries_and_raises(self):
        """Raises RetryExhausted after max attempts."""
        mock_func = Mock(side_effect=requests.exceptions.ConnectionError("Persistent error"))
        decorated = retry_with_backoff(max_attempts=3, initial_delay=0.01)(mock_func)
        
        with pytest.raises(RetryExhausted) as exc_info:
            decorated()
        
        assert "Failed after 3 attempts" in str(exc_info.value)
        assert mock_func.call_count == 3
    
    def test_does_not_retry_on_non_retryable_exception(self):
        """Does not retry on non-retryable exceptions like ValueError."""
        mock_func = Mock(side_effect=ValueError("Invalid input"))
        decorated = retry_with_backoff()(mock_func)
        
        with pytest.raises(ValueError):
            decorated()
        
        assert mock_func.call_count == 1
    
    def test_does_not_retry_on_http_404(self):
        """Does not retry on HTTP 404 Not Found."""
        response = Mock()
        response.status_code = 404
        
        error = requests.exceptions.HTTPError(response=response)
        mock_func = Mock(side_effect=error)
        decorated = retry_with_backoff()(mock_func)
        
        with pytest.raises(requests.exceptions.HTTPError):
            decorated()
        
        assert mock_func.call_count == 1
    
    def test_exponential_backoff_timing(self):
        """Verifies exponential backoff delays."""
        mock_func = Mock(side_effect=[
            requests.exceptions.ConnectionError("Error 1"),
            requests.exceptions.ConnectionError("Error 2"),
            "success"
        ])
        
        start_time = time.time()
        decorated = retry_with_backoff(
            max_attempts=3,
            initial_delay=0.1,
            backoff_factor=2.0
        )(mock_func)
        
        result = decorated()
        elapsed = time.time() - start_time
        
        assert result == "success"
        assert mock_func.call_count == 3
        # Should wait ~0.1s + ~0.2s = ~0.3s (with some tolerance)
        assert 0.25 <= elapsed <= 0.45
    
    def test_respects_max_delay(self):
        """Respects max_delay cap on exponential backoff."""
        mock_func = Mock(side_effect=[
            requests.exceptions.ConnectionError("Error 1"),
            requests.exceptions.ConnectionError("Error 2"),
            "success"
        ])
        
        decorated = retry_with_backoff(
            max_attempts=3,
            initial_delay=10.0,
            backoff_factor=10.0,
            max_delay=0.05  # Cap at 50ms
        )(mock_func)
        
        start_time = time.time()
        result = decorated()
        elapsed = time.time() - start_time
        
        assert result == "success"
        # Should cap delays at max_delay (0.05s * 2 retries = 0.1s)
        assert elapsed < 0.2


class TestRateLimitHandling:
    """Tests for rate limit (429) handling."""
    
    def test_handles_rate_limit_with_retry_after_header(self):
        """Handles 429 with Retry-After header."""
        response = Mock()
        response.status_code = 429
        response.headers = {"Retry-After": "0.05"}
        
        error1 = requests.exceptions.HTTPError(response=response)
        mock_func = Mock(side_effect=[error1, "success"])
        decorated = retry_with_backoff(max_attempts=2, initial_delay=0.01)(mock_func)
        
        start_time = time.time()
        result = decorated()
        elapsed = time.time() - start_time
        
        assert result == "success"
        assert mock_func.call_count == 2
        assert elapsed >= 0.05  # Waited for Retry-After
    
    def test_handles_rate_limit_with_x_ratelimit_reset(self):
        """Handles 429 with X-RateLimit-Reset header."""
        response = Mock()
        response.status_code = 429
        reset_time = int(time.time()) + 1  # Reset in 1 second
        response.headers = {"X-RateLimit-Reset": str(reset_time)}
        
        error1 = requests.exceptions.HTTPError(response=response)
        mock_func = Mock(side_effect=[error1, "success"])
        decorated = retry_with_backoff(
            max_attempts=2,
            initial_delay=0.01,
            max_delay=2.0
        )(mock_func)
        
        start_time = time.time()
        result = decorated()
        elapsed = time.time() - start_time
        
        assert result == "success"
        assert mock_func.call_count == 2
        assert elapsed >= 0.8  # Waited for rate limit reset (with tolerance)
    
    def test_raises_rate_limit_exceeded_when_delay_too_long(self):
        """Raises RateLimitExceeded when retry-after exceeds max_delay."""
        response = Mock()
        response.status_code = 429
        response.headers = {"Retry-After": "1000"}  # 1000 seconds
        
        error = requests.exceptions.HTTPError(response=response)
        mock_func = Mock(side_effect=error)
        decorated = retry_with_backoff(max_attempts=3, max_delay=10.0)(mock_func)
        
        with pytest.raises(RateLimitExceeded) as exc_info:
            decorated()
        
        assert "Rate limit exceeded" in str(exc_info.value)
        assert mock_func.call_count == 1


class TestGetRetryAfter:
    """Tests for _get_retry_after helper."""
    
    def test_extracts_retry_after_from_header(self):
        """Extracts Retry-After header value."""
        response = Mock()
        response.headers = {"Retry-After": "120"}
        
        result = _get_retry_after(response)
        
        assert result == 120.0
    
    def test_extracts_x_ratelimit_reset(self):
        """Extracts X-RateLimit-Reset and calculates delay."""
        response = Mock()
        future_time = int(time.time()) + 300  # 5 minutes from now
        response.headers = {"X-RateLimit-Reset": str(future_time)}
        
        result = _get_retry_after(response)
        
        assert result is not None
        assert 295 <= result <= 305  # ~300 seconds (with tolerance)
    
    def test_returns_none_when_no_headers(self):
        """Returns None when no retry headers present."""
        response = Mock()
        response.headers = {}
        
        result = _get_retry_after(response)
        
        assert result is None
    
    def test_prefers_retry_after_over_x_ratelimit(self):
        """Prefers Retry-After when both headers present."""
        response = Mock()
        future_time = int(time.time()) + 300
        response.headers = {
            "Retry-After": "60",
            "X-RateLimit-Reset": str(future_time)
        }
        
        result = _get_retry_after(response)
        
        assert result == 60.0


class TestWithFallbackToCache:
    """Tests for with_fallback_to_cache decorator."""
    
    def test_returns_result_on_success(self):
        """Returns function result when successful."""
        mock_func = Mock(return_value={"data": "fresh"})
        cache_manager = Mock()
        
        decorated = with_fallback_to_cache(cache_manager, "test_key")(mock_func)
        result = decorated()
        
        assert result == {"data": "fresh"}
        cache_manager.load.assert_not_called()
    
    def test_fallback_to_valid_cache_on_error(self):
        """Falls back to valid cache on API error."""
        mock_func = Mock(side_effect=requests.exceptions.ConnectionError("Network error"))
        
        cached_data = Mock()
        cached_data.metadata.is_expired.return_value = False
        cached_data.data = {"data": "cached"}
        cached_data.metadata.cached_at = Mock()
        
        cache_manager = Mock()
        cache_manager.load.return_value = cached_data
        
        decorated = with_fallback_to_cache(cache_manager, "test_key")(mock_func)
        
        with patch("cmrlab.core.retry._format_cache_age", return_value="5m"):
            result = decorated()
        
        assert result == {"data": "cached"}
        cache_manager.load.assert_called_once_with("test_key")
    
    def test_raises_when_cache_expired_and_no_override(self):
        """Raises exception when cache expired and no TTL override."""
        mock_func = Mock(side_effect=requests.exceptions.ConnectionError("Network error"))
        
        cached_data = Mock()
        cached_data.metadata.is_expired.return_value = True
        
        cache_manager = Mock()
        cache_manager.load.return_value = cached_data
        
        decorated = with_fallback_to_cache(cache_manager, "test_key")(mock_func)
        
        with pytest.raises(requests.exceptions.ConnectionError):
            decorated()
        
        cache_manager.load.assert_called_once_with("test_key")
    
    def test_uses_expired_cache_with_ttl_override(self):
        """Uses expired cache when ttl_override allows."""
        mock_func = Mock(side_effect=requests.exceptions.ConnectionError("Network error"))
        
        cached_data = Mock()
        cached_data.metadata.is_expired.return_value = True
        cached_data.data = {"data": "stale"}
        cached_data.metadata.cached_at = Mock()
        
        cache_manager = Mock()
        cache_manager.load.return_value = cached_data
        
        decorated = with_fallback_to_cache(
            cache_manager,
            "test_key",
            ttl_override=3600
        )(mock_func)
        
        with patch("cmrlab.core.retry._format_cache_age", return_value="2h"):
            result = decorated()
        
        assert result == {"data": "stale"}
        cache_manager.load.assert_called_once_with("test_key")
    
    def test_raises_when_no_cache_available(self):
        """Raises exception when no cache available."""
        mock_func = Mock(side_effect=requests.exceptions.ConnectionError("Network error"))
        
        cache_manager = Mock()
        cache_manager.load.return_value = None
        
        decorated = with_fallback_to_cache(cache_manager, "test_key")(mock_func)
        
        with pytest.raises(requests.exceptions.ConnectionError):
            decorated()
        
        cache_manager.load.assert_called_once_with("test_key")


class TestCombinedDecorators:
    """Tests for combining retry and cache fallback decorators."""
    
    def test_retry_then_fallback_to_cache(self):
        """Retries first, then falls back to cache if all retries fail."""
        mock_func = Mock(side_effect=requests.exceptions.ConnectionError("Persistent error"))
        
        cached_data = Mock()
        cached_data.metadata.is_expired.return_value = False
        cached_data.data = {"data": "cached"}
        cached_data.metadata.cached_at = Mock()
        
        cache_manager = Mock()
        cache_manager.load.return_value = cached_data
        
        # Apply retry first, then cache fallback
        decorated = with_fallback_to_cache(cache_manager, "test_key")(
            retry_with_backoff(max_attempts=2, initial_delay=0.01)(mock_func)
        )
        
        with patch("cmrlab.core.retry._format_cache_age", return_value="1m"):
            result = decorated()
        
        assert result == {"data": "cached"}
        assert mock_func.call_count == 2  # Retried twice
        cache_manager.load.assert_called_once()
