"""
Streaming example for the Atomesus Python SDK
"""
import os
from dotenv import load_dotenv
from atomesus import AtomesusClient

# Load environment variables
load_dotenv()

# Initialize client with your API key
api_key = os.getenv('ATOMESUS_API_KEY')
client = AtomesusClient(api_key)

def streaming_example():
    """Streaming chat completion example"""
    try:
        print("🌊 Streaming chat completion...\n")
        
        full_response = ""
        
        for chunk in client.chat_completion_stream(
            "Tell me a short story about a robot learning to paint."
        ):
            if chunk.done:
                print("\n\n✅ Stream completed")
                print(f"💰 Billing:")
                print(f"  Credit Balance: ₹{chunk.billing.credit_balance_inr}")
                print(f"  Request Cost: ₹{chunk.billing.request_cost_inr}")
            else:
                print(chunk.content, end='', flush=True)
                full_response += chunk.content
        
        print(f"\n\nFull response length: {len(full_response)} characters")
        
    except Exception as error:
        print(f"Error: {error}")

if __name__ == "__main__":
    streaming_example()