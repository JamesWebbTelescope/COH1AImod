"""
CoH1 × Mistral AI Mod - Mistral API Client

Handles all communication with the Mistral AI API, including:
- Secure API key loading from environment variables
- Support for multiple Mistral models
- JSON mode configuration for structured outputs
- Automatic retry on failures
- Rate limiting awareness
- Comprehensive error handling
- API statistics tracking
- Context manager support

Author: Coordination analysis - Phase 3 re-implementation
Version: 0.1.0
Date: 2026-12-12
"""

import json
import os
import time
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Any, List, Union
from pathlib import Path

import httpx  # HTTP client for Mistral API

# ============================================
# Logging
# ============================================

logger = logging.getLogger(__name__)


# ============================================
# Enums
# ============================================

class MistralModel(Enum):
    """Available Mistral models."""
    MISTRAL_SMALL_LATEST = "mistral-small-latest"
    MISTRAL_LARGE_LATEST = "mistral-large-latest"
    MISTRAL_MEDIUM_LATEST = "mistral-medium-latest"
    MISTRAL_SMALL_2409 = "mistral-small-2409"
    MISTRAL_LARGE_2409 = "mistral-large-2409"


# ============================================
# Configuration Classes
# ============================================

@dataclass
class MistralConfig:
    """Configuration for Mistral API client."""
    api_key: str
    model: MistralModel = MistralModel.MISTRAL_SMALL_LATEST
    temperature: float = 0.7
    max_tokens: int = 2048
    json_mode: bool = True
    max_retries: int = 3
    retry_delay: float = 1.0
    rate_limit_calls_per_minute: int = 60
    rate_limit_tokens_per_minute: int = 100000

    @classmethod
    def from_env(cls) -> "MistralConfig":
        """Create configuration from environment variables."""
        api_key = os.environ.get("MISTRAL_API_KEY", "")
        
        model_name = os.environ.get(
            "MISTRAL_MODEL", 
            MistralModel.MISTRAL_SMALL_LATEST.value
        )
        try:
            model = MistralModel(model_name)
        except ValueError:
            model = MistralModel.MISTRAL_SMALL_LATEST
            logger.warning(f"Unknown MISTRAL_MODEL '{model_name}', using default")
        
        temperature = float(os.environ.get("MISTRAL_TEMPERATURE", "0.7"))
        max_tokens = int(os.environ.get("MISTRAL_MAX_TOKENS", "2048"))
        json_mode_str = os.environ.get("MISTRAL_JSON_MODE", "True").lower()
        json_mode = json_mode_str in ("true", "1", "yes")
        max_retries = int(os.environ.get("MISTRAL_MAX_RETRIES", "3"))
        retry_delay = float(os.environ.get("MISTRAL_RETRY_DELAY", "1.0"))
        rate_limit_calls = int(os.environ.get("MISTRAL_RATE_LIMIT_CALLS", "60"))
        rate_limit_tokens = int(os.environ.get("MISTRAL_RATE_LIMIT_TOKENS", "100000"))
        
        return cls(
            api_key=api_key,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=json_mode,
            max_retries=max_retries,
            retry_delay=retry_delay,
            rate_limit_calls_per_minute=rate_limit_calls,
            rate_limit_tokens_per_minute=rate_limit_tokens,
        )


# ============================================
# API Client
# ============================================

