"""
Basic usage example for the Atomesus Python SDK
"""
import os
from dotenv import load_dotenv
from atomesus import AtomesusClient

# Load environment variables
load_dotenv()

# Initialize client with your API key
api_key = os.getenv('ATOMESUS_API_KEY')
client = AtomesusClient(api_key)

def basic_example():
    """Basic chat completion example"""
    try:
        print("🔍 Listing available models...")
        models = client.list_models()
        print(f"Available models: {models}")
        
        print("\n💬 Sending a chat completion request...")
        response = client.chat_completion(
            "Hello! Can you introduce yourself in one sentence?"
        )
        
        print(f"Response: {response.content}")
        print(f"\n💰 Billing information:")
        print(f"  Credit Balance: ₹{response.billing.credit_balance_inr}")
        print(f"  Request Cost: ₹{response.billing.request_cost_inr}")
        print(f"  Tokens Input: {response.billing.tokens_input}")
        print(f"  Tokens Output: {response.billing.tokens_output}")
        
    except Exception as error:
        print(f"Error: {error}")

if __name__ == "__main__":
    basic_example()