import os
import io
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

# Econ_Bot_Inbox Folder ID
FOLDER_ID = '1x9uJTFRrecnxGH6F7he2_ctjBq-13xRt'
OUTPUT_DIR = 'raw_inbox'

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # GitHub Secret එකෙන් Service Account Key එක ගැනීම
    creds_json = os.environ.get('GDRIVE_SERVICE_ACCOUNT_JSON')
    if not creds_json:
        print("Error: GDRIVE_SERVICE_ACCOUNT_JSON secret not found!")
        return

    creds_info = json.loads(creds_json)
    creds = service_account.Credentials.from_service_account_info(
        creds_info, scopes=['https://www.googleapis.com/auth/drive.readonly']
    )
    service = build('drive', 'v3', credentials=creds)

    # Folder එක ඇතුළේ තියෙන files ලැයිස්තුව ගැනීම
    results = service.files().list(
        q=f"'{FOLDER_ID}' in parents and trashed = false",
        fields="files(id, name, mimeType)"
    ).execute()
    items = results.get('files', [])

    if not items:
        print("No files found in Econ_Bot_Inbox.")
        return

    for item in items:
        file_id = item['id']
        file_name = item['name']
        file_path = os.path.join(OUTPUT_DIR, file_name)
        
        print(f"Downloading: {file_name} ...")
        request = service.files().get_media(fileId=file_id)
        with io.FileIO(file_path, 'wb') as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()
        print(f"Saved to {file_path}")

if __name__ == '__main__':
    main()
