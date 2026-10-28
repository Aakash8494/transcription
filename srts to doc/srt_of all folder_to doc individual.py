import os
import re
import glob
import requests
from google import genai
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_LINE_SPACING
from dotenv import load_dotenv

# ================= CONFIGURATION =================
load_dotenv()

LLM_CHOICE = os.getenv("LLM_CHOICE", "gemini").lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash") 

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")

# Set your target directory path here
TARGET_DIRECTORY = "/Users/aakashjadhav/Documents/arpitbhayani__system-design-for-beginners/1"
# =================================================

SYSTEM_PROMPT = """
Act as an expert text formatter.
You will be provided with a text file containing a video Title and its raw transcript.
Process the provided text using these strict rules:

Title First:
Extract the "Title" from the top of the provided text file and place it at the very beginning of your output.
Leave a blank line before starting the transcript content.

Group & Headings:
Group the sentences into logical sections when a new idea begins.
Add a short, relevant heading above each section.

Strictly Verbatim:
Keep the exact spoken words.
Do not add, delete, or summarize anything from the main transcript.

Hindi to Hinglish:
Transliterate all Hindi script (Devanagari) into Hinglish.
The final output must use 100% English alphabets.

Bold Keywords:
Bold important keywords or phrases to make the text scannable.

No Fluff:
Output ONLY the final formatted text.
Do not add greetings, introductory remarks, or concluding commentary.
"""

def sanitize_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "", name).strip()

def natural_sort_key(s):
    """Sorts strings containing numbers logically (e.g., 2 before 10)."""
    return [int(text) if text.isdigit() else text.lower() for text in re.split(r'(\d+)', s)]

def parse_srt(filepath):
    """Reads an SRT file and strips timestamps, numbering, and empty lines."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except UnicodeDecodeError:
        with open(filepath, 'r', encoding='latin-1') as f:
            lines = f.readlines()

    text_parts = []
    for line in lines:
        line = line.strip()
        if re.match(r'^\d+$', line):
            continue
        if re.match(r'^\d{2}:\d{2}:\d{2},\d{3} --> \d{2}:\d{2}:\d{2},\d{3}$', line):
            continue
        if not line:
            continue
        text_parts.append(line)
        
    return " ".join(text_parts)

def format_with_gemini(title, transcript):
    if not GEMINI_API_KEY:
        print("Error: GEMINI_API_KEY environment variable not set.")
        return ""
        
    print(f"Processing with Gemini ({GEMINI_MODEL})...")
    client = genai.Client(api_key=GEMINI_API_KEY)
    user_content = f"Title: {title}\n\nTranscript:\n{transcript}"
    full_prompt = f"{SYSTEM_PROMPT}\n\n{user_content}"
    
    try:
        response = client.models.generate_content(model=GEMINI_MODEL, contents=full_prompt)
        return response.text
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return ""

def format_with_local_llm(title, transcript):
    print(f"Processing with Local LLM ({OLLAMA_MODEL})...")
    user_content = f"Title: {title}\n\nTranscript:\n{transcript}"
    full_prompt = f"{SYSTEM_PROMPT}\n\n{user_content}"
    payload = {"model": OLLAMA_MODEL, "prompt": full_prompt, "stream": False}
    
    try:
        response = requests.post(OLLAMA_URL, json=payload)
        response.raise_for_status()
        return response.json().get("response", "")
    except requests.exceptions.RequestException as e:
        print(f"Error connecting to local LLM: {e}")
        return ""

def init_word_doc():
    doc = Document()
    section = doc.sections[0]
    
    # Calculate 35% right margin based on page width
    page_width_inches = section.page_width.inches
    right_margin = page_width_inches * 0.35
    
    section.top_margin = Inches(0.5)
    section.bottom_margin = Inches(0.5)
    section.left_margin = Inches(0.5)
    section.right_margin = Inches(right_margin)
    
    return doc

def append_to_doc(doc, formatted_text):
    for line in formatted_text.split('\n'):
        line = line.strip()
        p = doc.add_paragraph()
        
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        
        if not line:
            run = p.add_run()
            run.font.size = Pt(5.5)
            continue

        is_heading = False
        if line.startswith('#'):
            line = re.sub(r'^#+\s*', '', line)
            is_heading = True

        parts = line.split('**')
        for i, part in enumerate(parts):
            if part:
                run = p.add_run(part)
                run.font.name = 'Courier New'  
                run.font.size = Pt(5.5) 
                
                if i % 2 != 0 or is_heading: 
                    run.bold = True

def main():
    if not os.path.isdir(TARGET_DIRECTORY):
        print(f"Error: The directory '{TARGET_DIRECTORY}' does not exist.")
        return

    # Find and naturally sort both SRT and MP4 files
    srt_files = sorted(glob.glob(os.path.join(TARGET_DIRECTORY, "*.srt")), key=natural_sort_key)
    mp4_files = sorted(glob.glob(os.path.join(TARGET_DIRECTORY, "*.mp4")), key=natural_sort_key)

    if not srt_files or not mp4_files:
        print("Missing .srt or .mp4 files in the specified directory.")
        return
        
    if len(srt_files) != len(mp4_files):
        print(f"Warning: Count mismatch ({len(srt_files)} SRTs vs {len(mp4_files)} MP4s). Zipping up to the shortest list.")

    print(f"Found {min(len(srt_files), len(mp4_files))} matching pairs. Starting batch process...\n")

    # Pair them up sequentially
    for srt_path, mp4_path in zip(srt_files, mp4_files):
        video_filename = os.path.basename(mp4_path)
        title = os.path.splitext(video_filename)[0]
        
        # Build the final output path early
        safe_title = sanitize_filename(title)
        doc_filename = f"{safe_title}.docx"
        output_filepath = os.path.join(TARGET_DIRECTORY, doc_filename)
        
        # SKIP LOGIC: Check if document already exists
        if os.path.exists(output_filepath):
            print(f"--- Skipping: {title} (Document already exists) ---\n")
            continue
            
        print(f"--- Processing: {title} ---")
        print(f"Using caption file: {os.path.basename(srt_path)}")
        
        transcript = parse_srt(srt_path)
        if not transcript.strip():
            print(f"Skipping {title} (Empty SRT file).\n")
            continue
            
        if LLM_CHOICE == "gemini":
            formatted_text = format_with_gemini(title, transcript)
        else:
            formatted_text = format_with_local_llm(title, transcript)
            
        if not formatted_text:
            print(f"Failed to get formatted text for {title}.\n")
            continue

        doc = init_word_doc()
        append_to_doc(doc, formatted_text)
        
        doc.save(output_filepath)
        print(f"Saved Document: {output_filepath}\n")

    print("Batch processing complete!")

if __name__ == "__main__":
    main()
