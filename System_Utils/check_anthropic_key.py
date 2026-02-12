import requests
import json

# The key you provided
api_key = "INSERT_YOUR_API_KEY_HERE"

url = "https://api.anthropic.com/v1/messages"
headers = {
    "x-api-key": api_key,
    "anthropic-version": "2023-06-01",
    "content-type": "application/json"
}
data = {
    "model": "claude-3-haiku-20240307", 
    "max_tokens": 10,
    "messages": [
        {"role": "user", "content": "Hello"}
    ]
}

print(f"Checking API Key...")

try:
    response = requests.post(url, headers=headers, json=data)
    if response.status_code == 200:
        print("✅ API Key is WORKING.")
        print("Response sample:", response.json()['content'][0]['text'])
    else:
        print(f"❌ API Key is NOT working. Status Code: {response.status_code}")
        print("Error message:", response.text)
except Exception as e:
    print(f"An error occurred: {e}")
