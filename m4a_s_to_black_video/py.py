import os
import glob
from moviepy import AudioFileClip, concatenate_audioclips, ColorClip

def create_blank_video_with_merged_audio(directory_path, output_filename="final_video.mp4"):
    # Find all .m4a files in the target directory and sort them alphabetically
    search_pattern = os.path.join(directory_path, "*.m4a")
    audio_files = sorted(glob.glob(search_pattern))
    
    if not audio_files:
        print("No .m4a files found in the specified directory.")
        return

    print(f"Found {len(audio_files)} .m4a files. Loading and merging...")
    
    # Load all audio files into a list of AudioFileClip objects
    audio_clips = [AudioFileClip(audio) for audio in audio_files]
    
    # Concatenate the audio clips sequentially
    final_audio = concatenate_audioclips(audio_clips)
    
    print(f"Merged audio duration: {final_audio.duration} seconds. Creating blank video...")
    
    # Create a blank black video (ColorClip) matching the exact duration of the merged audio
    # Size is set to 1280x720 (standard HD), color is RGB black (0, 0, 0)
    blank_video = ColorClip(size=(1280, 720), color=(0, 0, 0), duration=final_audio.duration)
    
    # Attach the merged audio track to the blank video
    final_video = blank_video.set_audio(final_audio)
    
    output_path = os.path.join(directory_path, output_filename)
    
    # Export the final mp4 file
    # fps is set to 1 to drastically speed up rendering since the visual is a static black screen
    print(f"Exporting final video to {output_path}...")
    final_video.write_videofile(output_path, fps=1, codec="libx264", audio_codec="aac")
    
    # Close resources to free up memory
    for clip in audio_clips:
        clip.close()
    final_audio.close()
    final_video.close()
    
    print("Merge complete!")

# Target directory provided in your prompt
target_directory = "/Users/aakashjadhav/Downloads/drive-download-20260929T045742Z-1-001"
create_blank_video_with_merged_audio(target_directory)
