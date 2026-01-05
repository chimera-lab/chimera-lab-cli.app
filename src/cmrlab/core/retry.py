"""Retry logic with exponential backoff for GitHub API calls.

This module provides decorators and utilities for handling transient failures,
rate limiting, and network errors when interacting with external APIs.
"""

import time
from functools import wraps
from typing import Any, Callable, Optional, Tuple, Type

import requests
from cmrlab.utils.console import console


class RetryExhausted(Exception):
    """Raised when all retry attempts have been exhausted."""
    pass


class RateLimitExceeded(Exception):
    """Raised when GitHub API rate limit is exceeded and cannot be retried."""
    pass


def retry_with_backoff(
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    max_delay: float = 60.0,
    retryable_exceptions: Tuple[Type[Exception], ...] = (
        requests.exceptions.ConnectionError,
        requests.exceptions.Timeout,
        requests.exceptions.HTTPError,
    ),
    retryable_status_codes: Tuple[int, ...] = (408, 429, 500, 502, 503, 504),
) -> Callable:
    """Decorator to retry function calls with exponential backoff.
    
    Args:
        max_attempts: Maximum number of retry attempts (default: 3)
        initial_delay: Initial delay in seconds before first retry (default: 1.0)
        backoff_factor: Multiplier for delay between retries (default: 2.0)
        max_delay: Maximum delay in seconds between retries (default: 60.0)
        retryable_exceptions: Tuple of exception types to retry
        retryable_status_codes: Tuple of HTTP status codes to retry (408, 429, 500-504)
        
    Returns:
        Decorated function with retry logic
        
    Raises:
        RetryExhausted: When all retry attempts fail
        RateLimitExceeded: When rate limit cannot be recovered from
        
    Example:
        ```python
        @retry_with_backoff(max_attempts=5, initial_delay=2.0)
        def fetch_github_data(url: str) -> dict:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        ```
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            attempt = 0
            delay = initial_delay
            last_exception: Optional[Exception] = None
            
            while attempt < max_attempts:
                try:
                    return func(*args, **kwargs)
                    
                except requests.exceptions.HTTPError as e:
                    response = e.response
                    status_code = response.status_code if response is not None else None
                    
                    # Handle rate limiting (429)
                    if status_code == 429:
                        retry_after = _get_retry_after(response)
                        
                        if retry_after and retry_after <= max_delay:
                            console.print(
                                f"[yellow]:warning: Rate limit hit, waiting {retry_after}s before retry...[/yellow]"
                            )
                            time.sleep(retry_after)
                            attempt += 1
                            last_exception = e
                            continue
                        else:
                            raise RateLimitExceeded(
                                f"Rate limit exceeded. Retry after: {retry_after}s (exceeds max_delay)"
                            ) from e
                    
                    # Retry on specific status codes
                    if status_code in retryable_status_codes:
                        attempt += 1
                        if attempt < max_attempts:
                            console.print(
                                f"[yellow]:warning: HTTP {status_code} error, retrying in {delay}s "
                                f"(attempt {attempt}/{max_attempts})...[/yellow]"
                            )
                            time.sleep(delay)
                            delay = min(delay * backoff_factor, max_delay)
                            last_exception = e
                            continue
                        else:
                            last_exception = e
                            break
                    else:
                        # Non-retryable status code, raise immediately
                        raise
                        
                except retryable_exceptions as e:
                    attempt += 1
                    if attempt < max_attempts:
                        # Apply max_delay cap before sleeping
                        actual_delay = min(delay, max_delay)
                        console.print(
                            f"[yellow]:warning: {type(e).__name__}, retrying in {actual_delay}s "
                            f"(attempt {attempt}/{max_attempts})...[/yellow]"
                        )
                        time.sleep(actual_delay)
                        delay = min(delay * backoff_factor, max_delay)
                        last_exception = e
                        continue
                    else:
                        last_exception = e
                        break
                        
                except Exception:
                    # Non-retryable exception, raise immediately
                    raise
            
            # All retries exhausted
            if last_exception:
                raise RetryExhausted(
                    f"Failed after {max_attempts} attempts. Last error: {last_exception}"
                ) from last_exception
            else:
                raise RetryExhausted(f"Failed after {max_attempts} attempts")
        
        return wrapper
    return decorator


def _get_retry_after(response: requests.Response) -> Optional[float]:
    """Extract retry-after value from response headers.
    
    Args:
        response: requests.Response object
        
    Returns:
        Retry-after value in seconds, or None if not present
    """
    # Check Retry-After header
    retry_after = response.headers.get("Retry-After")
    if retry_after:
        try:
            return float(retry_after)
        except ValueError:
            # Retry-After can be HTTP date, not implementing date parsing
            pass
    
    # Check X-RateLimit-Reset for GitHub
    rate_limit_reset = response.headers.get("X-RateLimit-Reset")
    if rate_limit_reset:
        try:
            reset_time = int(rate_limit_reset)
            current_time = int(time.time())
            delay = max(reset_time - current_time, 0)
            return float(delay)
        except ValueError:
            pass
    
    return None


def with_fallback_to_cache(
    cache_manager: Any,
    cache_key: str,
    ttl_override: Optional[int] = None,
) -> Callable:
    """Decorator to fallback to cached data on API errors.
    
    If the decorated function raises an exception, attempts to load
    cached data as fallback. If cache is valid, returns cached data
    with a warning. If cache is invalid or missing, re-raises the exception.
    
    Args:
        cache_manager: CacheManager instance
        cache_key: Key for cache lookup
        ttl_override: Override TTL for cache validation (None = use default)
        
    Returns:
        Decorated function with cache fallback
        
    Example:
        ```python
        cache_manager = CacheManager(repo_path)
        
        @with_fallback_to_cache(cache_manager, "issues", ttl_override=3600)
        def fetch_issues(owner: str, repo: str) -> dict:
            response = requests.get(f"https://api.github.com/repos/{owner}/{repo}/issues")
            response.raise_for_status()
            return response.json()
        ```
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                # Attempt to load cached data
                cached = cache_manager.load(cache_key)
                
                if cached is not None:
                    # Check if cache is still valid (respect TTL)
                    if not cached.metadata.is_expired():
                        console.print(
                            f"[yellow]:warning: API call failed, using cached data "
                            f"(age: {_format_cache_age(cached)})...[/yellow]"
                        )
                        return cached.data
                    elif ttl_override is None:
                        # Cache expired and no TTL override, re-raise
                        console.print(
                            f"[yellow]:warning: API call failed and cache expired, cannot recover[/yellow]"
                        )
                        raise
                    else:
                        # TTL override allows using expired cache in emergency
                        console.print(
                            f"[yellow]:warning: API call failed, using expired cached data "
                            f"(age: {_format_cache_age(cached)}) as fallback...[/yellow]"
                        )
                        return cached.data
                else:
                    # No cache available, re-raise original exception
                    console.print(
                        f"[yellow]:warning: API call failed and no cache available[/yellow]"
                    )
                    raise
        
        return wrapper
    return decorator


def _format_cache_age(cached_data: Any) -> str:
    """Format cache age for display.
    
    Args:
        cached_data: CachedData instance
        
    Returns:
        Human-readable age string (e.g., "5m 30s")
    """
    from datetime import datetime, timezone
    
    age_seconds = (datetime.now(timezone.utc) - cached_data.metadata.cached_at).total_seconds()
    
    if age_seconds < 60:
        return f"{int(age_seconds)}s"
    elif age_seconds < 3600:
        minutes = int(age_seconds // 60)
        seconds = int(age_seconds % 60)
        return f"{minutes}m {seconds}s"
    else:
        hours = int(age_seconds // 3600)
        minutes = int((age_seconds % 3600) // 60)
        return f"{hours}h {minutes}m"
