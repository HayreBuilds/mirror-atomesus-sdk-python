import asyncio
import time
from typing import List, Dict, Any, Optional, Union
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
from dataclasses import dataclass

from .client import AtomesusClient, ChatCompletionResponse, AtomesusError


@dataclass
class BatchResult:
    """Result from batch processing"""
    success: bool
    data: Optional[ChatCompletionResponse] = None
    error: Optional[str] = None
    prompt: Optional[Union[str, List[Dict[str, str]]]] = None


@dataclass
class BatchSummary:
    """Summary of batch processing results"""
    results: List[BatchResult]
    errors: List[BatchResult]
    total: int
    successful: int
    failed: int
    duration_seconds: float


class BatchProcessor:
    """Process multiple prompts in parallel with concurrency control"""

    def __init__(
        self,
        api_key: str,
        max_concurrency: int = 5,
        delay_between_requests: float = 0.1
    ):
        """
        Initialize the batch processor
        
        Args:
            api_key: Your Atomesus API key
            max_concurrency: Maximum number of concurrent requests (default: 5)
            delay_between_requests: Delay between requests in seconds (default: 0.1)
        """
        self.client = AtomesusClient(api_key)
        self.max_concurrency = max_concurrency
        self.delay_between_requests = delay_between_requests

    def process_batch(
        self,
        prompts: List[Union[str, List[Dict[str, str]]]],
        model: str = "cipher",
        **kwargs
    ) -> BatchSummary:
        """
        Process multiple prompts in parallel with concurrency control
        
        Args:
            prompts: List of prompts (strings or message arrays)
            model: Model to use for all requests (default: "cipher")
            **kwargs: Additional parameters to pass to each request
            
        Returns:
            BatchSummary with results and statistics
        """
        results = []
        errors = []
        start_time = time.time()

        def process_single_prompt(index: int, prompt: Union[str, List[Dict[str, str]]]) -> BatchResult:
            """Process a single prompt with delay handling"""
            try:
                # Add delay between requests to avoid rate limiting
                if index > 0 and self.delay_between_requests > 0:
                    time.sleep(self.delay_between_requests)

                response = self.client.chat_completion(prompt, model=model, **kwargs)
                return BatchResult(
                    success=True,
                    data=response,
                    prompt=prompt
                )
            except AtomesusError as e:
                return BatchResult(
                    success=False,
                    error=str(e),
                    prompt=prompt
                )

        # Process prompts in parallel with ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=self.max_concurrency) as executor:
            # Submit all tasks
            future_to_index = {
                executor.submit(process_single_prompt, i, prompt): i
                for i, prompt in enumerate(prompts)
            }

            # Collect results as they complete
            for future in as_completed(future_to_index):
                result = future.result()
                if result.success:
                    results.append(result)
                else:
                    errors.append(result)

        duration = time.time() - start_time

        return BatchSummary(
            results=results,
            errors=errors,
            total=len(prompts),
            successful=len(results),
            failed=len(errors),
            duration_seconds=duration
        )

    def process_from_file(
        self,
        file_path: str,
        model: str = "cipher",
        **kwargs
    ) -> BatchSummary:
        """
        Process prompts from a file (JSON or text)
        
        Args:
            file_path: Path to file containing prompts
            model: Model to use for all requests (default: "cipher")
            **kwargs: Additional parameters to pass to each request
            
        Returns:
            BatchSummary with results and statistics
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        content = path.read_text(encoding='utf-8')

        # Try to parse as JSON first
        try:
            prompts = json.loads(content)
            if not isinstance(prompts, list):
                raise ValueError("JSON must contain an array of prompts")
        except json.JSONDecodeError:
            # Treat as text file with one prompt per line
            prompts = [line.strip() for line in content.split('\n') if line.strip()]

        return self.process_batch(prompts, model=model, **kwargs)

    def save_results(self, summary: BatchSummary, output_path: str) -> None:
        """
        Save batch results to a JSON file
        
        Args:
            summary: BatchSummary from process_batch
            output_path: Path where to save the results
        """
        output_data = {
            'summary': {
                'total': summary.total,
                'successful': summary.successful,
                'failed': summary.failed,
                'duration_seconds': summary.duration_seconds
            },
            'results': [
                {
                    'prompt': result.prompt,
                    'content': result.data.content if result.data else None,
                    'usage': result.data.usage if result.data else None,
                    'billing': {
                        'credit_balance_inr': result.data.billing.credit_balance_inr,
                        'request_cost_inr': result.data.billing.request_cost_inr,
                        'tokens_input': result.data.billing.tokens_input,
                        'tokens_output': result.data.billing.tokens_output,
                    } if result.data else None
                }
                for result in summary.results
            ],
            'errors': [
                {
                    'prompt': error.prompt,
                    'error': error.error
                }
                for error in summary.errors
            ]
        }

        Path(output_path).write_text(json.dumps(output_data, indent=2), encoding='utf-8')

    def close(self) -> None:
        """Close the underlying client"""
        self.client.close()

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()