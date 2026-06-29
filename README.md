# Atomesus Python SDK

A production-ready Python SDK for the Atomesus AI API with batch processing capabilities and comprehensive testing utilities.

## Features

- ✅ **Simple API Wrapper** - Easy-to-use client for chat completions and model listing
- 🌊 **Streaming Support** - Real-time streaming responses for chat completions
- 🚀 **Batch Processing** - Process multiple prompts in parallel with concurrency control
- 💰 **Billing Tracking** - Automatic extraction of cost and token usage information
- 🧪 **Testing Suite** - Comprehensive pytest tests with 86% coverage
- 📝 **Type Hints** - Full type annotations for better IDE support
- 🔄 **Context Managers** - Automatic resource cleanup with context managers

## Installation

```bash
pip install -e .
```

For development with testing dependencies:

```bash
pip install -e ".[dev]"
```

## Configuration

1. Copy `.env.example` to `.env`
2. Add your Atomesus API key:

```bash
cp .env.example .env
# Edit .env and add: ATOMESUS_API_KEY=atms_sk_your_key_here
```

## Quick Start

### Basic Usage

```python
import os
from dotenv import load_dotenv
from atomesus import AtomesusClient

load_dotenv()

client = AtomesusClient(os.getenv('ATOMESUS_API_KEY'))

# Simple chat completion
response = client.chat_completion('Hello! How are you?')
print(response.content)

# Access billing information
print(f"Credit Balance: ₹{response.billing.credit_balance_inr}")
print(f"Tokens Used: {response.billing.tokens_input} input, {response.billing.tokens_output} output")
```

### Streaming

```python
for chunk in client.chat_completion_stream('Tell me a story'):
    if chunk.done:
        print('Stream completed!')
        print(f'Billing: {chunk.billing}')
    else:
        print(chunk.content, end='', flush=True)  # Stream text in real-time
```

### Batch Processing

```python
from atomesus import BatchProcessor

processor = BatchProcessor(
    os.getenv('ATOMESUS_API_KEY'),
    max_concurrency=5,
    delay_between_requests=0.1
)

prompts = [
    'What is the capital of France?',
    'Explain Python in one sentence.',
    'Write a haiku about coding.'
]

result = processor.process_batch(prompts)
print(f"Processed {result.successful}/{result.total} successfully")

# Save results to file
processor.save_results(result, 'results.json')
```

### Context Managers

```python
# Automatic resource cleanup
with AtomesusClient(api_key) as client:
    response = client.chat_completion('Hello!')
    print(response.content)
# Session is automatically closed

with BatchProcessor(api_key) as processor:
    result = processor.process_batch(['Prompt 1', 'Prompt 2'])
    print(f"Processed {result.successful} successfully")
# Client session is automatically closed
```

## API Reference

### AtomesusClient

#### Constructor
```python
AtomesusClient(api_key: str, base_url: str = "https://api.atomesus.com")
```

#### Methods

- **`list_models() -> Dict[str, Any]`** - Get available models
- **`chat_completion(messages: Union[str, List[Dict[str, str]]], model: str = "cipher", **kwargs) -> ChatCompletionResponse`** - Non-streaming chat completion
- **`chat_completion_stream(messages: Union[str, List[Dict[str, str]]], model: str = "cipher", **kwargs) -> Iterator[StreamChunk]`** - Streaming chat completion
- **`close() -> None`** - Close the HTTP session

### BatchProcessor

#### Constructor
```python
BatchProcessor(api_key: str, max_concurrency: int = 5, delay_between_requests: float = 0.1)
```

#### Methods

- **`process_batch(prompts: List[Union[str, List[Dict[str, str]]]], model: str = "cipher", **kwargs) -> BatchSummary`** - Process multiple prompts in parallel
- **`process_from_file(file_path: str, model: str = "cipher", **kwargs) -> BatchSummary`** - Load prompts from file and process
- **`save_results(summary: BatchSummary, output_path: str) -> None`** - Save batch results to JSON file
- **`close() -> None`** - Close the underlying client

## Examples

Run the example scripts:

```bash
# Basic usage
python examples/basic_usage.py

# Streaming example
python examples/streaming.py

# Batch processing
python examples/batch_processing.py

# Context manager usage
python examples/context_manager.py
```

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run tests with coverage
pytest --cov=atomesus --cov-report=term-missing

# Run specific test file
pytest tests/test_client.py

# Run with verbose output
pytest -v
```

## Test Coverage

```
Name                              Stmts   Miss  Cover   Missing
---------------------------------------------------------------
src/atomesus/__init__.py              4      0   100%
src/atomesus/batch_processor.py      69      2    97%   79, 149
src/atomesus/client.py              124     25    80%   45, 166-167, 203-228, 231, 250
---------------------------------------------------------------
TOTAL                               197     27    86%
```

## Billing Information

All API responses include billing information:

- `credit_balance_inr` - Remaining balance after request
- `credit_spent_inr` - Total lifetime spend
- `request_cost_inr` - Cost of this specific request
- `tokens_input` - Number of input tokens used
- `tokens_output` - Number of output tokens generated

## Error Handling

The SDK provides clear error messages:

```python
try:
    await client.chat_completion('Hello')
except AtomesusError as error:
    print(f"Error: {error.message}")
    print(f"Error type: {error.error_type}")
    print(f"Error code: {error.error_code}")
```

## API Key Format

API keys must:
- Start with `atms_sk_`
- Be at least 20 characters long
- Be kept secure (use environment variables)

## Pricing

- Input: ₹25 per 1M tokens
- Output: ₹100 per 1M tokens

## Project Structure

```
atomesus-sdk-python/
├── src/
│   └── atomesus/
│       ├── __init__.py
│       ├── client.py          # Main SDK client
│       └── batch_processor.py # Batch processing utility
├── examples/
│   ├── basic_usage.py
│   ├── streaming.py
│   ├── batch_processing.py
│   └── context_manager.py
├── tests/
│   ├── test_client.py
│   └── test_batch_processor.py
├── pyproject.toml
├── README.md
└── .env.example
```

## Python Version Support

- Python 3.8+
- Tested on Python 3.13

## License

ISC