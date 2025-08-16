import os
import sys
import subprocess
import json
import re
from pathlib import Path

# We will try to import the libraries and give a nice error message if they are not installed.
try:
    import whisper
    import librosa
    from pydub import AudioSegment
except ImportError as e:
    print(f"An import error occurred: {e}")
    print("Please make sure you have installed all the required libraries.")
    print("It's possible a dependency conflict occurred. You might need to reinstall the packages.")
    sys.exit(1)

# --- Configuration ---
OUTPUT_DIR = Path("output")
SEPARATED_DIR = OUTPUT_DIR / "separated"
SAMPLES_DIR = OUTPUT_DIR / "samples"
METADATA_FILE = OUTPUT_DIR / "metadata.json"

# --- Helper Functions ---

def create_output_dirs():
    """Create necessary output directories if they don't exist."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    SEPARATED_DIR.mkdir(exist_ok=True)
    SAMPLES_DIR.mkdir(exist_ok=True)

def sanitize_filename(word):
    """
    Remove punctuation and special characters from a word to make it a valid filename.
    Ensures the filename is ASCII-safe to avoid issues with the environment.
    """
    # Normalize to lowercase and strip whitespace
    word = word.strip().lower()

    # Encode to ASCII, ignoring non-ASCII characters. This is a robust way to strip accents.
    # e.g., 'crème brûlée' becomes 'creme brulee'
    ascii_word = word.encode('ascii', 'ignore').decode('ascii')

    # Replace remaining non-alphanumeric characters (except hyphens) with nothing
    sanitized = re.sub(r'[^a-z0-9-]', '', ascii_word)

    return sanitized

# --- Core Processing Functions ---

def separate_vocals(audio_path: Path) -> Path:
    """
    Separates vocals from an audio file using Demucs.
    Returns the path to the separated vocal track.
    """
    print(f"Step 1/4: Separating vocals for {audio_path.name}...")

    # Demucs command
    # Using python3 -m demucs.separate is a reliable way to run it
    command = [
        "python3", "-m", "demucs.separate",
        "-o", str(SEPARATED_DIR),
        "--two-stems=vocals",
        str(audio_path)
    ]

    process = subprocess.run(command, capture_output=True, text=True)
    if process.returncode != 0:
        print("Error running Demucs:")
        print(process.stderr)
        raise RuntimeError("Demucs failed to process the audio file.")

    # Demucs creates a subdirectory with the model name. Default is 'htdemucs'.
    # The output path is predictable: output/separated/<model_name>/<audio_basename>/vocals.wav
    model_name = "htdemucs" # This is the default model for demucs
    vocal_track_path = SEPARATED_DIR / model_name / audio_path.stem / "vocals.wav"

    if not vocal_track_path.exists():
        print(f"Error: Expected vocal track not found at {vocal_track_path}")
        # Let's print some debug info
        print("Demucs stdout:", process.stdout)
        print("Demucs stderr:", process.stderr)
        print("Checking contents of separated dir:")
        os.system(f"ls -R {SEPARATED_DIR}")
        raise FileNotFoundError(f"Could not find separated vocal track.")

    print(f"Vocals separated successfully: {vocal_track_path}")
    return vocal_track_path

def transcribe_words(vocal_track_path: Path):
    """
    Transcribes the audio file to get word-level timestamps using Whisper.
    """
    print("Step 2/4: Transcribing audio with Whisper...")
    model = whisper.load_model("base")
    result = model.transcribe(str(vocal_track_path), word_timestamps=True)
    print("Transcription complete.")
    return result['segments']

def analyze_tempo(original_audio_path: Path) -> float:
    """
    Analyzes the original audio file to get the tempo using Librosa.
    """
    print("Step 3/4: Analyzing tempo with Librosa...")
    y, sr = librosa.load(str(original_audio_path))
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    # The tempo is returned as a numpy array, so we extract the scalar value
    tempo_value = tempo.item()
    print(f"Tempo found: {tempo_value:.2f} BPM")
    return tempo_value

def crop_and_save_words(vocal_track_path: Path, segments, source_info: dict):
    """
    Crops the vocal track into word samples and saves them along with metadata.
    """
    print("Step 4/4: Cropping words and saving samples...")
    vocal_audio = AudioSegment.from_wav(vocal_track_path)

    all_words_metadata = []
    word_counter = 0

    for segment in segments:
        for word_data in segment['words']:
            word_text = word_data['word']
            start_time = int(word_data['start'] * 1000) # pydub uses ms
            end_time = int(word_data['end'] * 1000)

            # Crop audio
            word_audio_segment = vocal_audio[start_time:end_time]

            # Prepare filename
            sanitized_word = sanitize_filename(word_text)
            if not sanitized_word:
                continue # Skip if word is just punctuation

            word_counter += 1
            sample_filename = f"{source_info['source_stem']}_{word_counter:04d}_{sanitized_word}.wav"
            sample_path = SAMPLES_DIR / sample_filename

            # Export sample
            word_audio_segment.export(sample_path, format="wav")

            # Create metadata entry
            metadata_entry = {
                "text": word_text.lower().strip(),
                "audio_path": str(sample_path),
                "source_file": source_info['source_name'],
                "start_time": word_data['start'],
                "end_time": word_data['end'],
                "tempo": source_info['tempo']
            }
            all_words_metadata.append(metadata_entry)

    print(f"Cropped and saved {word_counter} word samples.")
    return all_words_metadata

def update_metadata_file(new_metadata):
    """
    Loads existing metadata, appends new entries, and saves back to the file.
    """
    existing_metadata = []
    if METADATA_FILE.exists():
        with open(METADATA_FILE, 'r') as f:
            # handle case where file is empty
            content = f.read()
            if content:
                try:
                    existing_metadata = json.loads(content)
                except json.JSONDecodeError:
                    print("Warning: metadata.json is corrupted. Starting fresh.")

    existing_metadata.extend(new_metadata)

    with open(METADATA_FILE, 'w') as f:
        json.dump(existing_metadata, f, indent=4)
    print(f"Metadata updated in {METADATA_FILE}")


# --- Main Execution ---

def run_processing_pipeline(audio_file_path_str: str):
    """
    Main processing pipeline.
    """
    audio_file_path = Path(audio_file_path_str)
    if not audio_file_path.exists():
        print(f"Error: Audio file not found at {audio_file_path}")
        sys.exit(1)

    print("--- Starting Audio Processing Pipeline ---")
    create_output_dirs()

    try:
        # Step 1: Separate vocals
        vocal_track_path = separate_vocals(audio_file_path)

        # Step 2: Transcribe
        segments = transcribe_words(vocal_track_path)

        # Step 3: Analyze tempo
        tempo = analyze_tempo(audio_file_path)

        # Step 4: Crop and save words
        source_info = {
            "source_name": audio_file_path.name,
            "source_stem": audio_file_path.stem,
            "tempo": tempo
        }
        word_metadata = crop_and_save_words(vocal_track_path, segments, source_info)

        # Finally, update the main metadata file
        update_metadata_file(word_metadata)

        print("--- Pipeline Finished Successfully! ---")

    except (RuntimeError, FileNotFoundError) as e:
        print(f"\nAn error occurred during processing: {e}")
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python process_audio.py <path_to_audio_file>")
        sys.exit(1)

    run_processing_pipeline(sys.argv[1])