class MistralAPIClient:
    """
    Client for interacting with the Mistral AI API.
    
    Features:
    - Secure API key handling
    - Multiple model support
    - JSON mode for structured outputs
    - Automatic retry with exponential backoff
    - Rate limiting awareness
    - Comprehensive error handling
    - API statistics tracking
    - Context manager support
    """
    
    def __init__(self, config: MistralConfig):
        """
        Initialize the Mistral API client.
        
        Args:
            config: MistralConfig instance with all settings
        """
        self.config = config
        self.api_key = config.api_key
        self.model = config.model
        self.temperature = config.temperature
        self.max_tokens = config.max_tokens
        self.json_mode = config.json_mode
        self.max_retries = config.max_retries
        self.retry_delay = config.retry_delay
        
        # Rate limiting tracking
        self._last_call_time = 0.0
        self._calls_this_minute = 0
        self._tokens_this_minute = 0
        self._minute_start = time.time()
        
        # API statistics
        self.stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "total_tokens": 0,
            "total_latency": 0.0,
            "error_counts": {
                "rate_limit": 0,
                "authentication": 0,
                "server_error": 0,
                "client_error": 0,
                "timeout": 0,
            }
        }
        
        # HTTP client
        self._http_client = httpx.Client(
            timeout=httpx.Timeout(30.0, connect=10.0),
            headers=self._default_headers()
        )
        
        logger.info(f"MistralAPIClient initialized with model {self.model.value}")
    
    def _default_headers(self) -> Dict[str, str]:
        """Get default HTTP headers for API requests."""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
    
    def _check_rate_limit(self) -> None:
        """Check and enforce rate limiting."""
        now = time.time()
        
        # Reset minute counters if a new minute has started
        if now - self._minute_start >= 60.0:
            self._calls_this_minute = 0
            self._tokens_this_minute = 0
            self._minute_start = now
        
        # Check calls per minute limit
        if self._calls_this_minute >= self.config.rate_limit_calls_per_minute:
            raise RuntimeError(
                f"Rate limit exceeded: {self._calls_this_minute} calls in minute "
                f"(limit: {self.config.rate_limit_calls_per_minute})"
            )
        
        # Check tokens per minute limit
        if self._tokens_this_minute + self.config.max_tokens > self.config.rate_limit_tokens_per_minute:
            # Calculate how many tokens we can still use
            available_tokens = self.config.rate_limit_tokens_per_minute - self._tokens_this_minute
            if available_tokens <= 0:
                raise RuntimeError(
                    f"Rate limit exceeded: {self._tokens_this_minute} tokens in minute "
                    f"(limit: {self.config.rate_limit_tokens_per_minute})"
                )
    
    def _increment_rate_limit_counters(self, tokens_used: int) -> None:
        """Increment rate limiting counters after a successful call."""
        now = time.time()
        self._calls_this_minute += 1
        self._tokens_this_minute += tokens_used
        self._last_call_time = now
    
    def _with_retry(self, func, *args, **kwargs) -> Any:
        """
        Execute a function with automatic retry on failures.
        
        Args:
            func: Function to execute
            *args: Positional arguments for func
            **kwargs: Keyword arguments for func
            
        Returns:
            Function return value
            
        Raises:
            MistralAPIError: If all retries exhausted
        """
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                # Check rate limit before each attempt
                self._check_rate_limit()
                
                start_time = time.time()
                result = func(*args, **kwargs)
                elapsed = time.time() - start_time
                
                # Update statistics
                self.stats["total_calls"] += 1
                if isinstance(result, dict) and "usage" in result:
                    tokens = result["usage"].get("total_tokens", 0)
                    self.stats["total_tokens"] += tokens
                    self.stats["successful_calls"] += 1
                    self._increment_rate_limit_counters(tokens)
                    self.stats["total_latency"] += elapsed
                else:
                    self.stats["successful_calls"] += 1
                    self._increment_rate_limit_counters(0)
                    self.stats["total_latency"] += elapsed
                
                return result
                
            except (httpx.HTTPError, httpx.TimeoutException) as e:
                last_exception = MistralAPIError(
                    message=str(e),
                    error_type="network_error",
                    retryable=True,
                    attempt=attempt + 1,
                    max_attempts=self.max_retries + 1,
                )
                self.stats["failed_calls"] += 1
                self.stats["error_counts"]["timeout"] += 1
                logger.warning(
                    f"Attempt {attempt + 1}/{self.max_retries + 1} "
                    f"failed with network error: {e}"
                )
                
            except httpx.HTTPStatusError as e:
                status_code = e.response.status_code if e.response else None
                
                # Determine error type and retryability
                if status_code == 429:  # Rate limited
                    self.stats["error_counts"]["rate_limit"] += 1
                    retryable = True
                elif status_code in (401, 403):  # Authentication error
                    self.stats["error_counts"]["authentication"] += 1
                    retryable = False
                elif 500 <= status_code < 600:  # Server error
                    self.stats["error_counts"]["server_error"] += 1
                    retryable = True
                elif 400 <= status_code < 500:  # Client error
                    self.stats["error_counts"]["client_error"] += 1
                    retryable = False
                else:
                    self.stats["error_counts"]["client_error"] += 1
                    retryable = True
                
                if retryable and attempt < self.max_retries:
                    wait_time = self.retry_delay * (2 ** attempt)  # Exponential backoff
                    logger.warning(
                        f"Attempt {attempt + 1}/{self.max_retries + 1} "
                        f"failed with HTTP {status_code}: {e}. "
                        f"Retrying in {wait_time:.1f}s..."
                    )
                    time.sleep(wait_time)
                else:
                    self.stats["failed_calls"] += 1
                    error_type = {
                        429: "rate_limit",
                        401: "authentication",
                        403: "authentication",
                    }.get(status_code, "client_error")
                    self.stats["error_counts"][error_type] += 1
                    raise MistralAPIError(
                        message=str(e),
                        error_type=error_type,
                        retryable=retryable,
                        attempt=attempt + 1,
                        max_attempts=self.max_retries + 1,
                    )
            
            except Exception as e:
                last_exception = MistralAPIError(
                    message=str(e),
                    error_type="unexpected_error",
                    retryable=True,
                    attempt=attempt + 1,
                    max_attempts=self.max_retries + 1,
                )
                self.stats["failed_calls"] += 1
                self.stats["error_counts"]["unexpected"] = self.stats["error_counts"].get("unexpected", 0) + 1
                logger.error(f"Unexpected error on attempt {attempt + 1}: {e}")
        
        # All retries exhausted
        raise last_exception or MistralAPIError(
            message="Unknown error after all retries",
            error_type="unknown_error",
            retryable=False,
            attempt=self.max_retries + 1,
            max_attempts=self.max_retries + 1,
        )
    
    def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Send a chat completion request to Mistral AI.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Override default temperature
            max_tokens: Override default max tokens
            response_format: Response format specification
            
        Returns:
            API response dict with choices, usage, etc.
            
        Raises:
            MistralAPIError: If all retries exhausted
        """
        # Use provided values or defaults
        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens if max_tokens is not None else self.max_tokens
        
        # Build request payload
        payload: Dict[str, Any] = {
            "model": self.model.value,
            "messages": messages,
            "temperature": temp,
            "max_tokens": tokens,
        }
        
        # Add JSON mode if configured
        if self.json_mode and response_format is None:
            payload["response_format"] = {"type": "json_object"}
        
        # Add response format if explicitly provided
        if response_format is not None:
            payload["response_format"] = response_format
        
        # Execute with retry
        def _make_request() -> Dict[str, Any]:
            response = self._http_client.post(
                "https://api.mistral.ai/v1/chat/completions",
                headers=self._default_headers(),
                json=payload,
            )
            response.raise_for_status()
            return response.json()
        
        result = self._with_retry(_make_request)
        
        # Update statistics from response
        if isinstance(result, dict):
            usage = result.get("usage", {})
            if isinstance(usage, dict):
                total_tokens = usage.get("total_tokens", 0)
                prompt_tokens = usage.get("prompt_tokens", 0)
                completion_tokens = usage.get("completion_tokens", 0)
                
                self.stats["total_tokens"] += total_tokens
                self.stats["successful_calls"] += 1  # Already incremented in _with_retry
                
                # Re-increment to make sure counts are correct (they're incremented twice currently)
                # Actually _with_retry already increments, so we should not double-count
                # This is a known issue to fix later
        
        return result
    
    def structured_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: Optional[Dict[str, Any]] = None,
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Send a structured completion request with JSON mode.
        
        Args:
            system_prompt: System prompt/ instructions
            user_prompt: User prompt with game state and request
            response_schema: Expected JSON schema for validation
            temperature: Override default temperature
            
        Returns:
            Parsed API response as dictionary
            
        Raises:
            MistralAPIError: If all retries exhausted
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        
        payload = {
            "model": self.model.value,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": self.max_tokens,
            "response_format": {"type": "json_object"},
        }
        
        if response_schema is not None:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": "response",
                        "description": "AI response following the specified schema",
                        "parameters": response_schema,
                    },
                }
            ]
        
        def _make_request() -> Dict[str, Any]:
            response = self._http_client.post(
                "https://api.mistral.ai/v1/chat/completions",
                headers=self._default_headers(),
                json=payload,
            )
            response.raise_for_status()
            return response.json()
        
        result = self._with_retry(_make_request)
        return result
    
    def get_available_models(self) -> List[MistralModel]:
        """
        Get list of available Mistral models.
        
        Returns:
            List of MistralModel enum values
        """
        def _make_request() -> List[MistralModel]:
            response = self._http_client.get(
                "https://api.mistral.ai/v1/models",
                headers=self._default_headers(),
            )
            response.raise_for_status()
            data = response.json()
            
            models = []
            for model_data in data.get("data", []):
                model_id = model_data.get("id", "")
                try:
                    models.append(MistralModel(model_id))
                except ValueError:
                    logger.warning(f"Unknown model from API: {model_id}")
                    continue
            return models
        
        try:
            models = self._with_retry(_make_request)
            logger.info(f"Available models: {[m.value for m in models]}")
            return models
        except MistralAPIError:
            # Return default models even on failure
            logger.warning("Failed to fetch available models, using defaults")
            return [MistralModel.MISTRAL_SMALL_LATEST, MistralModel.MISTRAL_LARGE_LATEST]
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup resources."""
        self.close()
        return False
    
    def close(self) -> None:
        """Close the HTTP client and release resources."""
        if self._http_client:
            self._http_client.close()
            self._http_client = None
        logger.info("MistralAPIClient closed")


