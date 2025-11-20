import os
import subprocess
import tkinter as tk
from tkinter import filedialog, ttk
import json
import threading

# =====================================================
# CONFIGURATION
# =====================================================

CONFIG_FILE = 'tt_config.json'
DEFAULT_INPUT_DIR = os.path.join(os.getcwd(), "input")
DEFAULT_OUTPUT_DIR = os.path.join(os.getcwd(), "output_mp3")

# --- Config Management Functions ---
def load_config():
    """Loads configuration from tt_config.json."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_config(config):
    """Saves configuration to tt_config.json."""
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=4)
        print("Config saved.")
    except Exception as e:
        print(f"Error saving config: {e}")

class Mp3ExtractorApp:
    def __init__(self, master):
        self.master = master
        master.title("Video to MP3 Extractor (GUI)")
        
        # Load configs
        self.config = load_config()
        self.ffmpeg_path = tk.StringVar(value=self.config.get('ffmpeg_path', ''))
        self.input_dir = tk.StringVar(value=self.config.get('mp3_input_path', DEFAULT_INPUT_DIR))
        self.output_dir = tk.StringVar(value=self.config.get('mp3_output_path', DEFAULT_OUTPUT_DIR))
        
        self.processing_thread = None 
        self.progress_value = tk.DoubleVar() 

        # --- GUI Elements Setup ---
        self.setup_ffmpeg_path_row()
        self.setup_input_dir_row()
        self.setup_output_dir_row()
        self.setup_log_window()
        self.setup_run_button()

        # Output folder create (if needed)
        if not os.path.exists(self.output_dir.get()):
            os.makedirs(self.output_dir.get(), exist_ok=True)

    def setup_ffmpeg_path_row(self):
        row = ttk.Frame(self.master, padding="10 0 10 0")
        row.pack(fill='x')
        ttk.Label(row, text="FFmpeg Path:").pack(side='left', padx=5, pady=5)
        ttk.Entry(row, textvariable=self.ffmpeg_path, width=40, state='readonly').pack(side='left', fill='x', expand=True, padx=5, pady=5)
        ttk.Button(row, text="Refresh Path", command=self.refresh_ffmpeg).pack(side='right', padx=5, pady=5)
        
    def setup_input_dir_row(self):
        row = ttk.Frame(self.master, padding="10 0 10 0")
        row.pack(fill='x')
        ttk.Label(row, text="Input Videos:").pack(side='left', padx=5, pady=5)
        ttk.Entry(row, textvariable=self.input_dir, width=40).pack(side='left', fill='x', expand=True, padx=5, pady=5)
        ttk.Button(row, text="Browse Input", command=self.browse_input_dir).pack(side='right', padx=5, pady=5)
        self.input_dir.trace_add("write", lambda *args: self.save_current_config())

    def setup_output_dir_row(self):
        row = ttk.Frame(self.master, padding="10 0 10 0")
        row.pack(fill='x')
        ttk.Label(row, text="Output MP3:").pack(side='left', padx=5, pady=5)
        ttk.Entry(row, textvariable=self.output_dir, width=40).pack(side='left', fill='x', expand=True, padx=5, pady=5)
        ttk.Button(row, text="Browse Output", command=self.browse_output_dir).pack(side='right', padx=5, pady=5)
        self.output_dir.trace_add("write", lambda *args: self.save_current_config())

    def setup_log_window(self):
        ttk.Label(self.master, text="Processing Log:").pack(padx=10, anchor='w')
        self.log_text = tk.Text(self.master, height=10, width=60, state='disabled')
        self.log_text.pack(padx=10, pady=5, fill='both', expand=True)

        self.progressbar = ttk.Progressbar(
            self.master, orient="horizontal", length=400, mode="determinate", variable=self.progress_value
        )
        self.progressbar.pack(padx=10, pady=5, fill='x')
        self.progressbar_label = ttk.Label(self.master, text="Ready.")
        self.progressbar_label.pack(padx=10, pady=2, anchor='w')

    def setup_run_button(self):
        self.run_button = ttk.Button(self.master, text="START EXTRACTION", command=self.process_videos_threaded)
        self.run_button.pack(pady=10)

    # --- Utility Methods ---
    def log(self, message):
        self.log_text.config(state='normal')
        self.log_text.insert('end', message + "\n")
        self.log_text.see('end')
        self.log_text.config(state='disabled')
        self.master.update()

    def save_current_config(self):
        self.config['mp3_input_path'] = self.input_dir.get()
        self.config['mp3_output_path'] = self.output_dir.get()
        # ffmpeg_path is saved via browse_ffmpeg in bypass_gui.py
        save_config(self.config)

    def refresh_ffmpeg(self):
        # Reloading FFmpeg path from config file
        self.config = load_config()
        self.ffmpeg_path.set(self.config.get('ffmpeg_path', ''))
        self.log("FFmpeg path reloaded from config.")

    def browse_input_dir(self):
        directory = filedialog.askdirectory()
        if directory:
            self.input_dir.set(directory)
            self.log(f"Input Directory Set: {directory}")
            self.save_current_config()

    def browse_output_dir(self):
        directory = filedialog.askdirectory()
        if directory:
            self.output_dir.set(directory)
            self.log(f"Output Directory Set: {directory}")
            self.save_current_config()

    # --- Threading Logic ---
    def check_thread(self):
        if self.processing_thread and self.processing_thread.is_alive():
            self.master.after(100, self.check_thread)
        else:
            self.run_button.config(state='normal', text="START EXTRACTION")
            self.log("--- BATCH COMPLETE! ---")
            self.progressbar_label.config(text="Processing complete!")

    def process_videos_threaded(self):
        self.run_button.config(state='disabled', text="Processing...")
        self.log("\n--- Starting Audio Extraction ---")
        
        self.progress_value.set(0)
        self.progressbar_label.config(text="Checking files...")

        self.processing_thread = threading.Thread(target=self._run_ffmpeg_process, daemon=True)
        self.processing_thread.start()
        
        self.master.after(100, self.check_thread)

    def _run_ffmpeg_process(self):
        ffmpeg_path = self.ffmpeg_path.get()
        input_dir = self.input_dir.get()
        output_dir = self.output_dir.get()

        if not os.path.exists(ffmpeg_path):
            self.log("❌ ERROR: FFmpeg not found. Run bypass_gui.py once to set the path.")
            return
        
        if not os.path.exists(input_dir):
            self.log("❌ ERROR: Input folder not found!")
            return
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        files = [f for f in os.listdir(input_dir) if f.lower().endswith(('.mp4', '.mkv', '.mov', '.avi'))]
        if not files:
            self.log("No video files found in the Input folder!")
            return

        total_files = len(files)
        self.progressbar['maximum'] = total_files
        processed_count = 0

        for file in files:
            input_path = os.path.join(input_dir, file)
            output_name = os.path.splitext(file)[0] + ".mp3"
            output_path = os.path.join(output_dir, output_name)

            self.log(f"Processing: {file} -> {output_name}...")
            
            # --- FFmpeg Command for MP3 Extraction ---
            command = [
                ffmpeg_path, '-y', '-i', input_path,
                '-vn', # No Video
                '-acodec', 'libmp3lame',
                '-ab', '320k', # High Quality Bitrate
                '-map_metadata', '-1',
                output_path
            ]

            try:
                subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.log(f"✅ Done: {output_name}")
                
                processed_count += 1
                self.progress_value.set(processed_count)
                self.progressbar_label.config(text=f"Extracted {processed_count} of {total_files} videos.")
                
            except subprocess.CalledProcessError as e:
                self.log(f"❌ ERROR: FFmpeg failed for {file}. Command error.")
            except Exception as e:
                self.log(f"❌ Python Error: {e}")

# --- Main App Execution ---
if __name__ == "__main__":
    root = tk.Tk()
    app = Mp3ExtractorApp(root)
    root.mainloop()