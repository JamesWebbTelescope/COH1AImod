"""Unit tests for the Mistral API Client."""

import os
import json
import pytest
import sys
from unittest.mock import Mock, patch, PropertyMock
from pathlib import Path

# Add parent directory to Python path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "python"))

from mistral_client import (
    MistralAPIClient,
    MistralConfig,
    MistralAPIError,
    MistralModel,
    load_config_from_env,
    create_client_from_env,
    test_connection,
)


class TestMistralConfig:
    """Tests for MistralConfig dataclass."""

    def test_default_values(self):
        """Test MistralConfig has default values."""
        config = MistralConfig(api_key="test-key")
        assert config.api_key == "test-key"
        assert config.model == MistralModel.MISTRAL_SMALL_LATEST
        assert config.temperature == 0.7
        assert config.max_tokens == 2048
        assert config.json_mode is True
        assert config.max_retries == 3
        assert config.retry_delay == 1.0

    def test_from_env(self):
        """Test MistralConfig.from_env() loads from environment."""
        os.environ["MISTRAL_API_KEY"] = "env-key"
        os.environ["MISTRAL_MODEL"] = "mistral-large-latest"
        os.environ["MISTRAL_TEMPERATURE"] = "0.5"
        os.environ["MISTRAL_MAX_TOKENS"] = "1000"
        os.environ["MISTRAL_JSON_MODE"] = "False"
        os.environ["MISTRAL_MAX_RETRIES"] = "5"
        os.environ["MISTRAL_RETRY_DELAY"] = "2.0"
        os.environ["MISTRAL_RATE_LIMIT_CALLS"] = "100"
        os.environ["MISTRAL_RATE_LIMIT_TOKENS"] = "50000"

        try:
            config = MistralConfig.from_env()
            assert config.api_key == "env-key"
            assert config.model == MistralModel.MISTRAL_LARGE_LATEST
            assert config.temperature == 0.5
            assert config.max_tokens == 1000
            assert config.json_mode is False
            assert config.max_retries == 5
            assert config.retry_delay == 2.0
        finally:
            # Clean up environment variables
            for key in [
                "MISTRAL_API_KEY", "MISTRAL_MODEL", "MISTRAL_TEMPERATURE",
                "MISTRAL_MAX_TOKENS", "MISTRAL_JSON_MODE", "MISTRAL_MAX_RETRIES",
                "MISTRAL_RETRY_DELAY", "MISTRAL_RATE_LIMIT_CALLS", "MISTRAL_RATE_LIMIT_TOKENS"
            ]:
                os.environ.pop(key, None)

    def test_from_env_unknown_model(self):
        """Test MistralConfig.from_env() handles unknown model gracefully."""
        os.environ["MISTRAL_API_KEY"] = "test-key"
        os.environ["MISTRAL_MODEL"] = "unknown-model"

        try:
            config = MistralConfig.from_env()
            # Should default to MISTRAL_SMALL_LATEST
            assert config.model == MistralModel.MISTRAL_SMALL_LATEST
        finally:
            os.environ.pop("MISTRAL_API_KEY", None)
            os.environ.pop("MISTRAL_MODEL", None)


