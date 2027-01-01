import os
import json
import io
import time
import re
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
    GDRIVE_CREDENTIALS, scopes=["[https://www.googleapis.com/auth/drive.readonly](https://www.googleapis.com/auth/drive.readonly)"]
)
drive_service = build("drive", "v3", credentials=creds)

# Track processed files
PROCESSED_LOG = "processed.txt"
processed_files = set()
if os.path.exists(PROCESSED_LOG):
    with open(PROCESSED_LOG, "r", encoding="utf-8") as f:
        processed_files = set(line.strip() for line in f if line.strip())

# Ensure output directory exists
os.makedirs("output", exist_ok=True)


def clean_json_text(text: str) -> str:
    """Remove accidental markdown code fences from Gemini output."""
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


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

        # Upload PDF to Gemini API
        uploaded_file = client.files.upload(file=local_pdf)

        if "mcq" in file_name.lower():
            prompt = (
                "You are an expert Sri Lankan A/L Economics teacher. "
                "Read this MCQ PDF thoroughly (including any marking scheme at the end) "
                "and extract EVERY question in clear, accurate Sinhala.\n"
                "IMPORTANT RULES:\n"
                "1. If a question contains a table in the options (e.g. Price | Market Situation), "
                "DO NOT put it as a broken list in 'question'. Put each row cleanly inside 'options' "
                "separated by ' | ', e.g. 'රු. 40 සිට රු. 50ට ඉහළ නඟී | හිඟය ඉවත් වේ', "
                "and include 'table_headers': ['මිල', 'ප්‍රමාණය']. If not a table, set 'table_headers': [].\n"
                "2. If a question has a graph/diagram (e.g. Demand & Supply curves, price ceiling/floor, shifts), "
                "generate a clean, accurate inline SVG code (<svg viewBox='0 0 320 200'>...</svg>) showing the axes, "
                "curves (D, S), labels, and values, and put it inside 'diagram_svg'. Otherwise set 'diagram_svg': ''.\n"
                "3. Always use the marking scheme at the end of the PDF for the exact 'answer' number array (e.g. [3]).\n"
                "Return ONLY a valid JSON array (no markdown backticks) where each object has:\n"
                "{\n"
                '  "id": "m2024_u3_q12",\n'
                '  "year": "2024",\n'
                '  "number": 12,\n'
                '  "competency": "3.1 මිල පාලනය",\n'
                '  "question": "ප්‍රශ්නය සම්පූර්ණයෙන් (වගුව හෝ [ ] list නැතුව)",\n'
                '  "diagram_svg": "<svg viewBox=\'0 0 320 200\'>...</svg>",\n'
                '  "table_headers": ["මිල", "ප්‍රමාණය"],\n'
                '  "options": ["රු. 60 සිට රු. 40ට පහළ බසී | හිඟය ඉවත් වේ", "..."],\n'
                '  "answer": [3],\n'
                '  "theory_note": "අදාළ කෙටි සිද්ධාන්තය",\n'
                '  "exam_trap": "වරද්දගන්න පුළුවන් තැන",\n'
                '  "explanation": "නිවැරදි පිළිතුර සඳහා පැහැදිලි කිරීම"\n'
                "}"
            )
        else:
            prompt = (
                "You are an expert Sri Lankan A/L Economics teacher writing a complete, exam-ready textbook. "
                "Read this PDF thoroughly and extract EVERY SINGLE detail, concept, definition, characteristic, "
                "comparison, formula, diagram explanation, and example in clear, detailed Sinhala. "
                "Do NOT summarize briefly or skip anything — treat this as a full study guide so a student "
                "can score an 'A' solely from this output.\n\n"
                "Return ONLY a valid JSON object matching this exact structure (no markdown backticks):\n"
                "{\n"
                '  "chapter": "01",\n'
                '  "title": "පාඩමේ සම්පූර්ණ නම",\n'
                '  "sections": [\n'
                "    {\n"
                '      "section_number": "1.1",\n'
                '      "title": "උප-පාඩමේ නම",\n'
                '      "concepts": [\n'
                "        {\n"
                '          "name": "සංකල්පයේ නම",\n'
                '          "definition": "පැහැදිලි, නිවැරදි සිංහල නිර්වචනය",\n'
                '          "detailed_notes": ["කරුණ 1", "කරුණ 2", "විභාගයට වැදගත් ලක්ෂණ"],\n'
                '          "examples": ["ප්‍රායෝගික උදාහරණය 1", "උදාහරණය 2"]\n'
                "        }\n"
                "      ]\n"
                "    }\n"
                "  ]\n"
                "}"
            )

        response = None
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=[uploaded_file, prompt],
                )
                break
            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {e}")
                if attempt < 2:
                    time.sleep(15)
                else:
                    raise

        # Save output as JSON
        safe_name = file_name.replace(" ", "_").replace(".pdf", "")
        out_path = os.path.join("output", f"{safe_name}.json")
        cleaned_output = clean_json_text(response.text)
        with open(out_path, "w", encoding="utf-8") as out_f:
            out_f.write(cleaned_output)

        # Clean up temp files
        client.files.delete(name=uploaded_file.name)
        if os.path.exists(local_pdf):
            os.remove(local_pdf)

        # Mark as processed
        with open(PROCESSED_LOG, "a", encoding="utf-8") as f:
            f.write(f"{file_id}\n")

        print(f"Successfully saved output to {out_path}")
