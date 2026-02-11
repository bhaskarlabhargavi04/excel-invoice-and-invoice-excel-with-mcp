import requests
import os
from dotenv import load_dotenv

load_dotenv()

token = os.getenv('BOX_DEVELOPER_TOKEN')
folder_id = os.getenv('BOX_FOLDER_ID')

headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

url = f"https://api.box.com/2.0/folders/{folder_id}/items"

print(f"Testing Box API...")
print(f"URL: {url}")
print(f"Token: {token[:10]}...")

response = requests.get(url, headers=headers)

print(f"Status Code: {response.status_code}")
print(f"Response: {response.text}")

if response.status_code == 200:
    data = response.json()
    print(f"Files found: {len(data.get('entries', []))}")
    for item in data.get('entries', []):
        if item.get('type') == 'file':
            print(f"- {item.get('name')} (ID: {item.get('id')})")
else:
    print(f"Error: {response.status_code}")
    print(response.text)