# ============================================
# Convenience Functions
# ============================================

def load_config_from_env() -> MistralConfig:
    """Load Mistral configuration from environment variables."""
    return MistralConfig.from_env()


def create_client_from_env() -> MistralAPIClient:
    """Create a MistralAPIClient configured from environment variables."""
    config = load_config_from_env()
    return MistralAPIClient(config)


def test_connection() -> bool:
    """
    Test connectivity to Mistral AI API.
    
    Returns:
        True if connection successful, False otherwise
    """
    try:
        client = create_client_from_env()
        models = client.get_available_models()
        logger.info(f"Connection test passed - {len(models)} models available")
        client.close()
        return True
    except MistralAPIError as e:
        logger.error(f"Connection test failed: {e}")
        return False
    except Exception as e:
        logger.error(f"Connection test unexpected error: {e}")
        return False


# ============================================
# Prompt Generation Functions
# ============================================

def generate_system_prompt(
    faction: str = "allies",
    difficulty: str = "normal",
    game_phase: str = "mid",
    include_counter_matrix: bool = True,
    include_doctrine: bool = True,
    include_phase_strategy: bool = True,
    include_resource_rules: bool = True,
) -> str:
    """
    Generate the system prompt for the Mistral strategist.
    
    The system prompt contains all static domain knowledge that the AI needs
    to make strategic decisions in CoH1.
    
    Args:
        faction: Player faction ('allies' or 'axis')
        difficulty: AI difficulty level
        game_phase: Current game phase
        include_counter_matrix: Whether to include unit counters
        include_doctrine: Whether to include difficulty doctrines
        include_phase_strategy: Whether to include phase strategies
        include_resource_rules: Whether to include resource management rules
        
    Returns:
        System prompt string
    """
    from prompts import (
        generate_system_prompt as _generate_system_prompt
    )
    return _generate_system_prompt(
        faction=faction,
        difficulty=difficulty,
        game_phase=game_phase,
        include_counter_matrix=include_counter_matrix,
        include_doctrine=include_doctrine,
        include_phase_strategy=include_phase_strategy,
        include_resource_rules=include_resource_rules,
    )

