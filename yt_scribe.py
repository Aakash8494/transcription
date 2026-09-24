import warnings
warnings.filterwarnings("ignore")

import os
import re
import requests
import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
from google import genai
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_LINE_SPACING
from dotenv import load_dotenv

# ================= CONFIGURATION =================
# Load variables from .env file
load_dotenv()

# AI Choice
LLM_CHOICE = os.getenv("LLM_CHOICE", "gemini").lower()

# Gemini Config
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash") 

# Local LLM Config (Ollama)
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")

# Default Video Config
ENV_YOUTUBE_URL = os.getenv("YOUTUBE_URL", "").strip()
# =================================================

SYSTEM_PROMPT = """
Act as an expert text formatter.
You will be provided with a text file containing a YouTube video Title, URL, and its raw transcript.
Process the provided text using these strict rules:

Title & URL First:
Extract the "Title" and "URL" from the top of the provided text file and place them at the very beginning of your output.
Leave a blank line after the URL before starting the transcript content.

Group & Headings:
Group the sentences into logical sections when a new idea begins.
Add a short, relevant heading above each section.

Line Breaks:
Start a new line immediately after every period (full stop). Each sentence must begin on its own distinct line.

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
    """Removes invalid characters for folder and file names."""
    return re.sub(r'[\\/*?:"<>|]', "", name).strip()

def extract_video_id(url):
    """Extracts the video ID from various YouTube URL formats."""
    regex = r"(?:v=|\/)([0-9A-Za-z_-]{11}).*"
    match = re.search(regex, url)
    if match:
        return match.group(1)
    return None

def get_video_info(url):
    print("Fetching video details and transcript...")
    video_id = extract_video_id(url)
    if not video_id:
        print("Error: Could not extract Video ID from URL.")
        return None, None, None, None
    
    title = "Unknown Title"
    channel_name = "Unknown Channel"

    # 1. Fetch Metadata
    try:
        ydl_opts = {
            'quiet': True, 
            'extract_flat': True,
            'nocheckcertificate': True,
            'compat_opts': ['no-youtube-unavailable-videos']
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            title = info.get('title', 'Unknown Title')
            channel_name = info.get('uploader', 'Unknown Channel')
    except Exception as e:
        print(f"Warning: yt-dlp could not fetch metadata. Proceeding with defaults.")

    # 2. Fetch Transcript
    try:
        ytt_api = YouTubeTranscriptApi()
        
        try:
            transcript_list = ytt_api.fetch(video_id, languages=['en', 'hi', 'en-IN'])
        except TypeError:
            transcript_list = ytt_api.fetch(video_id)
            
        transcript_parts = []
        for item in transcript_list:
            if isinstance(item, dict):
                transcript_parts.append(item.get('text', ''))
            else:
                transcript_parts.append(getattr(item, 'text', ''))
                
        transcript_text = " ".join(transcript_parts)
    except Exception as e:
        print(f"Error fetching transcript: {e}")
        return None, None, None, None

    return title, channel_name, url, transcript_text

def format_with_gemini(title, url, transcript):
    if not GEMINI_API_KEY:
        print("Error: GEMINI_API_KEY environment variable not set in .env file.")
        return ""
        
    print(f"Processing with Gemini ({GEMINI_MODEL})...")
    
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    user_content = f"Title: {title}\nURL: {url}\n\nTranscript:\n{transcript}"
    full_prompt = f"{SYSTEM_PROMPT}\n\n{user_content}"
    
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=full_prompt
        )
        return response.text
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return ""

def format_with_local_llm(title, url, transcript):
    print(f"Processing with Local LLM ({OLLAMA_MODEL}) via {OLLAMA_URL}...")
    user_content = f"Title: {title}\nURL: {url}\n\nTranscript:\n{transcript}"
    full_prompt = f"{SYSTEM_PROMPT}\n\n{user_content}"
    
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": full_prompt,
        "stream": False
    }
    
    try:
        response = requests.post(OLLAMA_URL, json=payload)
        response.raise_for_status()
        return response.json().get("response", "")
    except requests.exceptions.RequestException as e:
        print(f"Error connecting to local LLM: {e}")
        return ""

def create_word_doc(formatted_text, channel_name, title):
    print("Generating Word Document...")
    doc = Document()
    
    # Page Layout Setup
    section = doc.sections[0]
    section.top_margin = Inches(0.5)
    section.bottom_margin = Inches(0.5)
    section.left_margin = Inches(0.5)
    section.right_margin = Inches(0.5) # Set all margins to 0.5 inch

    for line in formatted_text.split('\n'):
        line = line.strip()
        
        # Skip empty lines to prevent double spacing
        if not line:
            continue

        is_heading = False
        if line.startswith('#'):
            line = re.sub(r'^#+\s*', '', line)
            is_heading = True

        p = doc.add_paragraph()
        
        # Strict Paragraph Formatting
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        
        if is_heading:
            p.paragraph_format.space_before = Pt(11) # Add clear visual break before a new heading
            p.paragraph_format.space_after = Pt(5.5) 
        else:
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(5.5) # Force paragraph gap to be exactly 1 line (5.5pt)

        parts = line.split('**')
        for i, part in enumerate(parts):
            if part:
                run = p.add_run(part)
                run.font.size = Pt(5.5) # Set explicit 5.5 font size
                if i % 2 != 0 or is_heading: 
                    run.bold = True

    # Folder & File Path Creation
    safe_channel = sanitize_filename(channel_name)
    safe_title = sanitize_filename(title)
    
    output_dir = os.path.join(os.getcwd(), safe_channel)
    os.makedirs(output_dir, exist_ok=True)
    
    output_filename = os.path.join(output_dir, f"{safe_title}.docx")
    
    doc.save(output_filename)
    print(f"Success! Document saved at: {output_filename}")

def main():
    if ENV_YOUTUBE_URL:
        print(f"Using YouTube URL from .env: {ENV_YOUTUBE_URL}")
        video_url = ENV_YOUTUBE_URL
    else:
        video_url = input("Enter YouTube Video URL: ")
    
    title, channel_name, url, transcript = get_video_info(video_url)
    if not transcript:
        return

    if LLM_CHOICE == "gemini":
        formatted_text = format_with_gemini(title, url, transcript)
    else:
        formatted_text = format_with_local_llm(title, url, transcript)
        
    if not formatted_text:
        print("Failed to get formatted text.")
        return

    create_word_doc(formatted_text, channel_name, title)

if __name__ == "__main__":
    main()
