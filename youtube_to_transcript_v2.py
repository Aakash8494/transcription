import os
import re
import urllib.request
import json
import pyperclip
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import TextFormatter

def clean_filename(name):
    """Removes illegal characters from folder/file names."""
    return re.sub(r'[\\/*?:"<>|]', "", name).strip()

def extract_video_id(url):
    """Extracts the 11-character video ID from a YouTube URL."""
    regex = r"(?:youtube\.com\/(?:[^\/]+\/.+\/|(?:v|e(?:mbed)?)\/|.*[?&]v=)|youtu\.be\/)([^\"&?\/\s]{11})"
    match = re.search(regex, url)
    if match:
        return match.group(1)
    return None

def get_video_metadata(video_id):
    """Fetches title and channel name using YouTube's official oEmbed API (Bypasses bot blocks)."""
    oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
    try:
        with urllib.request.urlopen(oembed_url) as response:
            data = json.loads(response.read().decode())
            return data.get('author_name', 'Unknown_Channel'), data.get('title', 'Unknown_Title')
    except Exception as e:
        print(f"Warning: Could not fetch metadata ({e})")
        return "Unknown_Channel", f"Video_{video_id}"

def process_youtube_video(url):
    print(f"Analyzing URL: {url}...")
    
    # 1. Extract the ID directly
    video_id = extract_video_id(url)
    if not video_id:
        return "Error: Could not extract Video ID from the URL."

    # 2. Get Title and Channel using the official API
    print("Fetching video metadata...")
    raw_channel_name, raw_video_title = get_video_metadata(video_id)
    
    # Clean them for saving as files/folders, but keep the raw title for the text file header
    channel_name = clean_filename(raw_channel_name)
    video_title_clean = clean_filename(raw_video_title)

    # 3. Create the directory structure: Transcripts -> Channel Name
    base_folder = "Transcripts"
    channel_folder = os.path.join(base_folder, channel_name)
    os.makedirs(channel_folder, exist_ok=True)
    
    # Define the final file path
    file_path = os.path.join(channel_folder, f"{video_title_clean}.txt")

    # 4. Fetch and save the transcript
    print(f"Fetching transcript for: {raw_video_title}...")
    try:
        # Create an instance and fetch the transcript
        yt_api = YouTubeTranscriptApi()
        transcript = yt_api.fetch(video_id)
        
        formatter = TextFormatter()
        text_formatted = formatter.format_transcript(transcript)
        
        # --- NEW: Create the header ---
        header = f"Title: {raw_video_title}\nURL: {url}\n"
        header += "-" * 50 + "\n\n"
        
        # Write the header + text to the file
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(header + text_formatted)
            
        return f"Success! Saved to: {file_path}"
        
    except Exception as e:
        return f"An error occurred while fetching the transcript: {e}"

# --- Execution ---
if __name__ == "__main__":
    clipboard_content = pyperclip.paste().strip()
    
    if "youtube.com" in clipboard_content or "youtu.be" in clipboard_content:
        print("-" * 50)
        result = process_youtube_video(clipboard_content)
        print(result)
        print("-" * 50)
    else:
        print("Error: The text in your clipboard does not look like a valid YouTube URL.")
