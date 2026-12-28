import os
import json
import io
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google import genai

# Environment variables (from GitHub Secrets)
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
GDRIVE_FOLDER_ID = os.environ["GDRIVE_FOLDER_ID"]
GDRIVE_CREDENTIALS = json.loads(os.environ["GDRIVE_CREDENTIALS"])

# Initialize Gemini Client
client = genai.Client(api_key=GEMINI_API_KEY)

# Initialize Google Drive Service
creds = service_account.Credentials.from_service_account_info(
    GDRIVE_CREDENTIALS, scopes=["https://www.googleapis.com/auth/drive.readonly"]
)
drive_service = build("drive", "v3", credentials=creds)

# Track processed files
PROCESSED_LOG = "processed.txt"
processed_files = set()
if os.path.exists(PROCESSED_LOG):
    with open(PROCESSED_LOG, "r") as f:
        processed_files = set(line.strip() for line in f if line.strip())

# Ensure output directory exists
os.makedirs("output", exist_ok=True)

# Search for PDF files in the folder
query = f"'{GDRIVE_FOLDER_ID}' in parents and mimeType='application/pdf' and trashed=false"
results = drive_service.files().list(q=query, fields="files(id, name)").execute()
files = results.get("files", [])

if not files:
    print("No PDF files found in the folder.")
else:
    for file in files:
        file_id = file["id"]
        file_name = file["name"]

        if file_id in processed_files:
            print(f"Skipping already processed file: {file_name}")
            continue

        print(f"Processing: {file_name}...")
        local_pdf = "temp.pdf"

        # Download PDF from Drive
        request = drive_service.files().get_media(fileId=file_id)
        with io.FileIO(local_pdf, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()

        # Upload PDF to Gemini API and process
        uploaded_file = client.files.upload(file=local_pdf)
        prompt = (
            "You are an expert Sri Lankan A/L Economics tutor. "
            "Read this PDF thoroughly and extract all key concepts, questions, or summaries "
            "in clear, structured Sinhala. Output the result as a clean JSON object."
        )
        response = client.models.generate_content(
            model=model="gemini-3.5-flash-lite",

            contents=[uploaded_file, prompt]
        )

        # Save output
        safe_name = file_name.replace(" ", "_").replace(".pdf", "")
        out_path = os.path.join("output", f"{safe_name}.md")
        with open(out_path, "w", encoding="utf-8") as out_f:
            out_f.write(response.text)

        # Clean up temp files
        client.files.delete(name=uploaded_file.name)
        if os.path.exists(local_pdf):
            os.remove(local_pdf)

        # Mark as processed
        with open(PROCESSED_LOG, "a") as f:
            f.write(f"{file_id}\n")

        print(f"Successfully saved output to {out_path}")