class TestMistralAPIClient:
    """Tests for MistralAPIClient class."""

    @pytest.fixture
    def config(self):
        """Create a test config."""
        return MistralConfig(api_key="test-api-key")

    @pytest.fixture
    def client(self, config):
        """Create a test MistralAPIClient."""
        return MistralAPIClient(config)

    def test_client_initialization(self, config):
        """Test client initializes correctly."""
        client = MistralAPIClient(config)
        assert client.config == config
        assert client.api_key == "test-api-key"
        assert client.model == MistralModel.MISTRAL_SMALL_LATEST
        assert client.json_mode is True
        assert client.max_retries == 3

    def test_client_initialization_with_custom_model(self):
        """Test client initializes with custom model."""
        config = MistralConfig(api_key="test-key", model=MistralModel.MISTRAL_LARGE_LATEST)
        client = MistralAPIClient(config)
        assert client.model == MistralModel.MISTRAL_LARGE_LATEST

    def test_client_initialization_with_json_mode(self):
        """Test client initializes with JSON mode disabled."""
        config = MistralConfig(api_key="test-key", json_mode=False)
        client = MistralAPIClient(config)
        assert client.json_mode is False

    def test_default_headers(self, config):
        """Test default headers include authorization."""
        client = MistralAPIClient(config)
        headers = client._default_headers()
        assert "Authorization" in headers
        assert headers["Authorization"] == "Bearer test-api-key"
        assert headers["Content-Type"] == "application/json"
        assert headers["Accept"] == "application/json"

    def test_rate_limit_check_below_limit(self, config):
        """Test rate limit check passes when below limit."""
        client = MistralAPIClient(config)
        # Should not raise
        client._check_rate_limit()

    def test_rate_limit_check_exceeds_calls(self, config):
        """Test rate limit check exceeds calls per minute."""
        client = MistralAPIClient(config)
        # Make many calls to exceed the limit
        for _ in range(61):
            client._increment_rate_limit_counters(0)
        # Now should exceed limit
        with pytest.raises(RuntimeError, match="Rate limit exceeded"):
            client._check_rate_limit()

    def test_with_retry_success(self, config, mocker):
        """Test _with_retry succeeds on first attempt."""
        client = MistralAPIClient(config)
        # Mock the _check_rate_limit to always pass
        mocker.patch.object(client, '_check_rate_limit')
        # Mock the HTTP client post
        mocker.patch.object(client._http_client, 'post')
        
        result = client._with_retry(lambda: {"success": True})
        assert result == {"success": True}

    def test_with_retry_eventual_success(self, config):
        """Test _with_retry succeeds after retries."""
        client = MistralAPIClient(config)
        call_count = 0
        
        def failing_then_successing(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Temporary failure")
            return {"success": True}
        
        # Mock _check_rate_limit
        client._check_rate_limit = lambda: None
        # Mock HTTP client post to raise then succeed
        original_post = client._http_client.post
        client._http_client.post = lambda *args, **kwargs: failing_then_successing(*args, **kwargs)
        
        result = client._with_retry(lambda: client._http_client.post(
            "https://api.mistral.ai/v1/chat/completions",
            headers=client._default_headers(),
            json={"model": "test", "messages": [], "temperature": 0.7, "max_tokens": 2048}
        ))
        assert result == {"success": True}
        assert call_count == 3
        
        # Restore
        client._http_client.post = original_post

    def test_with_retry_exhausted(self, config, mocker):
        """Test _with_retry raises after all retries exhausted."""
        client = MistralAPIClient(config)
        mocker.patch.object(client, '_check_rate_limit')
        
        def always_fail():
            raise Exception("Always fails")
        
        mocker.patch.object(client._http_client, 'post', side_effect=always_fail)
        
        with pytest.raises(MistralAPIError) as exc_info:
            client._with_retry(always_fail)
        
        assert exc_info.value.error_type == "unexpected_error"
        assert exc_info.value.attempt == 4  # max_retries + 1 = 4 attempts

    def test_chat_completion_payload(self, config):
        """Test chat_completion builds correct payload."""
        client = MistralAPIClient(config)
        messages = [{"role": "user", "content": "Hello"}]
        
        # Mock the HTTP client using unittest.mock
        with patch.object(client._http_client, 'post') as mock_post:
            mock_response = Mock()
            mock_response.raise_for_status = Mock(return_value=None)
            mock_response.json.return_value = {
                "choices": [{"message": {"content": "OK"}}],
                "usage": {"total_tokens": 10}
            }
            mock_post.return_value = mock_response
            
            result = client.chat_completion(messages=messages)
            
            # Check the payload that was sent
            call_kwargs = mock_post.call_args[1]
            # Model is nested under 'json' key
            json_kwargs = call_kwargs.get("json", {})
            assert "model" in json_kwargs
            assert json_kwargs["messages"] == messages
            assert json_kwargs["temperature"] == 0.7
            assert json_kwargs["max_tokens"] == 2048
            # JSON mode should be added when response_format is None
            assert "response_format" in json_kwargs

    def test_chat_completion_with_response_format(self, config):
        """Test chat_completion respects explicit response_format."""
        client = MistralAPIClient(config)
        response_format = {"type": "json_object"}
        
        with patch.object(client._http_client, 'post') as mock_post:
            mock_response = Mock()
            mock_response.raise_for_status = Mock(return_value=None)
            mock_response.json.return_value = {
                "choices": [{"message": {"content": "OK"}}],
                "usage": {"total_tokens": 10}
            }
            mock_post.return_value = mock_response
            
            result = client.chat_completion(
                messages=[{"role": "user", "content": "Hello"}],
                response_format=response_format
            )
            
            call_kwargs = mock_post.call_args[1]
            # When response_format is explicitly provided, it should be used directly
            assert "response_format" in call_kwargs["json"]
            assert call_kwargs["json"]["response_format"] == response_format

    def test_structured_completion(self, config):
        """Test structured_completion works."""
        client = MistralAPIClient(config)
        system_prompt = "You are a helpful assistant."
        user_prompt = "What is the capital of France?"
        
        # Mock the structured completion using unittest.mock
        with patch.object(client._http_client, 'post') as mock_post:
            mock_response = Mock()
            mock_response.raise_for_status = Mock(return_value=None)
            mock_response.json.return_value = {
                "choices": [{"message": {"content": "OK"}}],
                "usage": {"total_tokens": 100}
            }
            mock_post.return_value = mock_response
            
            result = client.structured_completion(
                system_prompt=system_prompt,
                user_prompt=user_prompt
            )
            
            # Should return a dict
            assert isinstance(result, dict)
            # Should have choices key
            assert "choices" in result

    def test_structured_completion_with_schema(self, config):
        """Test structured_completion with response schema."""
        client = MistralAPIClient(config)
        schema = {"type": "object", "properties": {"name": {"type": "string"}}}
        
        # Mock the structured completion using unittest.mock
        with patch.object(client._http_client, 'post') as mock_post:
            mock_response = Mock()
            mock_response.raise_for_status = Mock(return_value=None)
            mock_response.json.return_value = {
                "choices": [{"message": {"content": "OK"}}],
                "usage": {"total_tokens": 100}
            }
            mock_post.return_value = mock_response
            
            result = client.structured_completion(
                system_prompt="You are a helpful assistant.",
                user_prompt="What is the capital of France?",
                response_schema=schema
            )
            
            assert isinstance(result, dict)

    def test_get_available_models(self, config):
        """Test get_available_models works."""
        client = MistralAPIClient(config)
        
        # Mock the HTTP GET request using unittest.mock
        with patch.object(client._http_client, 'get') as mock_get:
            mock_response = Mock()
            mock_response.raise_for_status = Mock(return_value=None)
            mock_response.json.return_value = {
                "data": [
                    {"id": "mistral-small-latest"},
                    {"id": "mistral-large-latest"}
                ]
            }
            mock_get.return_value = mock_response
            
            models = client.get_available_models()
            assert len(models) == 2
            assert models[0] == MistralModel.MISTRAL_SMALL_LATEST
            assert models[1] == MistralModel.MISTRAL_LARGE_LATEST

    def test_get_available_models_error(self, config, mocker):
        """Test get_available_models handles API error."""
        client = MistralAPIClient(config)
        
        # Mock the HTTP GET request to fail
        mocker.patch.object(client._http_client, 'get', side_effect=MistralAPIError(
            message="Not found", error_type="client_error", retryable=False, attempt=1, max_attempts=4
        ))
        
        models = client.get_available_models()
        # Should return default models on error
        assert len(models) >= 2

    def test_context_manager(self, config, mocker):
        """Test context manager support."""
        client = MistralAPIClient(config)
        
        # Mock the close method
        mocker.patch.object(client, 'close')
        
        with client:
            pass
        
        # Should have entered and exited
        client.close.assert_called_once()

    def test_close(self, config):
        """Test close method."""
        client = MistralAPIClient(config)
        # Mock the close method on the client itself
        client.close = Mock()
        
        client.close()
        client.close.assert_called_once()

    def test_test_connection_no_key(self, mocker):
        """Test test_connection when API key not set."""
        # Mock create_client_from_env to fail without API key
        mocker.patch("mistral_client.create_client_from_env", side_effect=Exception("No API key"))
        
        # Should return False when client creation fails
        result = test_connection()
        assert result is False

    def test_test_connection_success(self, config, mocker):
        """Test test_connection when API key is set and models available."""
        mocker.patch.dict(os.environ, {"MISTRAL_API_KEY": "test-key"})
        
        mock_client = mocker.MagicMock()
        mock_client.get_available_models.return_value = [
            MistralModel.MISTRAL_SMALL_LATEST
        ]
        mocker.patch("mistral_client.create_client_from_env", return_value=mock_client)
        
        result = test_connection()
        assert result is True


class TestConvenienceFunctions:
    """Tests for convenience functions."""

    def test_load_config_from_env(self, mocker):
        """Test load_config_from_env function."""
        mocker.patch.dict(os.environ, {"MISTRAL_API_KEY": "test-key"})
        
        try:
            config = load_config_from_env()
            assert config.api_key == "test-key"
        finally:
            os.environ.pop("MISTRAL_API_KEY", None)

    def test_create_client_from_env(self, mocker):
        """Test create_client_from_env function."""
        mocker.patch.dict(os.environ, {"MISTRAL_API_KEY": "test-key"})
        
        try:
            client = create_client_from_env()
            assert client is not None
            assert client.api_key == "test-key"
        finally:
            os.environ.pop("MISTRAL_API_KEY", None)


class TestMistralAPIError:
    """Tests for MistralAPIError dataclass."""

    def test_mistral_api_error_creation(self):
        """Test MistralAPIError can be created and stringified."""
        error = MistralAPIError(
            message="Test error",
            error_type="rate_limit",
            retryable=True,
            attempt=2,
            max_attempts=3
        )
        error_str = str(error)
        assert "Test error" in error_str
        assert "rate_limit" in error_str
        assert "attempt 2/3" in error_str