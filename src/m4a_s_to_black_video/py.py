import os
import glob
from moviepy import AudioFileClip, concatenate_audioclips, ColorClip

def create_blank_video_with_merged_audio(directory_path, output_filename="final_video.mp4"):
    # Search for both .m4a and .mp4 files
    media_files = []
    for ext in ("*.m4a", "*.mp4"):
        media_files.extend(glob.glob(os.path.join(directory_path, ext)))
    
    # Sort files alphabetically to maintain chronological order
    media_files = sorted(media_files)
    
    if not media_files:
        print("No .m4a or .mp4 files found in the specified directory.")
        return

    print(f"Found {len(media_files)} files. Loading audio tracks...")
    
    # AudioFileClip automatically extracts just the audio track from .mp4 video files
    audio_clips = [AudioFileClip(media) for media in media_files]
    final_audio = concatenate_audioclips(audio_clips)
    
    print(f"Merged audio duration: {final_audio.duration} seconds. Creating blank video...")
    
    # Create the color clip and set its duration using the new v2 method
    blank_video = ColorClip(size=(1280, 720), color=(0, 0, 0)).with_duration(final_audio.duration)
    
    # Attach audio using the new v2 method
    final_video = blank_video.with_audio(final_audio)
    
    output_path = os.path.join(directory_path, output_filename)
    
    print(f"Exporting final video to {output_path}...")
    final_video.write_videofile(output_path, fps=1, codec="libx264", audio_codec="aac")
    
    for clip in audio_clips:
        clip.close()
    final_audio.close()
    final_video.close()
    
    print("Merge complete!")

# Replace with your actual target directory if it changed
target_directory = "/Users/aakashjadhav/Documents/arpitbhayani__system-design-for-beginners/1"
create_blank_video_with_merged_audio(target_directory)
