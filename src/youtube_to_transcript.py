import os
import re
import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import TextFormatter

def clean_filename(name):
    """Removes illegal characters from folder/file names."""
    return re.sub(r'[\\/*?:"<>|]', "", name).strip()

def process_youtube_video(url):
    print(f"Fetching metadata for: {url}...")
    
    # 1. Fetch video metadata (Title, Channel, ID) silently
    ydl_opts = {'quiet': True, 'extract_flat': True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            video_id = info.get('id')
            channel_name = clean_filename(info.get('uploader', 'Unknown_Channel'))
            video_title = clean_filename(info.get('title', 'Unknown_Title'))
    except Exception as e:
        return f"Error fetching video details: {e}"

    if not video_id:
        return "Error: Could not extract Video ID."

    # 2. Create the directory structure: Transcripts -> Channel Name
    base_folder = "Transcripts"
    channel_folder = os.path.join(base_folder, channel_name)
    os.makedirs(channel_folder, exist_ok=True)
    
    # Define the final file path
    file_path = os.path.join(channel_folder, f"{video_title}.txt")

    # 3. Fetch and save the transcript
    print(f"Fetching transcript for: {video_title}...")
    try:
        transcript = YouTubeTranscriptApi.get_transcript(video_id)
        formatter = TextFormatter()
        text_formatted = formatter.format_transcript(transcript)
        
        # Write to the text file
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(text_formatted)
            
        return f"Success! Saved to: {file_path}"
        
    except Exception as e:
        return f"An error occurred while fetching the transcript: {e}"

# --- Example Usage ---
if __name__ == "__main__":
    # You can easily change this URL or convert this to a list of URLs!
    video_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ" 
    
    print("-" * 50)
    result = process_youtube_video(video_url)
    print(result)
    print("-" * 50)