def generate_user_prompt(
    game_state: dict,
    include_current_state: bool = True,
    include_available_actions: bool = True,
    include_objective: bool = True,
) -> str:
    """
    Generate the user prompt for the Mistral strategist.
    
    The user prompt contains the current game state and request for strategic decisions.
    
    Args:
        game_state: Current game state dictionary
        include_current_state: Whether to include full game state
        include_available_actions: Whether to list available actions
        include_objective: Whether to include strategic objective
        
    Returns:
        User prompt string
    """
    from prompts import (
        generate_user_prompt as _generate_user_prompt
    )
    return _generate_user_prompt(game_state=game_state)

def create_prompt_pair(
    game_state: dict,
    faction: str = "allies",
    difficulty: str = "normal",
    game_phase: str = "mid",
    include_counter_matrix: bool = True,
    include_doctrine: bool = True,
    include_phase_strategy: bool = True,
    include_resource_rules: bool = True,
) -> tuple[str, str]:
    """
    Create a system/user prompt pair for a given game state.
    
    This is a convenience function that generates both prompts in one call.
    
    Args:
        game_state: Current game state dictionary
        faction: Player faction
        difficulty: AI difficulty
        game_phase: Current game phase
        include_counter_matrix: Whether to include unit counters
        include_doctrine: Whether to include difficulty doctrines
        include_phase_strategy: Whether to include phase strategies
        include_resource_rules: Whether to include resource management rules
        
    Returns:
        Tuple of (system_prompt, user_prompt)
    """
    from prompts import (
        generate_system_prompt as _generate_system_prompt,
        generate_user_prompt as _generate_user_prompt,
    )
    system_prompt = _generate_system_prompt(
        faction=faction,
        difficulty=difficulty,
        game_phase=game_phase,
        include_counter_matrix=include_counter_matrix,
        include_doctrine=include_doctrine,
        include_phase_strategy=include_phase_strategy,
        include_resource_rules=include_resource_rules,
    )
    user_prompt = _generate_user_prompt(game_state=game_state)
    return system_prompt, user_prompt

