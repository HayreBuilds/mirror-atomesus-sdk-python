"""
Batch processing example for the Atomesus Python SDK
"""
import os
from dotenv import load_dotenv
from atomesus import BatchProcessor

# Load environment variables
load_dotenv()

# Initialize batch processor with your API key
api_key = os.getenv('ATOMESUS_API_KEY')
processor = BatchProcessor(
    api_key,
    max_concurrency=3,
    delay_between_requests=0.2
)

def batch_example():
    """Batch processing example"""
    prompts = [
        "What is the capital of France?",
        "Explain quantum computing in one sentence.",
        "Write a haiku about programming.",
        "What are the primary colors?",
        "Define artificial intelligence."
    ]

    try:
        print(f"🚀 Processing {len(prompts)} prompts in parallel...\n")
        
        result = processor.process_batch(prompts)
        
        print(f"✅ Batch processing completed in {result.duration_seconds:.2f} seconds")
        print(f"📊 Results:")
        print(f"  - Total: {result.total}")
        print(f"  - Successful: {result.successful}")
        print(f"  - Failed: {result.failed}")

        print(f"\n💬 Successful responses:")
        for item in result.results:
            print(f"\n  Prompt: \"{item.prompt}\"")
            print(f"  Response: {item.data.content}")

        if result.errors:
            print(f"\n❌ Errors:")
            for item in result.errors:
                print(f"  Prompt: \"{item.prompt}\"")
                print(f"  Error: {item.error}")

        # Save results to file
        processor.save_results(result, 'batch_results.json')
        print(f"\n💾 Results saved to batch_results.json")

    except Exception as error:
        print(f"Error: {error}")

if __name__ == "__main__":
    batch_example()