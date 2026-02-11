from boxsdk import Client
from boxsdk.auth.oauth2 import OAuth2
from dotenv import load_dotenv
import os

load_dotenv()

try:
    auth = OAuth2(
        client_id=os.getenv('BOX_CLIENT_ID'),
        client_secret=os.getenv('BOX_CLIENT_SECRET'),
        access_token=os.getenv('BOX_DEVELOPER_TOKEN')
    )
    
    client = Client(auth)
    folder_id = os.getenv('BOX_FOLDER_ID')
    
    print(f"Testing Box connection...")
    print(f"Folder ID: {folder_id}")
    
    folder = client.folder(folder_id)
    items = folder.get_items()
    
    print("Files in Box folder:")
    for item in items:
        if item.type == 'file':
            print(f"- {item.name} (ID: {item.id}, Size: {item.size})")
    
    print("Box connection successful!")
    
except Exception as e:
    print(f"Box connection failed: {e}")