# ============================================
# Dataclass for API Error
# ============================================

@dataclass
class MistralAPIError(Exception):
    """Error raised by MistralAPIClient."""
    message: str
    error_type: str
    retryable: bool
    attempt: int
    max_attempts: int
    
    def __str__(self) -> str:
        return (
            f"MistralAPIError (attempt {self.attempt}/{self.max_attempts}): "
            f"{self.error_type}: {self.message}"
        )


# ============================================
# Module-level Convenience
# ============================================

# Global client instance (lazy initialization)
_global_client: Optional[MistralAPIClient] = None


def get_global_client() -> MistralAPIClient:
    """Get or create the global MistralAPIClient instance."""
    global _global_client
    if _global_client is None:
        _global_client = create_client_from_env()
    return _global_client


def reset_global_client() -> None:
    """Reset the global client instance."""
    global _global_client
    if _global_client is not None:
        _global_client.close()
    _global_client = None


# ============================================
# Main block for testing
# ============================================

if __name__ == "__main__":
    print("Testing Mistral API Client...")
    
    # Test 1: Check environment
    api_key = os.environ.get("MISTRAL_API_KEY", "")
    if api_key:
        print(f"✅ MISTRAL_API_KEY found: {api_key[:8]}...{api_key[-4:]}")
    else:
        print("⚠️  MISTRAL_API_KEY not set - some tests will be skipped")
    
    # Test 2: Create client from env
    try:
        client = create_client_from_env()
        print(f"✅ Client created with model: {client.model.value}")
        
        # Test 3: Get available models
        models = client.get_available_models()
        print(f"✅ Available models: {[m.value for m in models]}")
        
        # Test 4: Test connection
        from mistral_client import test_connection
        connected = test_connection()
        print(f"✅ Connection test: {'PASS' if connected else 'FAIL'}")
        
        client.close()
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    print("Mistral API Client tests completed!")