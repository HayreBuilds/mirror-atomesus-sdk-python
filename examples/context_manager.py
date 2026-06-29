"""
Context manager example for proper resource cleanup
"""
import os
from dotenv import load_dotenv
from atomesus import AtomesusClient, BatchProcessor

# Load environment variables
load_dotenv()

api_key = os.getenv('ATOMESUS_API_KEY')

def context_manager_example():
    """Example using context managers for automatic cleanup"""
    
    # Using AtomesusClient as context manager
    print("Using AtomesusClient with context manager:")
    with AtomesusClient(api_key) as client:
        try:
            response = client.chat_completion("Say hello!")
            print(f"Response: {response.content}")
        except Exception as error:
            print(f"Error: {error}")
    # Session is automatically closed here
    
    # Using BatchProcessor as context manager
    print("\nUsing BatchProcessor with context manager:")
    with BatchProcessor(api_key, max_concurrency=2) as processor:
        try:
            result = processor.process_batch(["Prompt 1", "Prompt 2"])
            print(f"Processed {result.successful}/{result.total} successfully")
        except Exception as error:
            print(f"Error: {error}")
    # Client session is automatically closed here

if __name__ == "__main__":
    context_manager_example()