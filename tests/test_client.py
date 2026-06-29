import pytest
import requests_mock
from requests.exceptions import ConnectionError
from atomesus import AtomesusClient, AtomesusError
from atomesus.client import BillingInfo, ChatCompletionResponse


@pytest.fixture
def api_key():
    return "atms_sk_test12345678901234567890"


@pytest.fixture
def client(api_key):
    return AtomesusClient(api_key)


class TestAtomesusClient:
    """Test cases for AtomesusClient"""

    def test_init_valid_key(self, api_key):
        """Test initialization with valid API key"""
        client = AtomesusClient(api_key)
        assert client.api_key == api_key
        assert client.base_url == "https://api.atomesus.com"

    def test_init_custom_base_url(self, api_key):
        """Test initialization with custom base URL"""
        client = AtomesusClient(api_key, base_url="https://custom.api.com")
        assert client.base_url == "https://custom.api.com"

    def test_init_no_api_key(self):
        """Test initialization fails without API key"""
        with pytest.raises(ValueError, match="API key is required"):
            AtomesusClient("")

    def test_init_invalid_format(self):
        """Test initialization fails with invalid API key format"""
        with pytest.raises(ValueError, match="Invalid API key format"):
            AtomesusClient("invalid_key")

    def test_init_invalid_length(self):
        """Test initialization fails with short API key"""
        with pytest.raises(ValueError, match="Invalid API key length"):
            AtomesusClient("atms_sk_short")

    def test_list_models_success(self, client):
        """Test successful model listing"""
        mock_response = {
            "object": "list",
            "data": [{"id": "cipher", "object": "model"}]
        }

        with requests_mock.Mocker() as m:
            m.get("https://api.atomesus.com/v1/models", json=mock_response)
            result = client.list_models()
            assert result == mock_response

    def test_list_models_api_error(self, client):
        """Test model listing with API error"""
        error_response = {
            "error": {
                "message": "Invalid API key",
                "type": "authentication_error",
                "code": "invalid_api_key"
            }
        }

        with requests_mock.Mocker() as m:
            m.get("https://api.atomesus.com/v1/models", 
                  json=error_response, status_code=401)
            
            with pytest.raises(AtomesusError, match="API Error 401"):
                client.list_models()

    def test_list_models_network_error(self, client):
        """Test model listing with network error"""
        with requests_mock.Mocker() as m:
            m.get("https://api.atomesus.com/v1/models", exc=ConnectionError)
            
            with pytest.raises(AtomesusError, match="Network error"):
                client.list_models()

    def test_chat_completion_string_message(self, client):
        """Test chat completion with string message"""
        mock_response = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1716900000,
            "model": "cipher",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "Hello!"},
                "finish_reason": "stop"
            }],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 20,
                "total_tokens": 30
            },
            "system_fingerprint": "atms-fp-1"
        }

        headers = {
            "x-credit-balance-inr": "100.00",
            "x-tokens-input": "10",
            "x-tokens-output": "20"
        }

        with requests_mock.Mocker() as m:
            m.post("https://api.atomesus.com/v1/chat/completions", 
                   json=mock_response, headers=headers)
            
            result = client.chat_completion("Hello")
            assert isinstance(result, ChatCompletionResponse)
            assert result.content == "Hello!"
            assert result.billing.credit_balance_inr == "100.00"

    def test_chat_completion_message_array(self, client):
        """Test chat completion with message array"""
        mock_response = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1716900000,
            "model": "cipher",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "Response"},
                "finish_reason": "stop"
            }],
            "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            "system_fingerprint": "atms-fp-1"
        }

        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"}
        ]

        with requests_mock.Mocker() as m:
            m.post("https://api.atomesus.com/v1/chat/completions", json=mock_response)
            
            result = client.chat_completion(messages)
            assert result.content == "Response"

    def test_chat_completion_custom_model(self, client):
        """Test chat completion with custom model"""
        mock_response = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1716900000,
            "model": "custom-model",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "Test"},
                "finish_reason": "stop"
            }],
            "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            "system_fingerprint": "atms-fp-1"
        }

        with requests_mock.Mocker() as m:
            m.post("https://api.atomesus.com/v1/chat/completions", json=mock_response)
            
            result = client.chat_completion("Test", model="custom-model")
            assert result.model == "custom-model"

    def test_chat_completion_stream(self, client):
        """Test streaming chat completion - basic functionality check"""
        # Test that the method can be called (streaming mocking is complex)
        # This just ensures the method signature and basic setup works
        import requests
        with requests_mock.Mocker() as m:
            # This will fail but validates the method exists and is callable
            m.post("https://api.atomesus.com/v1/chat/completions", 
                  exc=ConnectionError)
            with pytest.raises(AtomesusError, match="Network error"):
                list(client.chat_completion_stream("Test"))

    def test_context_manager(self, api_key):
        """Test client as context manager"""
        with AtomesusClient(api_key) as client:
            assert client.api_key == api_key
        # Session should be closed after exiting context


class TestBillingInfo:
    """Test cases for BillingInfo"""

    def test_from_headers(self):
        """Test creating BillingInfo from headers"""
        headers = {
            'x-credit-balance-inr': '100.00',
            'x-credit-spent-inr': '0.50',
            'x-request-cost-inr': '0.001',
            'x-tokens-input': '10',
            'x-tokens-output': '5'
        }
        
        billing = BillingInfo.from_headers(headers)
        assert billing.credit_balance_inr == '100.00'
        assert billing.credit_spent_inr == '0.50'
        assert billing.request_cost_inr == '0.001'
        assert billing.tokens_input == '10'
        assert billing.tokens_output == '5'

    def test_from_headers_partial(self):
        """Test creating BillingInfo from partial headers"""
        headers = {
            'x-credit-balance-inr': '100.00',
            'x-tokens-input': '10'
        }
        
        billing = BillingInfo.from_headers(headers)
        assert billing.credit_balance_inr == '100.00'
        assert billing.tokens_input == '10'
        assert billing.credit_spent_inr is None