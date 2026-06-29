import requests
import json
from typing import Optional, List, Dict, Any, Union
from dataclasses import dataclass


@dataclass
class BillingInfo:
    """Billing information from API response headers"""
    credit_balance_inr: Optional[str] = None
    credit_spent_inr: Optional[str] = None
    request_cost_inr: Optional[str] = None
    tokens_input: Optional[str] = None
    tokens_output: Optional[str] = None

    @classmethod
    def from_headers(cls, headers: Dict[str, str]) -> 'BillingInfo':
        """Create BillingInfo from response headers"""
        return cls(
            credit_balance_inr=headers.get('x-credit-balance-inr'),
            credit_spent_inr=headers.get('x-credit-spent-inr'),
            request_cost_inr=headers.get('x-request-cost-inr'),
            tokens_input=headers.get('x-tokens-input'),
            tokens_output=headers.get('x-tokens-output')
        )


@dataclass
class ChatCompletionResponse:
    """Response from chat completion API"""
    id: str
    object: str
    created: int
    model: str
    choices: List[Dict[str, Any]]
    usage: Dict[str, int]
    system_fingerprint: str
    billing: BillingInfo

    @property
    def content(self) -> str:
        """Get the main response content"""
        if self.choices and len(self.choices) > 0:
            return self.choices[0].get('message', {}).get('content', '')
        return ''


@dataclass
class StreamChunk:
    """A chunk from streaming response"""
    content: str
    done: bool
    billing: Optional[BillingInfo] = None


class AtomesusError(Exception):
    """Base exception for Atomesus API errors"""
    def __init__(self, message: str, error_type: str = None, error_code: str = None):
        self.message = message
        self.error_type = error_type
        self.error_code = error_code
        super().__init__(message)


class AtomesusClient:
    """Client for interacting with the Atomesus AI API"""

    def __init__(self, api_key: str, base_url: str = "https://api.atomesus.com"):
        """
        Initialize the Atomesus client
        
        Args:
            api_key: Your Atomesus API key (must start with 'atms_sk_')
            base_url: Base URL for the API (default: https://api.atomesus.com)
        
        Raises:
            ValueError: If API key is invalid or missing
        """
        if not api_key:
            raise ValueError("API key is required")
        
        if not api_key.startswith('atms_sk_'):
            raise ValueError("Invalid API key format. Must start with 'atms_sk_'")
        
        if len(api_key) < 20:
            raise ValueError("Invalid API key length. Must be at least 20 characters")
        
        self.api_key = api_key
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        })

    def list_models(self) -> Dict[str, Any]:
        """
        List available models
        
        Returns:
            Dictionary containing model information
            
        Raises:
            AtomesusError: If the API request fails
        """
        url = f"{self.base_url}/v1/models"
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            self._handle_error(e)
        except requests.exceptions.RequestException as e:
            raise AtomesusError(f"Network error: {str(e)}")

    def chat_completion(
        self,
        messages: Union[str, List[Dict[str, str]]],
        model: str = "cipher",
        **kwargs
    ) -> ChatCompletionResponse:
        """
        Create a chat completion (non-streaming)
        
        Args:
            messages: Either a string prompt or list of message dicts
            model: Model to use (default: "cipher")
            **kwargs: Additional parameters to pass to the API
            
        Returns:
            ChatCompletionResponse with the AI response and billing info
            
        Raises:
            AtomesusError: If the API request fails
        """
        # Convert string to message format
        if isinstance(messages, str):
            messages = [{"role": "user", "content": messages}]
        
        payload = {
            "model": model,
            "messages": messages,
            **kwargs
        }
        
        url = f"{self.base_url}/v1/chat/completions"
        try:
            response = self.session.post(url, json=payload)
            response.raise_for_status()
            
            data = response.json()
            billing = BillingInfo.from_headers(response.headers)
            
            return ChatCompletionResponse(
                id=data['id'],
                object=data['object'],
                created=data['created'],
                model=data['model'],
                choices=data['choices'],
                usage=data['usage'],
                system_fingerprint=data.get('system_fingerprint', ''),
                billing=billing
            )
        except requests.exceptions.HTTPError as e:
            self._handle_error(e)
        except requests.exceptions.RequestException as e:
            raise AtomesusError(f"Network error: {str(e)}")

    def chat_completion_stream(
        self,
        messages: Union[str, List[Dict[str, str]]],
        model: str = "cipher",
        **kwargs
    ) -> StreamChunk:
        """
        Create a streaming chat completion
        
        Args:
            messages: Either a string prompt or list of message dicts
            model: Model to use (default: "cipher")
            **kwargs: Additional parameters to pass to the API
            
        Yields:
            StreamChunk objects with content and completion status
            
        Raises:
            AtomesusError: If the API request fails
        """
        # Convert string to message format
        if isinstance(messages, str):
            messages = [{"role": "user", "content": messages}]
        
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            **kwargs
        }
        
        url = f"{self.base_url}/v1/chat/completions"
        try:
            response = self.session.post(url, json=payload, stream=True)
            response.raise_for_status()
            
            billing = None
            
            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8').strip()
                    
                    if line == 'data: [DONE]':
                        billing = BillingInfo.from_headers(response.headers)
                        yield StreamChunk(content='', done=True, billing=billing)
                        return
                    
                    if line.startswith('data: '):
                        try:
                            data = line[6:]  # Remove 'data: ' prefix
                            chunk = json.loads(data)
                            
                            if chunk.get('choices') and len(chunk['choices']) > 0:
                                delta = chunk['choices'][0].get('delta', {})
                                content = delta.get('content', '')
                                if content:
                                    yield StreamChunk(content=content, done=False)
                        except (json.JSONDecodeError, KeyError):
                            # Skip invalid JSON or malformed chunks
                            pass
                            
        except requests.exceptions.HTTPError as e:
            self._handle_error(e)
        except requests.exceptions.RequestException as e:
            raise AtomesusError(f"Network error: {str(e)}")

    def _handle_error(self, error: requests.exceptions.HTTPError) -> None:
        """Handle HTTP errors from the API"""
        try:
            error_data = error.response.json()
            error_info = error_data.get('error', {})
            message = error_info.get('message', error.response.text)
            error_type = error_info.get('type')
            error_code = error_info.get('code')
            
            raise AtomesusError(
                f"API Error {error.response.status_code}: {message}",
                error_type=error_type,
                error_code=error_code
            )
        except (json.JSONDecodeError, AttributeError):
            raise AtomesusError(f"API Error {error.response.status_code}: {error.response.text}")

    def close(self) -> None:
        """Close the session"""
        self.session.close()

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()