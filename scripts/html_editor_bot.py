import os
import sys
import google.generativeai as genai

# 1. API Key එක සහ User ගේ edit request එක ලබාගැනීම
api_key = os.environ.get("GEMINI_API_KEY")
instruction = os.environ.get("EDIT_INSTRUCTION", "").strip()

if not api_key or not instruction:
    print("Error: GEMINI_API_KEY හෝ EDIT_INSTRUCTION එක නෑ.")
    sys.exit(1)

genai.configure(api_key=api_key)
model = genai.GenerativeModel("gemini-3.5-flash-lite")


# 2. දැනට තියෙන index-v2.html එක කියවීම
file_path = "index.html"

with open(file_path, "r", encoding="utf-8") as f:
    current_html = f.read()

# 3. Gemini ට දෙන prompt එක
prompt = f"""
You are an expert web developer. Edit the provided HTML file based strictly on the user's instruction.
Do NOT remove existing features, styles, or scripts unless asked.
Return ONLY the complete updated HTML code. No markdown backticks (```html), no explanations.

Instruction: {instruction}

Current HTML:
{current_html}
"""

response = model.generate_content(prompt)
updated_html = response.text.strip()

# අනවශ්‍ය markdown backticks ආවොත් අයින් කිරීම
if updated_html.startswith("```"):
    lines = updated_html.splitlines()
    if lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].startswith("```"):
        lines = lines[:-1]
    updated_html = "\n".join(lines).strip()

# 4. අලුත් HTML එක ආපහු file එකට save කිරීම
if "<html" in updated_html.lower() and "</html>" in updated_html.lower():
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(updated_html)
    print("Success: index-v2.html updated!")
else:
    print("Error: Gemini output does not look like valid HTML.")
    sys.exit(1)
