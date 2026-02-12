import requests
import json

api_key = "INSERT_YOUR_API_KEY_HERE"

url = "https://openrouter.ai/api/v1/chat/completions"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
    # "HTTP-Referer": "https://your-site.com", # Optional for OpenRouter
    # "X-Title": "API Check" # Optional for OpenRouter
}
data = {
    "model": "deepseek/deepseek-r1-0528:free",
    "messages": [
        {"role": "user", "content": "Hello, are you working?"}
    ]
}

print(f"Checking OpenRouter API Key...")

try:
    response = requests.post(url, headers=headers, json=data)
    
    if response.status_code == 200:
        print("✅ API Key is WORKING.")
        try:
            content = response.json()['choices'][0]['message']['content']
            print(f"Response: {content}")
        except:
            print("Response JSON (unexpected format):", response.text)
    else:
        print(f"❌ API Key is NOT working. Status Code: {response.status_code}")
        print("Error message:", response.text)
except Exception as e:
    print(f"An error occurred: {e}")
