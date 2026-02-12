import sys
import os
import time

# Add skill path to allows importing the client
# distinct from the root file (which we will delete)
skill_path = os.path.join(os.getcwd(), '.agent', 'skills', 'free-llm', 'scripts')
if skill_path not in sys.path:
    sys.path.append(skill_path)

from openrouter_client import OpenRouterFreeClient

def test_free_models():
    print("🚀 Initializing OpenRouter Free Client...")
    client = OpenRouterFreeClient()
    
    # Prompt relating to trading to verify relevance
    messages = [
        {"role": "user", "content": "What is 'slippage' in trading?"}
    ]

    print("📨 Sending request (auto-retry enabled)...")
    start_time = time.time()
    
    try:
        result = client.chat_completion(messages)
        content = result['choices'][0]['message']['content']
        model_used = result.get('model', 'unknown')
        
        duration = time.time() - start_time
        print(f"\n✅ Success! (took {duration:.2f}s)")
        print(f"🤖 Model used: {model_used}\n")
        print("-" * 40)
        print(content)
        print("-" * 40)
        
    except Exception as e:
        print(f"\n❌ Failed after trying all models: {e}")

if __name__ == "__main__":
    test_free_models()
