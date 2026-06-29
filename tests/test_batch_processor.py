import pytest
import requests_mock
from atomesus import BatchProcessor, BatchResult, BatchSummary


@pytest.fixture
def api_key():
    return "atms_sk_test12345678901234567890"


@pytest.fixture
def processor(api_key):
    return BatchProcessor(api_key, max_concurrency=2, delay_between_requests=0)


class TestBatchProcessor:
    """Test cases for BatchProcessor"""

    def test_init(self, api_key):
        """Test initialization"""
        processor = BatchProcessor(api_key, max_concurrency=3, delay_between_requests=0.2)
        assert processor.max_concurrency == 3
        assert processor.delay_between_requests == 0.2

    def test_process_batch_success(self, processor):
        """Test successful batch processing"""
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

        prompts = ["Prompt 1", "Prompt 2", "Prompt 3"]

        with requests_mock.Mocker() as m:
            m.post("https://api.atomesus.com/v1/chat/completions", json=mock_response)
            
            result = processor.process_batch(prompts)
            
            assert isinstance(result, BatchSummary)
            assert result.total == 3
            assert result.successful == 3
            assert result.failed == 0
            assert len(result.results) == 3
            assert len(result.errors) == 0

    def test_process_batch_with_errors(self, processor):
        """Test batch processing with some errors"""
        success_response = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1716900000,
            "model": "cipher",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "Success"},
                "finish_reason": "stop"
            }],
            "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            "system_fingerprint": "atms-fp-1"
        }

        error_response = {
            "error": {
                "message": "Invalid request",
                "type": "invalid_request_error",
                "code": "invalid_request"
            }
        }

        prompts = ["Prompt 1", "Prompt 2", "Prompt 3"]

        call_count = [0]

        def custom_matcher(request, context):
            call_count[0] += 1
            if call_count[0] == 2:  # Second call fails
                context.status_code = 400
                return error_response
            return success_response

        with requests_mock.Mocker() as m:
            m.post("https://api.atomesus.com/v1/chat/completions", json=custom_matcher)
            
            result = processor.process_batch(prompts)
            
            assert result.total == 3
            assert result.successful == 2
            assert result.failed == 1
            assert len(result.results) == 2
            assert len(result.errors) == 1

    def test_process_from_file_json(self, processor, tmp_path):
        """Test processing prompts from JSON file"""
        import json
        
        prompts = ["Prompt 1", "Prompt 2"]
        json_file = tmp_path / "prompts.json"
        json_file.write_text(json.dumps(prompts))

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

        with requests_mock.Mocker() as m:
            m.post("https://api.atomesus.com/v1/chat/completions", json=mock_response)
            
            result = processor.process_from_file(str(json_file))
            
            assert result.total == 2
            assert result.successful == 2

    def test_process_from_file_text(self, processor, tmp_path):
        """Test processing prompts from text file (one per line)"""
        text_file = tmp_path / "prompts.txt"
        text_file.write_text("Prompt 1\nPrompt 2\nPrompt 3")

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

        with requests_mock.Mocker() as m:
            m.post("https://api.atomesus.com/v1/chat/completions", json=mock_response)
            
            result = processor.process_from_file(str(text_file))
            
            assert result.total == 3
            assert result.successful == 3

    def test_process_from_file_not_found(self, processor):
        """Test processing from non-existent file"""
        with pytest.raises(FileNotFoundError):
            processor.process_from_file("nonexistent.json")

    def test_save_results(self, processor, tmp_path):
        """Test saving results to file"""
        # Create a mock summary
        from atomesus.client import ChatCompletionResponse, BillingInfo
        
        mock_response = ChatCompletionResponse(
            id="chatcmpl-123",
            object="chat.completion",
            created=1716900000,
            model="cipher",
            choices=[{
                "index": 0,
                "message": {"role": "assistant", "content": "Test response"},
                "finish_reason": "stop"
            }],
            usage={"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            system_fingerprint="atms-fp-1",
            billing=BillingInfo(credit_balance_inr="100.00", request_cost_inr="0.001")
        )

        result = BatchResult(success=True, data=mock_response, prompt="Test prompt")
        summary = BatchSummary(
            results=[result],
            errors=[],
            total=1,
            successful=1,
            failed=0,
            duration_seconds=1.5
        )

        output_file = tmp_path / "results.json"
        processor.save_results(summary, str(output_file))

        assert output_file.exists()
        
        import json
        saved_data = json.loads(output_file.read_text())
        assert saved_data['summary']['total'] == 1
        assert saved_data['summary']['successful'] == 1
        assert len(saved_data['results']) == 1
        assert saved_data['results'][0]['content'] == "Test response"

    def test_context_manager(self, api_key):
        """Test processor as context manager"""
        with BatchProcessor(api_key) as processor:
            assert processor.max_concurrency == 5  # default value
        # Client should be closed after exiting context