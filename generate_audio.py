import os
import sys
import json
import random
from pathlib import Path

try:
    from pydub import AudioSegment
except ImportError:
    print("pydub not found. Please install it with: pip install pydub")
    sys.exit(1)

# --- Configuration ---
METADATA_FILE = Path("output/metadata.json")
GENERATED_AUDIO_DIR = Path("generated_output")
DEFAULT_OUTPUT_FILENAME = GENERATED_AUDIO_DIR / "generated_sentence.wav"

# --- Main Logic ---

def load_metadata():
    """Loads the sample metadata from the JSON file."""
    if not METADATA_FILE.exists():
        print(f"Error: Metadata file not found at {METADATA_FILE}")
        print("Please run the process_audio.py script first to generate samples.")
        sys.exit(1)
    with open(METADATA_FILE, 'r') as f:
        return json.load(f)

def find_samples_for_word(word, metadata):
    """Finds all available samples for a given word, ignoring punctuation."""
    normalized_word = word.lower().strip()

    found_samples = []
    for sample in metadata:
        # Clean both the sample text and the target word for robust matching
        sample_text_cleaned = ''.join(e for e in sample['text'].lower().strip() if e.isalnum())
        word_cleaned = ''.join(e for e in normalized_word if e.isalnum())

        if sample_text_cleaned == word_cleaned:
            found_samples.append(sample)

    return found_samples

def run_generation_pipeline(sentence: str):
    """
    Main generation pipeline.
    """
    print(f"--- Generating audio for sentence: '{sentence}' ---")
    GENERATED_AUDIO_DIR.mkdir(exist_ok=True)

    metadata = load_metadata()
    words = sentence.split()

    final_audio = AudioSegment.empty()

    for word in words:
        print(f"Processing word: '{word}'")
        available_samples = find_samples_for_word(word, metadata)

        if not available_samples:
            print(f"  -> Warning: No sample found for '{word}'. Skipping.")
            continue

        # c. Choose a random sample
        chosen_sample_info = random.choice(available_samples)
        sample_path = chosen_sample_info['audio_path']
        print(f"  -> Found {len(available_samples)} sample(s). Using: {sample_path}")

        # Load the audio sample
        try:
            word_audio = AudioSegment.from_wav(sample_path)
            final_audio += word_audio
        except FileNotFoundError:
            print(f"  -> Error: Audio file not found at {sample_path}. Skipping.")
            continue

    # d. Export the final audio
    if len(final_audio) > 0:
        output_filename = GENERATED_AUDIO_DIR / f"generated_{sentence.replace(' ', '_')[:20]}.wav"
        print(f"\nExporting final audio to {output_filename}...")
        final_audio.export(output_filename, format="wav")
        print("--- Generation Finished Successfully! ---")
    else:
        print("\nNo audio was generated as no samples could be found for the input sentence.")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python generate_audio.py \"<your sentence>\"")
        sys.exit(1)

    run_generation_pipeline(sys.argv[1])
