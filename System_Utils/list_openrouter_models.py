import requests
import json

api_key = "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"
url = "https://openrouter.ai/api/v1/models"
headers = {"Authorization": f"Bearer {api_key}"}

print("Fetching available models...")
try:
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        models = response.json()['data']
        # Filter for ANY free model
        all_free = [m['id'] for m in models if 'free' in m['id'].lower()]
        print("Found ALL Free Models:")
        for m in all_free:
            print(f"- {m}")
            
        # Also check for exact match of user request
        requested = "deepseek/deepseek-r1-0528:free"
        if requested in [m['id'] for m in models]:
            print(f"\n✅ The requested model '{requested}' VALID and available.")
        else:
            print(f"\n❌ The requested model '{requested}' was NOT found in the list.")
    else:
        print(f"Error fetching models: {response.status_code}")
except Exception as e:
    print(f"Error: {e}")
