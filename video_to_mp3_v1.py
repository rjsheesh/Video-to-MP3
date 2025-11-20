import os
import subprocess
import json

# --- CONFIGURATION (Load path from tt_config.json) ---
CONFIG_FILE = 'tt_config.json'
INPUT_FOLDER = "input"
OUTPUT_FOLDER = "output_mp3" # MP3 ফাইল রাখার জন্য আলাদা ফোল্ডার
FFMPEG_PATH = "ffmpeg" # Default value, will be updated by config

def load_ffmpeg_path():
    """Loads FFmpeg path from tt_config.json."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                config = json.load(f)
                return config.get('ffmpeg_path', FFMPEG_PATH)
        except Exception:
            pass
    return FFMPEG_PATH

def extract_audio():
    # FFmpeg Path লোড করা হলো
    global FFMPEG_PATH
    FFMPEG_PATH = load_ffmpeg_path()
    
    # ফোল্ডার চেক করা
    if not os.path.exists(INPUT_FOLDER):
        print(f"❌ Error: Input folder '{INPUT_FOLDER}' not found. Please create it.")
        return
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)
    
    if not os.path.exists(FFMPEG_PATH):
        print(f"❌ Error: FFmpeg not found. Check your tt_config.json or run bypass_gui.py once to set the path.")
        return

    files = [f for f in os.listdir(INPUT_FOLDER) if f.lower().endswith(('.mp4', '.mkv', '.mov', '.avi'))]
    
    if not files:
        print(f"No video files found in '{INPUT_FOLDER}' folder!")
        return

    print(f"Found {len(files)} videos. Starting audio extraction...\n")

    for file in files:
        input_path = os.path.join(INPUT_FOLDER, file)
        # Output filename extension changed to .mp3
        output_name = os.path.splitext(file)[0] + ".mp3"
        output_path = os.path.join(OUTPUT_FOLDER, output_name)

        print(f"Processing: {file} -> {output_name}...")

        # --- FFmpeg Command for MP3 Extraction ---
        # -vn: ভিডিও বাদ দাও (No Video)
        # -ab 320k: অডিও বিটরেট সেট করা (High Quality)
        # -acodec libmp3lame: MP3 কোডেক ব্যবহার করা
        
        command = [
            FFMPEG_PATH,
            '-y', 
            '-i', input_path,
            '-vn', # Video stream remove
            '-acodec', 'libmp3lame',
            '-ab', '320k', # High quality bitrate
            '-map_metadata', '-1',
            output_path
        ]

        try:
            # Subprocess.run with stdout/stderr ignored for clean output
            subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f"✅ Success: {output_path}")
        except Exception as e:
            print(f"❌ Error processing {file}: {e}")

    print("\nAll files processed! Check the 'output_mp3' folder.")

if __name__ == "__main__":
    extract_audio()
    input("\nPress Enter to exit...")